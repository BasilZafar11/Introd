# Introd

Introd helps job seekers find relevant founders at Indian startups and draft introductions. The FastAPI backend uses an imported PostgreSQL directory. It stores each candidate's confirmed profile and email drafts under their account.

Run `npm ci` and `npm run dev` for the frontend. Set `VITE_API_BASE_URL` to the backend origin and allow the frontend origin in `CORS_ORIGINS`. The signed-in workspace loads founder records from the API, including when filtering and ranking.

## Run the frontend

Use Node.js 22.12 or later. Install packages with `npm ci`, then run `npm run dev` and open http://127.0.0.1:5173. Set `VITE_API_BASE_URL` to the backend URL before building. Run `npm run build` for a production build and `npm run preview` to preview it locally.

## Repository layout

- `src/` and `public/`: React interface and static assets.
- `backend/`: FastAPI routes, authentication, database models and migrations.
- `data/`: founder snapshots, collection script and source methodology.
- `tests/`: backend integration checks.
- `.env.example`: configuration template with no real credentials.

Keep `.env` local. Database credentials, JWT secrets and deployment tokens must never be exposed through `VITE_` variables. Only public frontend configuration belongs in Vercel's build environment.

## Run the backend

Use Python 3.12 or later and a dedicated PostgreSQL database. Set the values from `.env.example` in your shell or local `.env`. Generate your own `JWT_SECRET` and use the exact frontend origin in `CORS_ORIGINS`.

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
.venv/Scripts/python.exe -m alembic upgrade head
.venv/Scripts/python.exe -m backend.manage import-founders --dry-run
.venv/Scripts/python.exe -m backend.manage import-founders
.venv/Scripts/python.exe -m uvicorn backend.main:create_app --factory --port 8000
```

Open [API documentation](http://localhost:8000/docs) and [database readiness](http://localhost:8000/health/ready). The checked-in snapshot contains 300 founders from 157 companies. The matching endpoint uses the 284 records confirmed active in the snapshot. The directory also includes the remaining 16 records with their source status. Imports are transactional and preserve database IDs on repeat imports. The import command keeps previously imported records available when a new snapshot omits them.

## Frontend API contract

Routes use the prefix `/api/v1`. Browser login and registration requests require `Content-Type: application/json` and an allowed `Origin`. When using the API docs for authentication, add the API's own origin to the local allowlist. Protected requests use `Authorization: Bearer <access_token>`.

| Action | Route and input |
|---|---|
| Sign up | `POST /auth/register` with `display_name`, `email` and `password` of 12–128 characters. |
| Sign in | `POST /auth/login` with `email` and `password`. Both auth endpoints return `access_token`, `token_type`, `expires_in` and `user`. |
| Load account or sign out | `GET /me` or `POST /auth/logout`. Sign-out revokes the current session. Sign in again after page reload or token expiry. |
| Preview resume | `POST /profile/resume/preview` with the multipart field `file`. Accepts text PDFs up to 2 MB and 10 pages. Returns proposed `facts` and `extracted_text`. |
| Preview answers | `POST /profile/preview` with optional `background` text and `answers` containing structured facts. |
| Load and save profile | `GET /profile`. Save confirmed facts with `PUT /profile` and `{"expected_revision":0,"facts":[{"category":"interest","text":"Fintech"}]}`. Use the last saved revision for subsequent writes. |
| Browse or rank | `GET /founders`, `GET /founders/{id}` and `GET /matches`. Optional sector and city filters. The founder list takes `limit` and the returned `next_cursor`. |
| Create or reopen a draft | `POST /drafts` with `founder_id` and `expected_profile_revision`. `GET /drafts` lists the user's drafts. `GET /drafts/{id}` opens a specific draft. |
| Save an edit | `PATCH /drafts/{id}` with `subject`, `body` and `expected_revision`. Stale saves return 409 and the client can reload the latest revision. |
| Send | React opens the dialog specified in the backend plan. Drafts remain editable and saved in SQL. |

Resume PDF preview accepts an optional multipart `use_ai` flag. Set `GROQ_API_KEY` on the backend to enable user-approved, contact-redacted extraction, and use `GROQ_MODEL` to select a compatible strict JSON model. Missing or unavailable AI uses local extraction. The composer lists 12 fixed templates at `GET /api/v1/draft-templates`, previews a selected `template_id` via `POST /api/v1/drafts/preview`, and saves a new draft via `POST /api/v1/drafts`. See the [PRD](docs/resume-outreach-prd.md) and [FRD](docs/resume-outreach-frd.md).

The MVP uses email and password with app-issued JWTs. Treat the email as a login identifier. Email verification and password recovery are outside the MVP scope. The original resume is used for preview. The account stores the profile facts the user confirms. Drafts use a deterministic template and the evidence behind the match.

## Deployment and verification

From the repository root, install dependencies on Render with `pip install -r requirements.txt` and start with `uvicorn backend.main:create_app --factory --host 0.0.0.0 --port $PORT`. Set the Neon runtime connection in `DATABASE_URL`. Run Alembic against the target database before starting the release, using `MIGRATION_DATABASE_URL` when a separate migration connection is available. Run the import once migrations succeed. Keep the database URL and JWT secret on the backend. [Render FastAPI deployment guide](https://render.com/docs/deploy-fastapi)

Install `pytest` and `httpx` for integration checks, then run `python -m pytest -q tests/test_backend.py`. By default, tests use fresh SQLite files. To exercise PostgreSQL, set `INTROD_TEST_DATABASE_URL` to a disposable test database. Tests apply migrations and write fixture users and directory records.
