# Functional requirements · Resume extraction and template composer

## 1. Actors and access

The candidate uses the existing JWT session. FastAPI derives the owner from the authenticated session for profile and draft actions. Groq receives only processed resume text for a candidate who chose AI-assisted extraction. Render holds the provider key. The composer does not use the provider.

## 2. Resume intake contract

| ID | Requirement | Expected result |
|---|---|---|
| R-01 | Accept an authenticated multipart upload to `POST /api/v1/profile/resume/preview` with `file` and optional Boolean `use_ai`. | A text PDF within the existing 2 MB and 10-page limits proceeds. Old clients omitting the flag receive local extraction. |
| R-02 | Extract PDF text locally and keep it available in preview. | Invalid, encrypted or scanned PDFs show a recoverable error and the user can paste or enter facts. The original PDF stays out of profile storage. |
| R-03 | Normalize whitespace, preserve bullet and section signals, and redact emails, phone-like strings and links before provider calls. | Requests are capped at the existing 16,000-character input boundary and carry no account ID, founder data or draft data. |
| R-04 | Use a structured response with a category, verbatim evidence and optional project title represented as a string. | Reject unsupported categories, fabricated evidence, contact placeholders and whole-sentence skills. Keep exact quotes and project titles grounded in the submitted text. |
| R-05 | Treat uploaded text as data. | The provider receives extraction instructions and a document only. No provider tools or browsing are enabled. Output can only become editable proposed facts. |
| R-06 | Recognise stacked project technologies, bullet continuations and section changes. | Technologies become individual Skill facts. Project headers and associated text form coherent Project facts. Awards and unrelated sections do not inherit the Project category. |
| R-07 | Deduplicate repeated skills and constrain output. | Preview presents at most 60 proposed facts. Project descriptions and profile facts respect existing 500-character row limits. |
| R-08 | Use the local extractor if the provider is unavailable, over quota or returns no usable facts. | Return `extraction_method` of `ai` or `local`, and a short message when the chosen AI path falls back. |
| R-09 | Keep preview read-only. | `PUT /api/v1/profile` remains the sole confirmation path. Existing optimistic revision checks still apply. |

AI-assisted uploads are opt-in and deadline bounded. Use an account-scoped request limit and per-process concurrency cap to bound provider use. Do not log resume text, tokens, provider response bodies or the provider key. On a limit or timeout, finish this request locally. Do not retry the document on a different provider.

## 3. Review behaviour

The upload panel explains the AI option and the text it shares. The resulting review displays extraction method and fallback feedback. Editable fact rows keep their category and origin. A new preview replaces the previous unsaved resume proposals while keeping manual and pasted facts. Replacing a resume preview does not change the saved profile until the user confirms it. The extracted-text disclosure remains available for comparison, including when no facts were identified.

## 4. Template catalogue and rendering

| ID | Requirement | Expected result |
|---|---|---|
| T-01 | List templates at `GET /api/v1/draft-templates`. | A signed-in user receives twelve stable IDs, labels and intent descriptions. |
| T-02 | Accept `template_id`, `founder_id` and `expected_profile_revision` for preview and creation. | `POST /api/v1/drafts/preview` renders a read-only message. `POST /api/v1/drafts` renders and persists a new draft. Omitting `template_id` selects the default for existing clients. |
| T-03 | Resolve the founder and the candidate's confirmed facts on the server. | The output uses the existing SQL match evidence and has no invented familiarity, employment, vacancies, attachments or company claims. An unsupported match returns a recoverable validation response. |
| T-04 | Render fixed subject and body strings with bounded data values. | Each catalogue entry produces complete editable text. Unknown template IDs return 422. Subjects stay one line and within 170 characters. |
| T-05 | Keep evidence and version metadata with each draft. | New draft rows encode the selected template and version in the existing generator field. Existing draft rows remain readable and editable. No migration is required. |
| T-06 | Choose a template from the composer before creating a draft. | The user can preview, change the selection, and then create a separate draft. Opening or previewing another template preserves existing saved text and current editor changes. |
| T-07 | Keep existing edit and save semantics. | `PATCH /api/v1/drafts/{id}` uses the draft revision and stores user text. A stale revision returns 409. Outreach links reopen the stored draft. |
| T-08 | Keep the MVP Send confirmation. | Review shows the current content. Send opens the existing dialog and performs no send request or contacted update. |

## 5. Failure handling

| Condition | Response |
|---|---|
| Upload rejected before extraction | Explain size, format or PDF readability and maintain manual intake. |
| Provider disabled, rate-limited, busy, timed out or supplied no valid facts | Return local facts and explain that local extraction was used. |
| AI quotes facts outside the supplied document | Exclude unsupported rows. Retain supported output or use local extraction. |
| Candidate changes their profile during template selection | Return profile revision conflict and preserve the current editor. |
| Template unavailable or founder missing | Show a clear error and let the user return to selection or the directory. |
| Connection fails during draft save | Preserve unsaved subject and message in the editor for retry. |

## 6. Verification and release

1. Reproduce the original shape with a projects section, multiple tech stacks, broken heading words and wrapped bullets. Verify project grouping, standalone skills and section boundary handling.
2. Stub the provider and test that only redacted text reaches it, unsupported quotes are dropped, and model or JSON errors trigger the local path. Verify that an omitted opt-in never calls the provider.
3. On a synthetic resume, check the live provider against the configured model and strict schema. Keep contact information in the fixture synthetic.
4. Preview and render every template with a real SQL directory record and synthetic profile. Verify unique subjects or body text, no unresolved slots, and no Groq dependency.
5. Save template edits, choose another template and verify the first draft retains its changes. Sign out and back in to verify persistence.
6. In a browser, confirm modal text, keyboard dismissal and focus return. Inspect the flow for missing approval on upload, failed fallback messages and misleading send acknowledgements.
7. Deploy the API before the UI, because the original UI can still call the new API with omitted optional fields. Verify Render readiness and Vercel's production URL before the hosted walkthrough.
