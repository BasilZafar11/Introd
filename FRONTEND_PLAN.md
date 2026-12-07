# Introd frontend execution plan

## What the first release must demonstrate

A job seeker can explain why they picked a particular Indian startup founder, show the public fact behind that choice, edit a short introduction, open the MVP send dialog, and reopen their saved draft afterwards. Build this journey with one well-researched founder first. Expand coverage once it works. The requested directory target is 300 founders. Use live API results for visible counts. The current snapshot has 300 founder records.

The internship brief gives a working real sample priority over visual polish. It also asks for a separate methodology document. Save evidence during implementation: one corrected profile fact, the resulting ranking, the founder source, the edited email, the send dialog and the saved draft entry. These examples will support the matching, sourcing, costs and limitations sections of that document. [Proofr assignment, sections 3–6](<C:/Users/basil/Downloads/Proofr _ Tech Internship Assignment Brief.pdf>)

## How the references translate into screens

| Reference | What the reference actually does | Decision for Introd |
|---|---|---|
| [Mapped](https://mpped.com/) | Shows what the tool extracted from the résumé and answers. Its ranked rows surface a common connection. During email review the person’s experience sits alongside the message. | Keep evidence visible at each decision. Let users correct extracted facts, put the strongest reason in the results row, and keep source facts within reach while editing. Replace US recruiting signals with the candidate’s work, interests and the startup’s product. |
| [High Finance Residency](https://highfinanceresidency.com/) | Opens with an audience-specific promise, a primary application action and a secondary way to explore. Its curriculum moves from a compact module index into skills and concrete outputs. | Give the landing page one primary action and an example users can inspect. Apply the index/detail pattern to founders. A user should be able to scan several names, then open one to understand the evidence. Use real product output as proof. |
| [Supplied recording](<C:/Users/basil/AppData/Local/Packages/Microsoft.ScreenSketch_8wekyb3d8bbwe/TempState/Recordings/20261207-1128-49.3733010.mp4>) | Sampled frames in the 10.8-second clip show a narrow left rail, a large light working surface, blue selections in a scheduling grid at about 0–3 seconds, a calendar around 6 seconds and a serif headline on a tinted end card around 9 seconds. | Carry the persistent navigation, quiet work surface and clear selected state into the workspace. Use editorial type on the public page. For assignment-scale activity, a chronological list lets a reviewer find one saved draft faster than a month grid. Calendar, bulk selection and scheduled sends are later options. |

## Navigation and visual system

Use three signed-in destinations: **Founders**, **Outreach**, **My profile**. A draft belongs to a founder and is reachable again through Outreach. New users land on profile setup. Returning users with a confirmed profile land on Founders. Preserve the original destination across sign-in. The browser Back button should restore the previous search, page, selected row and scroll position.

Proposed visual direction: warm off-white public background, dark ink headings, white workspace panels, deep blue primary actions, thin neutral separators. Use Instrument Serif for the landing headline and Source Sans 3 for the interface. Set body and editable text at 16px, metadata at 14px, with a readable message width near 65 characters. Use sentence case, visible focus rings and text labels alongside status colors. Reserve saturated blue for the next action, links and selection. Use a founder’s initials when a photo is unavailable.

Desktop layout proposal: a 192px labelled navigation rail, flexible center, and a 320–360px context panel when the editor has sufficient space. Below roughly 1100px move the context into an expandable section. Below 760px use a single column, labelled mobile navigation and full-page founder details. At 360px the founder’s name, startup, match reason and next action must fit without sideways scrolling. A mobile keyboard must leave the focused field and send controls reachable.

## Screen specifications

### 1. Public entry and sign-in

At `/`, lead with “Find Indian startup founders whose work connects to yours.” Pair **Build my profile** with **See an example match**, an anchor to one worked example. Show the candidate fact, one public company fact and a two-sentence email excerpt using the same facts. Label the example candidate as illustrative and link the company source. Follow with a short explanation of profile review, matching and drafting. Keep the application action visible after the example.

Use email and password registration and login. Registration collects the display name, email and password. FastAPI issues a 30-minute JWT that React keeps in memory. A new account opens profile setup. Ask the user to sign in again on reload or expiry, then reopen their saved work. Clear account data from memory on logout.

### 2. Profile intake and fact review

At `/profile`, offer a pasted profile plus short answers as the first complete input path. Ask “What have you built or worked on?” and “What kind of startup or problem interests you?” Education, previous employers, skills, interests and projects should each have an editable place. A student can proceed with a project and interest alone. Offer text-based PDF upload through the resume preview endpoint. Display accepted format and the server’s size limit before selection, a replace action afterwards, and a paste alternative on parse failure.

**Review my profile** opens the extracted facts grouped by category. Each item shows its origin, such as pasted text, an answer or CV. Allow correction, removal and addition. Keep the original inputs when extraction fails. When extraction yields no useful facts, offer manual entry immediately. **Save and find founders** commits the reviewed version. Later edits trigger fresh recommendations. An existing draft keeps its original evidence until the user explicitly requests another version.

### 3. Ranked founders

At `/founders`, put the result count and a link to the current profile above the list. Desktop columns are rank, founder and role, startup, strongest match reason, and location if space permits. On mobile show name and company on the first line, role and city below, then the reason. Give the reason enough width to be a sentence. A bare percentage tells the job seeker too little to choose a recipient.

Start with search by founder or startup and a sector filter drawn from the actual dataset. Store filters and page in the URL. Apply filters to the full ranked result set before pagination. Announce the updated count and reset to page one on a filter change. Distinguish an incomplete candidate profile, zero evidence-backed matches, no results for a filter, and a network failure. Each gets its own action: complete profile, add a project or interest, clear filters, or retry.

Use a real fixture from the CSV: Kailash Labs is listed in Bengaluru with deep learning and edge computing semiconductor tags. For an illustrative candidate who built an on-device inference project, a defensible reason is “Your on-device inference project overlaps with Kailash Labs’ listed focus on edge computing.” Link the company record. Do not infer that the founder built the same project, attended the candidate’s college or is hiring. [Founder dataset](data/indian_startup_founders.csv)

### 4. Founder detail

At `/founders/:id`, show name, current role, startup, location and **Draft an introduction**. Put “Why this founder” immediately below. Pair the exact confirmed candidate fact with a separately attributed company or founder fact. Follow with company background, sourced experience and source links. Distinguish accelerator batch from founding year and company location from founder residence. When earlier experience is missing, show the known current role and a short coverage note. When email research is incomplete, label it “Email not researched.”

The detail is a full route even when displayed alongside the desktop list. Deep links and refresh must restore the correct person. Use a stable backend identity. The backend chat identified that locally assigned row IDs can change after sorting. Verify that a refreshed dataset cannot change which founder an existing draft references.

### 5. Composer and email review

Open or create the founder’s draft. Show intended founder, editable subject and plain-text message. Beside the editor, display the candidate fact and source-backed founder or company fact used in generation. On mobile, put those facts in a disclosure above the subject. Use a short opening that explains the connection, one concrete example of the candidate’s work and one straightforward request. Avoid invented familiarity, employment claims and promises of an attachment.

Support generating, editable, saving, saved and save-failed states. Keep typed text on error. If the user requests a rewrite, keep the original until they choose **Use this version**. When generation is unavailable, offer manual composition from the same evidence. A free server-side template can supply the initial draft. The identity and availability of the “Xapi” provider remain unresolved and need not block this flow.

**Review email** shows the intended founder, subject and body. **Send email** opens a dialog with the title **Email sending is unavailable** and the message **This feature is not operational in this MVP.** Close returns focus to Send and preserves the draft and editor text.

### 6. Saved drafts

At `/outreach`, show saved drafts with founder, subject and last saved time. A row opens the saved draft in the editor. Show an empty state that links to Founders. Clicking Send leaves the draft status intact.

## React and FastAPI handoff

Use React on Vercel, FastAPI on Render and Neon behind FastAPI, as agreed. TypeScript and Vite are proposed implementation choices. Organize the client into profile, founders, drafts and outreach features with shared navigation, labelled fields, async feedback and an authenticated API client. Keep filters in the URL, editable text in form state and saved records on the server. Clear account-scoped cached data on sign-out. Put the public API base URL in the browser build. FastAPI keeps the signing secret on Render.

Agree on the following operation contracts with the backend plan before wiring live data. Endpoint names can follow the backend’s published schema.

| Operation | Client sends | Response the UI needs | Failure behavior |
|---|---|---|---|
| Establish or restore session | Registration fields or login credentials | User, session validity, profile completion | Return to requested route after authentication |
| Extract and confirm profile | Input text or supported file, answers, then corrected facts | Fact IDs, origins, validation messages, saved profile version | Preserve inputs and offer manual correction |
| List matches | Profile version, query, sector, page | Stable founder IDs, rank, reason, total, page metadata | Ignore stale responses when filters change rapidly |
| Load founder | Stable founder ID | Role, company, sourced facts, match evidence, contact research state | Handle removed record with a route back to results |
| List saved drafts | Offset and optional founder ID | Draft IDs, subject, status and saved time | Keep the previous list until a retry succeeds |
| Generate and save draft | Founder ID, evidence IDs, edits and draft version | Draft ID, saved text, revision and saved time | Preserve edits on version conflict and allow comparison |

## Execution order and exit criteria

| Order | Work package | Completion check |
|---|---|---|
| 1 | Agree on sample founder, candidate fixture, stable IDs, source fields, session and draft states. Build a thin routed React shell with fixture responses. | Navigate from profile to a founder and back on desktop and phone. A direct founder URL survives refresh. |
| 2 | Implement paste intake, manual editing, confirmation and session restoration. Integrate profile API. | Remove one incorrectly extracted skill, reload, and verify the saved profile excludes it. |
| 3 | Integrate ranked results, filter/search and source-linked detail. Add sparse records alongside the rich sample. | Changing candidate interests changes an explainable result. An empty email or missing biography still renders a usable detail. |
| 4 | Integrate generation, edit/save, saved drafts and the Send dialog. | Change the subject and a sentence. Open and close the dialog, then reopen the saved draft after signing in again. |
| 5 | Finish public entry, typography, mobile layout, focus handling and errors. Integrate PDF input only when the parser is ready. | Complete the journey by keyboard and at 360px. A parsing or generation failure still permits manual progress. |
| 6 | Verify Vercel deep-link routing, production API origin, authentication and the Send dialog on the hosted build. Capture evidence for the methodology document. | Repeat the walkthrough in a fresh browser session on the deployed URL. Confirm the saved draft is private and remains editable. |

The brief lists 7 December 2026 at 6 PM IST. If execution time is tight, prioritize packages 1–4 and the deployed walkthrough. Demonstrate a confirmed profile, one sourced match, an edited draft and the Send dialog. Record the assignment's self-send demonstration as incomplete.

## Acceptance walkthrough for the reviewer

1. Enter an illustrative candidate with one edge-computing project and a second, unrelated interest. Correct one extracted fact and save.
2. Open a ranked founder, read the reason aloud and follow the public source. Confirm that the wording distinguishes the startup’s work from the founder’s personal history.
3. Return to the same filtered list. Change the profile and verify the ranking or explanation updates. Reopen the intended founder via a direct URL.
4. Generate an introduction, edit it, navigate away and reopen it. Verify the saved subject and body. Test recovery from a failed save before opening the Send dialog.
5. Click Send and check the MVP dialog copy. Close the dialog and verify the editor retains the draft.
6. Repeat the essential path on mobile and by keyboard. Check field labels, visible focus, modal focus return, announced errors and color-independent state labels. Verify another signed-in account cannot see the first user’s profile, draft or history.

The first build decision is the one-founder walkthrough. It exercises every dependency that determines whether this product works, and it gives us a real screen and message to use when polishing the landing page.
