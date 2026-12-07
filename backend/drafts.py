from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select, update

from .auth import Db, SignedIn
from .db import Draft, Profile, timestamp
from .directory import evidence_for, find_founder
from .http import ApiError, utc


router = APIRouter()


class DraftCreate(BaseModel, extra="forbid"):
    founder_id: UUID
    expected_profile_revision: int = Field(ge=1)


class DraftEdit(BaseModel, extra="forbid", str_strip_whitespace=True):
    subject: str = Field(min_length=1, max_length=170)
    body: str = Field(min_length=1, max_length=6000)
    expected_revision: int = Field(ge=1, le=2147483646)

    @field_validator("subject")
    @classmethod
    def single_line(cls, value):
        if value.splitlines() != [value] or any(ord(char) < 32 for char in value):
            raise ValueError("Enter a single-line subject.")
        return value


def draft_view(draft: Draft):
    return {
        "id": draft.id, "founder_id": draft.founder_id, "profile_revision": draft.profile_revision,
        "subject": draft.subject, "body": draft.body, "revision": draft.revision, "evidence": draft.evidence,
        "generator": draft.generator, "created_at": utc(draft.created_at), "updated_at": utc(draft.updated_at),
        "status": "draft",
    }


@router.get("/drafts")
def list_drafts(
    db: Db, session: SignedIn,
    founder_id: UUID | None = None, limit: Annotated[int, Query(ge=1, le=100)] = 30,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    query = select(Draft).where(Draft.owner_id == session.user_id)
    if founder_id is not None:
        query = query.where(Draft.founder_id == str(founder_id))
    rows = list(db.scalars(query.order_by(Draft.updated_at.desc(), Draft.id).offset(offset).limit(limit + 1)))
    return {"items": [draft_view(row) for row in rows[:limit]],
            "next_offset": offset + limit if len(rows) > limit else None}


@router.post("/drafts", status_code=201)
def create_draft(payload: DraftCreate, db: Db, session: SignedIn):
    profile = db.get(Profile, session.user_id)
    if profile is None or not profile.facts:
        raise ApiError(409, "profile_required", "Confirm your profile before creating a draft.")
    if profile.revision != payload.expected_profile_revision:
        raise ApiError(409, "profile_revision_conflict", "Reload your profile before creating this draft.")
    founder = find_founder(db, str(payload.founder_id))
    company = founder.company
    evidence = evidence_for(profile.facts, founder)
    if not evidence:
        raise ApiError(422, "match_evidence_required", "Add a relevant skill, project or interest to create a personalised draft.")
    match = evidence[0]
    fact = match["candidate_text"]
    value = match["directory_value"]
    first_name = founder.name.split()[0]
    if match["kind"] == "location_preference":
        connection = f"I'm exploring opportunities in {fact} and came across {company.name} in {value}."
    else:
        connection = (
            f"One part of my background I'd like to build on is {fact}. "
            f"I came across {company.name} while looking into {value}, and I'd like to learn what your team is working on."
        )
    draft = Draft(owner_id=session.user_id, founder_id=founder.id, profile_revision=profile.revision,
                  evidence=evidence, generator="template-v1", subject=f"Introduction and interest in {company.name}"[:170],
                  body=f"Hi {first_name},\n\n{connection}\n\nWould you be open to a brief conversation about your work "
                       "and where someone with my background could contribute?\n\nThanks for your time.",
                  revision=1)
    db.add(draft)
    db.flush()
    result = draft_view(draft)
    db.commit()
    return result


def owned_draft(draft_id: UUID, db: Db, session: SignedIn):
    return select(Draft).where(Draft.id == str(draft_id), Draft.owner_id == session.user_id)


@router.get("/drafts/{draft_id}")
def get_draft(draft_id: UUID, db: Db, session: SignedIn):
    draft = db.scalar(owned_draft(draft_id, db, session))
    if draft is None:
        raise ApiError(404, "draft_not_found", "This draft is unavailable.")
    return draft_view(draft)


@router.patch("/drafts/{draft_id}")
def edit_draft(draft_id: UUID, payload: DraftEdit, db: Db, session: SignedIn):
    draft = db.scalar(update(Draft).where(
        Draft.id == str(draft_id), Draft.owner_id == session.user_id, Draft.revision == payload.expected_revision,
    ).values(subject=payload.subject, body=payload.body, revision=Draft.revision + 1,
             updated_at=timestamp()).returning(Draft))
    if draft is None:
        if db.scalar(owned_draft(draft_id, db, session)) is None:
            raise ApiError(404, "draft_not_found", "This draft is unavailable.")
        raise ApiError(409, "draft_revision_conflict", "Reload the saved draft before applying these edits.")
    result = draft_view(draft)
    db.commit()
    return result
