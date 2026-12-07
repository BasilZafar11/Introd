import re
from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import and_, or_, select
from sqlalchemy.orm import contains_eager

from .auth import Db, SignedIn
from .db import Company, Founder, Profile
from .http import ApiError


router = APIRouter()
SCORING_VERSION = "rules-v1"
ALIASES = {
    "fintech": ("financial technology", "payment", "payments", "lending", "banking", "finance", "consumer finance"),
    "healthcare": ("health tech", "healthtech", "digital health", "medical", "health care"),
    "ai": ("artificial intelligence", "machine learning", "deep learning", "generative ai"),
    "logistics": ("supply chain", "shipping", "freight"),
    "ecommerce": ("e-commerce", "e commerce", "online retail"),
    "proptech": ("property technology", "real estate"),
}


def normalized(value: str) -> str:
    return " ".join(re.findall(r"[^\W_]+", value.casefold()))


def related(text: str, tag: str) -> bool:
    words = f" {normalized(text)} "
    sector = normalized(tag)
    for canonical, aliases in ALIASES.items():
        options = (canonical, *aliases)
        if sector in options:
            return any(f" {option} " in words for option in options)
    return bool(sector) and f" {sector} " in words


def directory_query(city=None):
    query = select(Founder).join(Founder.company).options(contains_eager(Founder.company)).where(Company.country == "IN")
    if city:
        query = query.where(Company.location.icontains(city.strip(), autoescape=True))
    return query


def founder_view(founder: Founder):
    company = founder.company
    return {
        "id": founder.id, "name": founder.name, "role": founder.role, "profile_url": founder.profile_url,
        "background": founder.background, "source_url": company.source_url, "retrieved_at": founder.retrieved_at,
        "active_confirmed": founder.active and company.active,
        "company": {"id": company.id, "name": company.name, "location": company.location,
                    "website": company.website, "sectors": company.sectors, "founded_year": company.founded_year,
                    "accelerator_batch": company.accelerator_batch, "source_status": company.source_status},
    }


def sorted_directory(query):
    return query.order_by(Company.founded_year.desc().nulls_last(), Founder.id)


@router.get("/founders")
def founders(
    db: Db, _session: SignedIn, cursor: Annotated[str | None, Query(max_length=36)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    sector: Annotated[str | None, Query(max_length=100)] = None,
    city: Annotated[str | None, Query(max_length=100)] = None,
):
    query = sorted_directory(directory_query(city))
    if cursor:
        anchor = db.execute(select(Company.founded_year).join(Founder, Founder.company_id == Company.id)
                            .where(Founder.id == cursor)).first()
        if anchor is None:
            raise ApiError(422, "invalid_cursor", "Start browsing from the first page.")
        year = anchor[0]
        later = and_(Company.founded_year.is_(None), Founder.id > cursor)
        if year is not None:
            later = or_(Company.founded_year.is_(None), Company.founded_year < year,
                        and_(Company.founded_year == year, Founder.id > cursor))
        query = query.where(later)
    if sector:
        rows = [f for f in db.scalars(query) if any(related(sector, tag) for tag in f.company.sectors)][:limit + 1]
    else:
        rows = list(db.scalars(query.limit(limit + 1)))
    return {"items": [founder_view(f) for f in rows[:limit]], "next_cursor": rows[limit - 1].id if len(rows) > limit else None}


def find_founder(db: Db, founder_id: str):
    founder = db.scalar(directory_query().where(Founder.id == founder_id))
    if founder is None:
        raise ApiError(404, "founder_not_found", "This founder is unavailable.")
    return founder


@router.get("/founders/{founder_id}")
def founder_detail(founder_id: str, db: Db, _session: SignedIn):
    return founder_view(find_founder(db, founder_id))


def evidence_for(facts, founder: Founder):
    company = founder.company
    evidence = []
    for categories, points, label in [
        ({"skill", "project"}, 40, "relevant_experience"),
        ({"interest"}, 30, "sector_interest"),
        ({"location"}, 10, "location_preference"),
    ]:
        options = [company.location] if label == "location_preference" else company.sectors
        pair = next(((fact, value) for fact in facts if fact["category"] in categories for value in options
                     if (related(fact["text"], value) or
                         (label == "location_preference" and related(value, fact["text"])))), None)
        if pair is None:
            continue
        fact, value = pair
        if label == "location_preference":
            reason = f"{company.name} is listed in {value}, which matches your location preference."
        else:
            reason = f"Your {fact['category']} “{fact['text']}” relates to {company.name}'s listed sector, {value}."
        evidence.append({"kind": label, "points": points, "candidate_fact_id": fact["id"],
                         "candidate_text": fact["text"], "source_url": company.source_url,
                         "directory_value": value, "reason": reason})
    return evidence


@router.get("/matches")
def matches(
    db: Db, session: SignedIn, limit: Annotated[int, Query(ge=1, le=300)] = 30,
    sector: Annotated[str | None, Query(max_length=100)] = None,
    city: Annotated[str | None, Query(max_length=100)] = None,
):
    profile = db.get(Profile, session.user_id)
    if profile is None or not profile.facts:
        return {"items": [], "state": "profile_required", "profile_revision": 0 if profile is None else profile.revision,
                "scoring_version": SCORING_VERSION}
    query = directory_query(city).where(Company.active.is_(True), Founder.active.is_(True))
    ranked = []
    for founder in db.scalars(query):
        if sector and not any(related(sector, tag) for tag in founder.company.sectors):
            continue
        evidence = evidence_for(profile.facts, founder)
        if evidence:
            ranked.append((founder, evidence, sum(item["points"] for item in evidence)))
    ranked.sort(key=lambda item: (-item[2], -(item[0].company.founded_year or 0), item[0].id))
    return {"items": [{"founder": founder_view(f), "score": score, "reason": e[0]["reason"], "evidence": e}
                      for f, e, score in ranked[:limit]],
            "state": "ready" if ranked else "no_supported_matches", "profile_revision": profile.revision,
            "scoring_version": SCORING_VERSION}
