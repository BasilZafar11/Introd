"""Collect public founder facts from permitted directory and company URLs."""

import csv
import json
import sys
import time
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup


ROOT = Path(__file__).resolve().parent
SOURCE = "https://foundertrace.com/places/india/"
SESSION = requests.Session()
SESSION.headers["User-Agent"] = "StartupResearch/1.0 (public academic project)"


def get_page(url):
    for attempt in range(3):
        response = SESSION.get(url, timeout=35)
        if response.status_code == 429 or response.status_code >= 500:
            time.sleep(5 * (attempt + 1))
            continue
        response.raise_for_status()
        return BeautifulSoup(response.text, "html.parser")
    raise RuntimeError(f"Unable to retrieve {url}")


def normalized(value):
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def main():
    ROOT.mkdir(exist_ok=True)
    index = BeautifulSoup("", "html.parser") if "--offline" in sys.argv else get_page(SOURCE)
    candidates = []
    for row in index.select("table tbody tr"):
        cells = row.select("td")
        if len(cells) != 4 or cells[3].get_text(strip=True) != "Active":
            continue
        company_link = cells[0].select_one('a[href^="/companies/"]')
        candidates.append({
            "company_name": company_link.get_text(strip=True),
            "discovery_url": urljoin(SOURCE, company_link["href"]),
            "slug": company_link["href"].strip("/").split("/")[-1],
        })
    extra_path = ROOT / "additional_candidates.json"
    if extra_path.exists() and "--offline" not in sys.argv:
        candidates.extend(json.loads(extra_path.read_text(encoding="utf-8")))
    candidates = list({c["slug"].replace("_", "-"): {**c, "slug": c["slug"].replace("_", "-")} for c in candidates}.values())
    print(f"Discovered {len(candidates)} active company candidates", flush=True)
    facts_path = ROOT / "company_facts.json"
    facts = json.loads(facts_path.read_text(encoding="utf-8")) if facts_path.exists() else {}
    failures = []
    for position, candidate in enumerate(candidates, 1):
        slug = candidate["slug"]
        if slug in facts:
            continue
        source_url = "https://www.ycombinator.com/companies/" + slug
        try:
            page = get_page(source_url)
            company = json.loads(page.select_one("[data-page]")["data-page"])["props"]["company"]
            founders = [{
                "source_founder_id": founder.get("user_id"),
                "founder_name": founder.get("full_name", "").strip(),
                "role": founder.get("title") or "Founder",
                "founder_active": founder.get("is_active"),
                "founder_linkedin": founder.get("linkedin_url") or "",
            } for founder in company.get("founders", [])]
            facts[slug] = {
                "startup_name": company["name"],
                "company_website": company.get("website") or "",
                "location": company.get("location") or "",
                "country_code": company.get("country") or "",
                "founded_year": company.get("year_founded"),
                "yc_batch": company.get("batch") or "",
                "company_status": company.get("ycdc_status") or "",
                "sector_tags": company.get("tags") or [],
                "team_size": company.get("team_size"),
                "company_linkedin": company.get("linkedin_url") or "",
                "source_url": source_url,
                "discovery_url": candidate["discovery_url"],
                "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
                "founders": founders,
            }
            facts_path.write_text(json.dumps(facts, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"{position}/{len(candidates)} {company['name']}: {len(founders)} founders", flush=True)
        except Exception as error:
            failures.append({"url": source_url, "error": str(error)})
            print(f"FAILED {source_url}: {error}", flush=True)
        time.sleep(0.8)

    eligible = [c for c in facts.values() if c["country_code"] == "IN" and c["company_status"] == "Active"]
    eligible.sort(key=lambda c: (-(c["founded_year"] or 0), c["startup_name"].casefold()))
    rows = []
    seen_ids, seen_linkedin, seen_names = set(), set(), set()
    for company in eligible:
        for founder in company["founders"]:
            if not founder["founder_name"] or founder["founder_active"] is not True:
                continue
            identity = founder["source_founder_id"]
            linkedin = founder["founder_linkedin"].lower().rstrip("/")
            name = normalized(founder["founder_name"])
            if identity in seen_ids or (linkedin and linkedin in seen_linkedin) or name in seen_names:
                continue
            seen_ids.add(identity)
            seen_linkedin.add(linkedin)
            seen_names.add(name)
            row = {key: value for key, value in company.items() if key != "founders"}
            row.update(founder)
            row["founder_email"] = ""
            row["email_status"] = "not_researched"
            row["verification_status"] = "public_yc_directory_only"
            rows.append(row)
    supplement_path = ROOT / "supplement_sources.json"
    if supplement_path.exists():
        for company in json.loads(supplement_path.read_text(encoding="utf-8")):
            for founder in company["founders"]:
                name = normalized(founder["founder_name"])
                if name in seen_names:
                    continue
                seen_names.add(name)
                row = {key: value for key, value in company.items() if key != "founders"}
                row.update(founder)
                row.update(founder_email="", email_status="not_researched", verification_status="public_investor_portfolio_only")
                rows.append(row)
    rows.sort(key=lambda r: (-(r["founded_year"] or 0), r["startup_name"].casefold(), r["founder_name"].casefold()))
    selected = rows[:300]
    for position, row in enumerate(selected, 1):
        row["record_id"] = f"founder_{position:03d}"
    (ROOT / "indian_startup_founders.json").write_text(json.dumps(selected, ensure_ascii=False, indent=2), encoding="utf-8")
    if selected:
        with (ROOT / "indian_startup_founders.csv").open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=["record_id"] + [k for k in selected[0] if k != "record_id"])
            writer.writeheader()
            for row in selected:
                writer.writerow({**row, "sector_tags": " | ".join(row["sector_tags"])})
    report = {
        "records": len(selected),
        "distinct_startups": len({r["source_url"] for r in selected}),
        "eligible_founders_before_limit": len(rows),
        "companies_checked": len(facts),
        "eligible_india_active_companies": len(eligible),
        "founding_year_counts": dict(sorted(Counter(r["founded_year"] for r in selected).items(), key=lambda pair: pair[0] or 0, reverse=True)),
        "missing_linkedin": sum(not r["founder_linkedin"] for r in selected),
        "missing_founded_year": sum(not r["founded_year"] for r in selected),
        "source_counts": dict(Counter(r["verification_status"] for r in selected)),
        "failures": failures,
        "selection": "India-based companies, newest known founding years first. YC records require active founder and company flags and country IN. Supplemental founders are listed on Peak XV portfolio pages, whose current operational and founder-active status is unconfirmed. Deduplicated by source identity, LinkedIn and normalized name where available. Missing values retained.",
    }
    (ROOT / "collection_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
