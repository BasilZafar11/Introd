import io
import re
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Form, Request, UploadFile
from pydantic import BaseModel, Field, field_validator
from pypdf import PdfReader
from pypdf.errors import PyPdfError
from sqlalchemy import update

from .auth import Db, SignedIn, rate_limit
from .db import Profile, identifier, insert_for, timestamp
from .http import ApiError, utc
from .resume import ai_resume_facts, resume_facts_locally


router = APIRouter()
Category = Literal["education", "employer", "skill", "project", "role", "interest", "location", "portfolio"]
CATEGORIES = {
    "education": "education", "experience": "employer", "work experience": "employer",
    "employment": "employer", "professional experience": "employer",
    "skills": "skill", "technical skills": "skill", "projects": "project",
    "interests": "interest", "portfolio": "portfolio",
}
MAX_RESUME_BYTES = 2 * 1024 * 1024


class Fact(BaseModel, extra="forbid", str_strip_whitespace=True):
    id: UUID = Field(default_factory=identifier, validate_default=True)
    category: Category
    text: str = Field(min_length=1, max_length=500)
    origin: Literal["manual", "pasted", "resume"] = "manual"

    @field_validator("text")
    @classmethod
    def reject_control_characters(cls, text):
        if any(ord(char) < 32 or ord(char) == 127 for char in text):
            raise ValueError("Enter a single line of text.")
        return text


class ProfilePreview(BaseModel, extra="forbid"):
    background: str = Field(default="", max_length=16000)
    answers: list[Fact] = Field(default_factory=list, max_length=80)


class ProfileSave(BaseModel, extra="forbid"):
    expected_revision: int = Field(ge=0, le=2147483646)
    facts: list[Fact] = Field(max_length=80)


def extract_facts(text: str, origin):
    category = None
    facts = []
    seen = set()
    for line in text.splitlines():
        line = " ".join(line.strip(" •·\t").split())
        heading, separator, rest = line.partition(":")
        if heading.lower() in CATEGORIES:
            category = CATEGORIES[heading.lower()]
            line = rest.strip() if separator else ""
        if not line or not category:
            continue
        parts = re.split(r"[,;•]", line) if category in {"skill", "interest"} else [line]
        for part in parts:
            part = part.strip()
            key = (category, part.casefold())
            if part and key not in seen and not any(ord(char) < 32 or ord(char) == 127 for char in part):
                seen.add(key)
                facts.append(Fact(category=category, text=part[:500], origin=origin))
                if len(facts) == 60:
                    return facts
    return facts


@router.post("/profile/preview")
def preview(payload: ProfilePreview, _session: SignedIn):
    if not payload.background.strip() and not payload.answers:
        raise ApiError(422, "profile_input_required", "Enter some background or upload a resume.")
    facts = (payload.answers + extract_facts(payload.background, "pasted"))[:80]
    return {"facts": facts, "needs_manual_review": bool(payload.background.strip())}


@router.post("/profile/resume/preview")
def preview_resume(file: UploadFile, request: Request, db: Db, session: SignedIn, use_ai: bool = Form(False)):
    try:
        raw = file.file.read(MAX_RESUME_BYTES + 1)
    finally:
        file.file.close()
    if len(raw) > MAX_RESUME_BYTES:
        raise ApiError(413, "resume_too_large", "Upload a PDF of 2 MB or smaller.")
    if not raw.startswith(b"%PDF-"):
        raise ApiError(415, "resume_unsupported", "Upload a text-based PDF resume.")
    try:
        pdf = PdfReader(io.BytesIO(raw))
        if pdf.is_encrypted:
            raise ApiError(422, "resume_encrypted", "Upload a PDF without password protection.")
        if len(pdf.pages) > 10:
            raise ApiError(422, "resume_too_many_pages", "Upload a resume with at most 10 pages.")
        parts = []
        size = 0
        for page in pdf.pages:
            content = page.get_contents()
            if content is not None and len(content.get_data()) > 1024 * 1024:
                raise ApiError(422, "resume_too_complex", "Upload a simpler PDF or paste your background.")
            part = page.extract_text() or ""
            parts.append(part)
            size += len(part)
            if size >= 16000:
                break
        text = "\n".join(parts)[:16000]
    except (PyPdfError, ValueError, OSError, RecursionError, OverflowError) as exc:
        raise ApiError(422, "resume_unreadable", "Upload a readable text PDF or paste your background.") from exc
    if not text.strip():
        raise ApiError(422, "resume_text_missing", "This PDF has no readable text. Paste your background instead.")
    facts = []
    settings = request.app.state.settings
    if use_ai and settings.groq_api_key:
        try:
            rate_limit(db, request, f"resume:{session.user_id}", 4)
        except ApiError as error:
            if error.status != 429:
                raise
        else:
            facts = ai_resume_facts(text, settings.groq_api_key, settings.groq_model)
    method = "ai" if facts else "local"
    if not facts:
        facts = resume_facts_locally(text)
    return {
        "facts": [Fact(category=category, text=value, origin="resume") for category, value in facts],
        "extracted_text": text,
        "needs_manual_review": True,
        "extraction_method": method,
        "message": "AI extraction was unavailable. Review the facts found by local extraction." if use_ai and method == "local" else None,
    }


def profile_view(profile: Profile | None):
    if profile is None:
        return {"revision": 0, "facts": [], "updated_at": None}
    return {"revision": profile.revision, "facts": profile.facts, "updated_at": utc(profile.updated_at)}


@router.get("/profile")
def get_profile(db: Db, session: SignedIn):
    return profile_view(db.get(Profile, session.user_id))


@router.put("/profile")
def save_profile(payload: ProfileSave, db: Db, session: SignedIn):
    if len({fact.id for fact in payload.facts}) != len(payload.facts):
        raise ApiError(422, "profile_fact_ids_repeated", "Each profile fact needs a unique ID.")
    values = {"facts": [fact.model_dump(mode="json") for fact in payload.facts],
              "revision": payload.expected_revision + 1, "updated_at": timestamp()}
    if payload.expected_revision == 0:
        command = insert_for(db, Profile).values(user_id=session.user_id, **values).on_conflict_do_nothing()
    else:
        command = update(Profile).where(Profile.user_id == session.user_id,
                                        Profile.revision == payload.expected_revision).values(**values)
    saved = db.scalar(command.returning(Profile))
    if saved is None:
        raise ApiError(409, "profile_revision_conflict", "Reload the saved profile before applying these edits.")
    result = profile_view(saved)
    db.commit()
    return result
