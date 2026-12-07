import argparse
import hashlib
import json
import os
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

from dotenv import load_dotenv
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from .db import AuthRateBucket, AuthSession, Company, Founder, FounderSource, ImportRun, connect, insert_for, timestamp
from .settings import ROOT


def checked_url(value, required=False):
    if not value and not required:
        return None
    parsed = urlsplit(value.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Invalid source or profile URL")
    url = urlunsplit((parsed.scheme, parsed.netloc.casefold(), parsed.path.rstrip("/"), parsed.query, ""))
    if len(url) > 500:
        raise ValueError("URL exceeds 500 characters")
    return url


def optional_url(value):
    try:
        return checked_url(value)
    except ValueError:
        return None


def load_snapshot(path: Path):
    raw = path.read_bytes()
    rows = json.loads(raw)
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a non-empty founder snapshot")
    companies, founders = {}, {}
    names = set()
    for index, row in enumerate(rows, 1):
        try:
            source = checked_url(row["source_url"], required=True)
            host = urlsplit(source).hostname
            upstream = row["source_founder_id"]
            name = " ".join(row["founder_name"].split())
            role = " ".join(row["role"].split())
            company_name = " ".join(row["startup_name"].split())
            location = " ".join(row["location"].split())
            status = row["company_status"]
            active = row["founder_active"]
            year = row["founded_year"]
            if (row["country_code"] != "IN" or not all(0 < len(v) <= 200 for v in (name, role, company_name, location))
                or not isinstance(status, str) or len(status) > 70 or active not in (True, False, None)
                or (year is not None and (type(year) is not int or not 1900 <= year <= 2100))):
                raise ValueError("Invalid founder or company fields")
            if not isinstance(upstream, (int, str)) or not upstream:
                raise ValueError("Missing upstream ID")
            # Supplemental source IDs contain an array position. Those records have no
            # provider person ID, so derive a fallback from source URL and founder name.
            key = (f"{host}:{upstream}" if type(upstream) is int else
                   f"{host}:name:{hashlib.sha256((source + ':' + name.casefold()).encode()).hexdigest()}")
            if key in founders or (source, name.casefold()) in names:
                raise ValueError("Duplicate founder")
            names.add((source, name.casefold()))
            retrieved = datetime.fromisoformat(row["retrieved_at_utc"])
            if retrieved.tzinfo is None:
                raise ValueError("Source retrieval time requires a timezone")
            tags = row["sector_tags"]
            if not isinstance(tags, list) or any(not isinstance(tag, str) or len(tag) > 150 for tag in tags):
                raise ValueError("Invalid company sectors")
            batch = row.get("yc_batch") or None
            if batch is not None and (not isinstance(batch, str) or len(batch) > 30):
                raise ValueError("Invalid accelerator batch")
            company = {
                "source_url": source, "name": company_name, "website": optional_url(row.get("company_website")),
                "location": location, "country": "IN", "active": status == "Active", "source_status": status,
                "founded_year": year, "accelerator_batch": batch, "sectors": sorted({tag.strip() for tag in tags if tag.strip()}),
                "retrieved_at": retrieved.isoformat(),
            }
            if source in companies and companies[source] != company:
                raise ValueError("Conflicting facts for the same company")
            companies[source] = company
            founders[key] = {
                "source_key": key, "name": name, "role": role, "active": active is True,
                "profile_url": optional_url(row.get("founder_linkedin")),
                "background": " ".join((row.get("founder_bio") or "").split())[:4000] or None,
                "retrieved_at": retrieved.isoformat(), "company_source": source,
                "source_record": row,
            }
        except (KeyError, ValueError, TypeError, AttributeError) as exc:
            raise ValueError(f"Snapshot row {index}: {exc}") from exc
    return hashlib.sha256(raw).hexdigest(), companies, founders


def import_sources(db, snapshot_hash, founders):
    founder_ids = dict(db.execute(select(Founder.source_key, Founder.id).where(Founder.source_key.in_(founders))).all())
    for key, founder in sorted(founders.items()):
        row = founder.get("source_record")
        if row is None:
            continue
        statement = insert_for(db, FounderSource).values(
            snapshot_hash=snapshot_hash, founder_id=founder_ids[key], record_id=row["record_id"],
            source_url=row["source_url"], discovery_url=optional_url(row.get("discovery_url")),
            retrieved_at=row["retrieved_at_utc"], verification_status=row["verification_status"], raw_record=row,
        )
        db.execute(statement.on_conflict_do_nothing())


def import_snapshot(engine, snapshot_hash, companies, founders):
    with Session(engine) as db, db.begin():
        insert = insert_for(db, ImportRun).values(snapshot_hash=snapshot_hash, founder_count=len(founders),
                                                  company_count=len(companies))
        if db.scalar(insert.on_conflict_do_nothing().returning(ImportRun.snapshot_hash)) is None:
            import_sources(db, snapshot_hash, founders)
            return False
        company_ids = {}
        for source, company in sorted(companies.items()):
            insert = insert_for(db, Company).values(**company)
            company_ids[source] = db.scalar(insert.on_conflict_do_update(
                index_elements=[Company.source_url], set_={k: v for k, v in company.items() if k != "source_url"},
            ).returning(Company.id))
        for key, founder in sorted(founders.items()):
            values = {k: v for k, v in founder.items() if k not in {"company_source", "source_record"}}
            values["company_id"] = company_ids[founder["company_source"]]
            statement = insert_for(db, Founder).values(**values)
            db.execute(statement.on_conflict_do_update(
                index_elements=[Founder.source_key], set_={k: v for k, v in values.items() if k != "source_key"},
            ))
        import_sources(db, snapshot_hash, founders)
        return True


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    load = commands.add_parser("import-founders")
    load.add_argument("path", nargs="?", type=Path, default=ROOT / "data/indian_startup_founders.json")
    load.add_argument("--dry-run", action="store_true")
    commands.add_parser("clean-auth")
    args = parser.parse_args()
    if args.command == "import-founders":
        snapshot = load_snapshot(args.path)
        _, companies, founders = snapshot
        confirmed = sum(f["active"] and companies[f["company_source"]]["active"] for f in founders.values())
        missing_links = sum(not f["profile_url"] for f in founders.values())
        print(f"{len(founders)} founders, {len(companies)} companies, {confirmed} confirmed active for matching. "
              f"{missing_links} founder profile links absent or invalid.")
        if args.dry_run:
            return
    load_dotenv(ROOT / ".env")
    try:
        engine = connect(os.environ["DATABASE_URL"])
        if args.command == "import-founders":
            print("Imported." if import_snapshot(engine, *snapshot) else "Snapshot already imported; source records checked.")
        else:
            now = timestamp()
            with Session(engine) as db, db.begin():
                db.execute(delete(AuthSession).where(AuthSession.expires_at <= now))
                db.execute(delete(AuthRateBucket).where(AuthRateBucket.minute < now // 60 - 1))
    except (KeyError, ValueError):
        parser.exit(1, "Set a valid DATABASE_URL before running this command.\n")


if __name__ == "__main__":
    main()
