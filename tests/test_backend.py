"""Exercise authentication, ownership and the candidate workflow against SQL."""
import io
import os
from datetime import timedelta
from pathlib import Path
from uuid import uuid4

import jwt
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from backend.db import connect, timestamp
from backend.main import create_app
from backend.manage import import_snapshot, load_snapshot
from backend.settings import Settings


ORIGIN = "http://localhost:5173"
API = "/api/v1"
SNAPSHOT = Path("data/indian_startup_founders.json")


def sign_in(client, email, register=False):
    payload = {"email": email, "password": "a-test-password-with-spaces"}
    operation = "register" if register else "login"
    if register:
        payload["display_name"] = "Candidate"
    response = client.post(API + f"/auth/{operation}", json=payload)
    assert response.status_code == (201 if register else 200), response.json()
    data = response.json()
    return {"Authorization": f"Bearer {data['access_token']}"}, data["user"]["id"]


def resume_pdf():
    writer = PdfWriter()
    page = writer.add_blank_page(width=500, height=500)
    font = DictionaryObject({NameObject("/Type"): NameObject("/Font"),
                             NameObject("/Subtype"): NameObject("/Type1"),
                             NameObject("/BaseFont"): NameObject("/Helvetica")})
    page[NameObject("/Resources")] = DictionaryObject({
        NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})
    })
    text = DecodedStreamObject()
    text.set_data(b"BT /F1 12 Tf 20 460 Td (Skills: payment reconciliation, Python) Tj ET")
    page.replace_contents(text)
    buffer = io.BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


@pytest.fixture
def client(tmp_path, monkeypatch):
    url = os.getenv("INTROD_TEST_DATABASE_URL") or "sqlite:///" + (tmp_path / "api.sqlite3").as_posix()
    monkeypatch.setenv("MIGRATION_DATABASE_URL", url)
    command.upgrade(Config("alembic.ini"), "head")
    engine = connect(url)
    snapshot = load_snapshot(SNAPSHOT)
    import_snapshot(engine, *snapshot)
    assert import_snapshot(engine, *snapshot) is False
    app = create_app(Settings(url, "t" * 48, "test-issuer", "test-audience", (ORIGIN,)))
    with TestClient(app, headers={"Origin": ORIGIN}) as client:
        yield client, engine
    engine.dispose()


def test_login_resume_directory_drafts_and_account_isolation(client):
    api, engine = client
    assert api.get("/health/ready").status_code == 200
    assert api.get(API + "/profile").status_code == 401
    email = f"candidate-{uuid4().hex}@example.test"
    bad_login = {"email": email, "password": "incorrect"}
    assert api.post(API + "/auth/login", json=bad_login, headers={"Origin": "https://unlisted.test"}).status_code == 403
    user, user_id = sign_in(api, email, register=True)
    assert api.post(API + "/auth/login", json=bad_login).status_code == 401
    now = timestamp()
    expired_claims = jwt.decode(user["Authorization"].split()[-1], "t" * 48, algorithms=["HS256"],
                                audience="test-audience", issuer="test-issuer")
    expired_claims.update(iat=now - int(timedelta(minutes=31).total_seconds()), exp=now - 1)
    expired_token = jwt.encode(expired_claims, "t" * 48, algorithm="HS256")
    expired = api.get(API + "/me", headers={"Authorization": f"Bearer {expired_token}"})
    assert expired.status_code == 401 and expired.json()["code"] == "session_expired"
    other, other_id = sign_in(api, f"other-{uuid4().hex}@example.test", register=True)
    assert user_id != other_id

    first_page = api.get(API + "/founders?limit=100", headers=user).json()
    page = first_page
    founder_ids = set()
    while True:
        ids = {item["id"] for item in page["items"]}
        assert not founder_ids.intersection(ids)
        founder_ids.update(ids)
        if page["next_cursor"] is None:
            break
        page = api.get(API + "/founders", params={"cursor": page["next_cursor"], "limit": 100}, headers=user).json()
    assert len(founder_ids) == 300
    snapshot_hash, companies, founders = load_snapshot(SNAPSHOT)
    import_snapshot(engine, snapshot_hash[::-1], dict(reversed(list(companies.items()))),
                    dict(reversed(list(founders.items()))))
    assert api.get(API + "/founders?limit=100", headers=user).json() == first_page

    scanned = api.post(API + "/profile/resume/preview", files={"file": ("resume.pdf", resume_pdf(), "application/pdf")},
                       headers=user)
    assert scanned.status_code == 200, scanned.json()
    facts = scanned.json()["facts"]
    assert [fact["text"] for fact in facts] == ["payment reconciliation", "Python"]
    assert api.get(API + "/profile", headers=user).json()["revision"] == 0
    profile_payload = {"expected_revision": 0, "facts": facts}
    assert api.put(API + "/profile", json=profile_payload, headers=user).status_code == 200
    assert api.put(API + "/profile", json=profile_payload, headers=user).status_code == 409
    assert api.get(API + "/profile", headers=other).json()["facts"] == []
    matches = api.get(API + "/matches", headers=user).json()
    assert matches["state"] == "ready"
    for match in matches["items"]:
        assert match["founder"]["active_confirmed"]
        assert match["evidence"][0]["source_url"] == match["founder"]["source_url"]
    founder_id = matches["items"][0]["founder"]["id"]
    template_items = api.get(API + "/draft-templates", headers=user).json()["items"]
    assert len(template_items) == 12
    messages = set()
    for template in template_items:
        result = api.post(API + "/drafts/preview",
                          json={"founder_id": founder_id, "expected_profile_revision": 1, "template_id": template["id"]},
                          headers=user)
        assert result.status_code == 200, result.json()
        content = result.json()
        assert content["generator"] == f"template:{template['id']}:v1"
        assert "{" not in content["body"] and "}" not in content["body"]
        messages.add((content["subject"], content["body"]))
    assert len(messages) == 12
    assert api.get(API + "/drafts", headers=user).json()["items"] == []
    assert api.post(API + "/drafts/preview",
                    json={"founder_id": founder_id, "expected_profile_revision": 1, "template_id": "unavailable"},
                    headers=user).status_code == 422
    draft_response = api.post(API + "/drafts", json={"founder_id": founder_id, "expected_profile_revision": 1},
                              headers=user)
    assert draft_response.status_code == 201, draft_response.json()
    draft = draft_response.json()
    path = API + f"/drafts/{draft['id']}"
    edits = {"subject": "Edited introduction", "body": "I reviewed this email.", "expected_revision": 1}
    assert api.patch(path, json=edits, headers=other).status_code == 404
    assert api.patch(path, json=edits, headers=user).json()["revision"] == 2
    assert api.patch(path, json=edits, headers=user).status_code == 409
    assert api.get(path, headers=other).status_code == 404
    assert api.post(path + "/test-send", json={}, headers=user).status_code == 404
    assert api.get(API + "/drafts", headers=other).json()["items"] == []
    assert api.post(API + "/auth/logout", headers=user).status_code == 204
    assert api.get(path, headers=user).status_code == 401
    returned, returned_id = sign_in(api, email.upper())
    assert returned_id == user_id
    assert api.get(path, headers=returned).json()["body"] == edits["body"]
