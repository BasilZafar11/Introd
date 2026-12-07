# Backend execution plan for the Proofr founder outreach tool

**Delivery target.** A job seeker confirms their background, finds a founder at an active startup in India, understands why the match makes sense, edits a grounded email, clicks Send and sees a dialog explaining that sending is unavailable in this MVP, with their saved draft available after reloading. The directory target is 300 distinct founders, prioritising newer startups. Report the actual founder and company counts separately. The brief gives a submission deadline of 7 December 2026 at 6 PM IST. Prove the workflow on three real founders before expanding coverage.

## 1. What the references change in the backend

| Input | Evidence or decision | Implementation consequence |
|---|---|---|
| Mapped public walkthrough | The user can see extracted profile facts, a ranked person and connection, experience details, an editable message and outreach history. | Return the exact facts behind each recommendation. Carry their IDs into the draft so the editor can show why the email says what it says. Preserve the reviewed text as a saved draft. [Mapped](https://mpped.com/) |
| High Finance Residency | The planning chat designated this as visual inspiration. The live page could not be retrieved during this review. | Revisit layout during frontend development. No backend dependency is inferred from this site. [High Finance Residency](https://highfinanceresidency.com/) |
| Product recording and screenshots | The planning chat associates these with the journey from background entry to tracking. The recording was not independently reviewed for this plan. | The screens can use the contracts in section 5 independently of visual design. |
| Assignment brief | Build an original India startup database, explain company selection, demonstrate on real data, use free tools or open models, test email only to yourself and explain discovery costs. | The user's updated MVP scope ends at a send-unavailable dialog. Document the resulting gap against the brief's self-send demonstration. Collect source URLs, measured research time and real sample outcomes alongside the product. [Assignment brief](</C:/Users/basil/Downloads/Proofr _ Tech Internship Assignment Brief.pdf>) |
| Decisions from “planning” and “credentails part” | React on Vercel, FastAPI on Render, PostgreSQL on Neon. Application JWT sessions with email and password as the MVP sign-in method. One possible AI key described as “Xapi.” Founder-email research deferred. | Keep authentication and drafting independent. The default workflow must work without a model key. Confirm the provider's identity, free allowance and data handling before enabling it. Email research can follow the working demo. |

## 2. Runtime and boundaries

Use one FastAPI service, SQLAlchemy with PostgreSQL, Alembic migrations and Pydantic request/response schemas. React calls versioned JSON routes. Neon stores shared directory data and private candidate activity. Use an offline import command with a dry-run mode. A user opening the ranked list should never trigger live collection. At 300 founders, score the eligible rows in one bounded operation and measure it before introducing a search index, worker or cache.

Organise the service around auth, profiles, directory/import, matching and drafts. Keep draft generation behind a small provider interface. The Send button opens the MVP dialog locally. Email delivery integration and mailbox credentials are outside this release's implementation scope. Use local PostgreSQL and deterministic drafting in development.

## 3. Directory and relational model

Existing inputs include `data/company_facts.json`, `data/additional_candidates.json` and `data/collect_founders.py`. The collector is designed to emit founder JSON, CSV and a collection report. A discovery candidate is only a lead. Import a completed snapshot, preserve its hash and dry-run counts, and retain the last successful directory if a new file is malformed.

| Store | Minimum columns and constraints | Why it exists |
|---|---|---|
| users | UUID primary key, unique normalized email, display name, salted password hash, creation and last login timestamps | Stable account ownership across repeat sign-ins. |
| auth_rate_buckets | Hashed rate key, minute window and request count | Bound expensive authentication requests across worker processes. |
| auth_sessions | UUID, user foreign key, created time, expires time, revoked time nullable | Revoke application JWT sessions on logout and enforce expiry. |
| profiles | user ID unique, revision, confirmed facts JSON, updated time | Store structured education, previous employers, skills, projects, role preferences, interests and optional portfolio. Each fact has an ID, category and user-confirmed text. |
| companies | UUID, unique canonical source key, name, website, country, city, active status, founding year nullable, accelerator batch nullable, sector tags, selection note | Separate eligibility and personal reasons for selecting a company from facts about its founders. |
| founders | UUID, source namespace and upstream founder ID, company foreign key, name, role, active flag, professional profile URL | Persist stable person IDs across imports. Allow multiple founders at one company. Review ambiguous people manually. |
| directory_facts | ID, company or founder foreign key, category, value, source URL, retrieval timestamp, active flag | Support biography, past work, education, product and sector claims with field-level evidence. A missing biography can render as unavailable. |
| import_runs | snapshot hash unique, timestamps, accepted/updated/rejected counts and reason totals | Explain exactly what directory version the reviewer saw. |
| drafts | UUID, owner, founder, profile revision, evidence snapshot, generator and version, subject, body, edit revision, timestamps | Preserve an editable message even after a profile edit or directory refresh. |

**Import procedure.** Validate source URLs, retrieval times, names, country and status. Follow the collector's rule of active founders at active companies listed in India. This describes company location and makes no assumption about founder nationality. Normalise Unicode, whitespace, tags and profile URLs. Prefer a stable upstream ID and review collisions using profile URL and company. The collector also deduplicates by normalised name and emits positional IDs such as `founder_001`. Audit homonyms and missing IDs against company facts before declaring 300 distinct people. Never persist a positional ID as the application's founder identity.

Stage and validate records before a transaction upserts companies, founders and evidence. Re-importing the same snapshot should produce zero net changes. Review missing rows before deactivation because an incomplete collection can omit valid people. Sort known founding years descending for the directory, unknown years last. Keep the accelerator batch separate. Sample at least ten rows across companies and manually open the evidence behind any claims used in the demo. Publish counts of distinct people, distinct companies, missing biographies, sources and collection failures.

## 4. Matching and personalisation

1. **Capture and confirm.** Accept a text-based PDF or structured answers with optional pasted background. Split answers into editable proposed facts and preserve their originating field. For free text, use explicit patterns or ask the user to classify a phrase. Display uncertain items for correction. Save only confirmed facts for ranking. PDF preview is limited to 2 MB and 10 pages. Offer manual entry for scanned or unreadable resumes. Process the original file for preview and store the user's confirmed facts.
2. **Compute fit.** Proposed scoring starts with up to 40 points for a candidate project or skill relevant to a sourced company product, 30 for a stated sector interest, 20 for a documented shared employer or education, and 10 for an explicit location preference. Use a small versioned alias table. Cap each category once and log the matched pair. Missing data scores zero. Use founding year and stable founder ID to break ties. Disclose a company-level reason when several cofounders share it.
3. **Explain fit.** Return the strongest one or two matched pairs with their source links and plain-language reasons. A sector preference alone can support a sector match. It cannot support a claim that the company is hiring. If no supported connection exists, return an empty recommendation list with the missing profile categories and allow ordinary directory browsing.
4. **Draft.** Use one candidate achievement, one sourced founder or company fact, a sentence explaining their connection and one modest request. Aim for 70–120 words. Example using fictional inputs: a candidate who built an invoice reconciliation tool and a startup that publishes a description of its reconciliation API have a concrete product topic to discuss. A shared university, open role or hiring need requires its own evidence.
5. **Optional AI.** Send only selected fact text and IDs to the confirmed free provider. Request structured subject, body and fact IDs. Bound input size, output length, timeout and per-account usage. Treat source text as data. Validate the result and fall back to a template on quota errors, unsupported claims or uncertain output. For the initial release, fixed factual clauses with optional AI phrasing for the introduction and ask are easier to verify than unrestricted prose. Record generator type and prompt version. No embedding model, speech model or model server is required.
6. **Keep edits.** Regeneration creates a new draft. Require the current revision to edit. If a profile changes, show the draft's older profile revision and offer regeneration. Preserve the user's words until they choose that action.

## 5. HTTP contract for React

All routes below use the proposed prefix `/api/v1`. Use UTC timestamps and opaque IDs. Return errors with a stable code, human-readable message, optional field name and request ID. Apply ownership checks in every private database query.

| Method and route | Request | Successful result and important failure |
|---|---|---|
| POST /auth/register | Name, email and password | Create an account and issue an application JWT. Return 409 if the email is registered. |
| POST /auth/login | Email and password | Verify the password hash and issue an application JWT. Return 401 for invalid credentials. |
| POST /auth/logout | Bearer JWT | Revoke the current application session and return 204. |
| GET /me | Bearer JWT | Account summary, profile completion and enabled capabilities. Keep the token in frontend memory. Reauthenticate on expiry for the first release. |
| POST /profile/resume/preview | Multipart text-based PDF | Return editable proposed facts and extracted text. Store only the facts the user later confirms. |
| POST /profile/preview | Background text and optional structured answers | Proposed facts with origin and category. An empty input returns 422. Preview does not change the confirmed profile. |
| GET /profile and PUT /profile | PUT sends confirmed facts and expected revision | Updated revision. An old revision returns 409 so another tab cannot silently overwrite changes. |
| GET /founders and GET /founders/{id} | Optional sector, city, page cursor | Stable pages, name, company and role. Detail adds sourced biography, known experience and last retrieval date. |
| GET /matches | Authenticated profile and optional filters | Ranked founders with score breakdown, reason, evidence, profile revision and scoring version. Prompt for profile completion when required. |
| POST /drafts | Founder ID and expected profile revision | 201 with new draft, evidence, subject, body, generator and revision. Recompute evidence server-side. Return 409 if the profile changed. |
| GET and PATCH /drafts/{id} | PATCH sends subject, body and expected edit revision | Persist edits. Reject empty fields, multiline subject and oversized body. Return 404 for inaccessible drafts. |

## 6. Send button and MVP dialog

After reviewing and editing an email, the user clicks **Send email**. React opens an accessible modal with the title **Email sending is unavailable** and the message **This feature is not operational in this MVP.** Provide a **Close** button. Keep the edited draft in the editor and use the existing draft-save flow to preserve changes. If saving fails, retain the edits and show the save error independently.

The click opens the dialog without a delivery request, send-attempt record or contacted status change. A saved draft remains a draft in the user's history. The MVP API exposes draft persistence and retrieval. A direct request to an unimplemented send route returns 404.

Move focus into the dialog, support Escape and the Close button, and restore focus to Send when dismissed. Verify keyboard operation, repeated clicks, retained edits and the absence of outgoing delivery requests. Keep tokens, raw profiles and message bodies out of application logs. Use explicit allowed frontend origins.

**Submission implication.** The assignment brief asks for a self-send demonstration. This revised scope leaves that check incomplete. Describe sending as unavailable in the methodology document and walkthrough.

## 7. Execution order and completion checks

| Order | Work and dependency | Exit check |
|---|---|---|
| 1. Foundation and integration spike | Set up FastAPI, configuration, migrations, local PostgreSQL, health endpoints and deployment skeleton. Check the allowed frontend origins early. | Clean checkout starts using documented commands. Readiness detects database failure. Capture missing credentials by feature. |
| 2. First real records | Import three sourced founders from at least two startups. Include two founders with meaningfully different sectors. | Re-import twice and reorder input. IDs, counts and source links remain stable. A malformed import leaves the last good data available. |
| 3. Profile and authentication | Implement email and password registration and login, JWT validation, PDF and text preview, profile confirmation and revision checking. Use isolated test identities locally. | Two users can update their own profiles. Expired tokens fail and cross-account access yields no private data. |
| 4. Ranking and founder details | Implement eligible pool, alias rules, score contributions and source display. | With two contrasting candidate profiles, top results change for an explainable reason. A sparse profile produces an honest empty state. Check duplicate cofounder reasons and deterministic ties. |
| 5. Draft and review | Generate from evidence, persist edits, check revision and implement template fallback. | Remove the AI key and run the full drafting flow. Edit the subject in one tab and verify a stale edit in a second tab is rejected. |
| 6. Send dialog and saved drafts | Connect Send to the accessible MVP dialog and verify draft persistence. | The dialog displays the specified message. Closing it retains edits. Reload restores saved text. Clicking Send generates no delivery request or contacted status. |
| 7. Directory expansion and deferred research | Import completed founder snapshot. Audit distinct identities and run the email-finding sample below. | Report actual eligible founders and companies plus any shortfall against 300. Preserve earlier drafts through refreshed data. |
| 8. Hosted walkthrough and handoff | Deploy same revision to Render and Vercel, migrate Neon, import reviewed snapshot, then repeat the complete workflow from a fresh browser. | Record evidence of ranked result, source, reviewed draft, send-unavailable dialog and saved draft. Verify README setup and public methodology link from a signed-out browser. |

The implementation sequence is a small real directory → confirmed profile → explainable ranking → edited draft → send-unavailable dialog. Record any incomplete directory target honestly and document the self-send demonstration as an unmet assignment check.

## 8. Credentials and deployment checklist

| Where | Configuration for execution |
|---|---|
| Local | PostgreSQL development URL, generated development JWT secret. Use disposable accounts for authentication tests. |
| Neon | Pooled runtime connection string in Render secrets, separate migration connection with schema privileges. Test migrations against a disposable database before applying them to the deployment. |
| Render | Backend repository access, database URL, JWT signing secret, allowed Vercel origin. Optional AI provider key/model only after confirmation. |
| Vercel | Frontend repository access, public API base URL. Configure the production origin explicitly. |

Run migrations once per release, import after schema success, start the service with the platform-assigned port, then check liveness, readiness, authentication and one authenticated write. Use additive schema changes first so the previous service build still runs if rollback is needed. Record actual free-tier usage, request volume and AI usage at deployment. Hosting quotas and a provider's free offer are inputs to verify before enabling spend.

## 9. Founder-email research and submission evidence

After the product workflow works, choose a real sample across sectors and founding years. Record the sample selection rule and denominator before starting. For each founder check the company contact/team page and founder-published professional links. Record source, date, elapsed minutes and one classification: published individual work address, published general company inbox, inferred pattern or unknown. Record syntax and domain mail checks separately. A mail-enabled domain alone does not establish ownership or deliverability of an individual mailbox. Avoid trial messages to founders.

Report individual-address yield as published individual addresses divided by founders examined. For a sample of N founders, estimate cash per 1,000 researched as 1,000 × actual sample spend / N and hours per 1,000 as 1,000 × observed minutes / (60 × N). Keep fixed setup time separate. If a free allowance expires below that volume, model the excess at a verified rate or report the paid portion as unknown. State directory bias, missing data and uncertainty from extrapolating a small sample.

For the README include local setup, environment variable names, migration and import commands, demo steps and the unavailable sending feature. In the separate shareable Google Doc use the brief's heading order: Approach, Data sourcing, Email-finding method, Matching and personalisation, Tools and AI used, Tech stack and architecture, Costs, Limitations and trade-offs, and optional Beyond the product. Attach counts, sample findings, a worked match and actual costs. The form also asks for tool and repository links, portfolio and hours spent. Record those during execution. [Submission form](https://tally.so/r/KplXXz)

## 10. Email and password authentication with JWT

The React sign-up form collects a display name, email and password. The login form collects email and password. Both submit JSON to FastAPI from an allowed frontend origin. Because email ownership is unverified for this MVP, treat the address as a login identifier. Mailbox access and password reset are outside the current scope.

- Registration creates one user UUID per normalized email. Store the password as a salted scrypt hash. Use a minimum of 12 characters and a maximum of 128. Duplicate registrations return 409.
- Login verifies the password and issues a 30-minute application JWT containing the user UUID, session ID, issuer, audience and expiry. Use a server-side signing key and accept only the configured signing algorithm. Return a generic 401 for an incorrect email or password.
- React holds the JWT in memory and attaches it as an Authorization bearer token. Reload or expiry requires signing in again. Fetch the current account, profile and saved drafts after login.
- FastAPI validates the token and resolves an active database session on every protected request. Profiles and drafts use the authenticated user UUID for reads and writes. Logout revokes the current session. The user retains saved data and can recover it at their next sign-in.
- Test registration, incorrect passwords, stale tokens, account isolation, logout and returning access. Confirm that opening the Send dialog leaves every draft in draft status.
