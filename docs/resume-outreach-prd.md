# Product requirements · Resume review and outreach templates

## Problem and opportunity

Introd helps job seekers find founders in its curated Indian startup directory and start individual introductions. The current resume parser groups lines under the last known heading. The supplied review shows broken PDF words, technology stacks embedded in project headings, sentences split into independent facts, and research and awards mislabelled as projects. Every correction adds work before matching. The composer also offers one generic introduction, which gives users little control over why they are reaching out.

## Product outcome

A job seeker uploads a PDF, reviews a short list of specific skills and coherent projects, saves the facts they recognise, and obtains founder matches from SQL. They can compare 12 templates by purpose, fill one with their confirmed background and sourced founder context, edit it, and reopen the stored draft. AI is used for interpreting resume text. The email content comes from fixed, readable templates. The Send action opens the existing MVP dialog.

## Audience and use cases

| Audience | Typical input | Expected result |
|---|---|---|
| Student or early-career engineer | Dense PDF with project stacks and few formal roles | Technologies appear under Skills and project descriptions remain intact. |
| Career switcher | Projects, employers, education and a target sector | Projects and experience remain distinguishable. Personal interests can be added during review. |
| Returning Introd user | Existing confirmed profile and saved drafts | A new resume preview is editable. Existing drafts retain their text, and saved profile changes require confirmation. |
| Privacy-conscious applicant | A sensitive PDF or preference for local processing | Local preview and manual entry are available. Sharing with Groq requires a deliberate choice. |

## User journey

1. Sign in and open My profile. Choose a text PDF and, if desired, enable AI-assisted extraction. Read the explanation of what text is shared.
2. Review proposed skills, projects and other supported facts. Correct categories, remove irrelevant items, and add missing interests or role preferences. See whether AI or local parsing produced the preview. Use the extracted text to check claims when needed.
3. Save the reviewed profile and open the matched founders. Open a founder and inspect the linked public source behind the reason.
4. Open the composer, select an outreach intent, and preview a filled template before creating a saved draft. Keep the source and matching context in view.
5. Edit the subject and body, then save. Reopen the exact edits later from Outreach. Clicking Send shows the existing MVP message.

## Priorities and scope

| Priority | Capability | Product acceptance |
|---|---|---|
| P0 | AI PDF extraction through Groq with local fallback | At least one technology from a printed stack becomes a Skill. Wrapped descriptions resolve into coherent projects. Awards never leak into the Project category in the regression example. |
| P0 | Editable, source-backed review | The user can see, correct and confirm every proposed fact. Recommendations change only after save. |
| P0 | Twelve authored cold-email templates | A user can choose among all twelve intents, preview the filled message, create a draft, edit it, and reopen it. The system adds no invented facts or apparent job openings. |
| P0 | Separate extraction and rendering paths | Email preview and creation succeed while Groq is unavailable. Send opens the MVP dialog and leaves the draft intact. |
| P1 | Clear recovery | A failed provider call still yields a useful local preview. A scanned PDF offers pasted text or manual entry. |
| Later | OCR, additional file formats, and editor analytics | Reassess after measuring text PDF quality and user corrections. |

## Template catalogue

| Template | User intent | Personalisation |
|---|---|---|
| Project-led introduction | Lead with relevant work | Confirmed candidate fact and directory focus |
| Internship inquiry | Ask about internship or project opportunities | Candidate background and relevant team area |
| Early-career role inquiry | Introduce yourself for potential roles | Candidate experience and team focus |
| Product conversation | Ask about a product problem | Sourced focus and a concise question |
| Technical conversation | Discuss a technical topic | Candidate skill or project and team focus |
| Sector transition | Explain interest in a new sector | Confirmed background and selected company focus |
| Research conversation | Discuss an area of investigation | Candidate background and sourced topic |
| Small-project pitch | Ask whether a scoped contribution would be useful | Confirmed work and a question about a small project |
| Portfolio introduction | Offer to share examples | Confirmed project or skill with no invented link or attachment |
| Local ecosystem introduction | Connect around a location or local startup ecosystem | Candidate connection and published company context |
| Career advice request | Ask for one useful piece of advice | Candidate background and sourced company focus |
| Concise introduction | Make a short, direct first contact | Name, company and one supported connection |

## Success and rollout

- Evaluate a fixture based on the reported layout using synthetic names and project details. It must produce separate project records, extract stack technologies and exclude awards from projects.
- Test provider output that contains unsupported claims and verify that the application only proposes supported facts.
- Use a two-account browser walkthrough to check that profile and draft persistence remain private. Confirm that choosing and editing a template never changes a previously saved draft.
- Proposed quality targets for a later labelled sample of 20 text resumes are at least 90% precision on proposed skills and 85% precision on project boundaries. The release test is a regression check. These targets require a labelled sample and are not measured release outcomes.
- Roll out the UI with local extraction available. Enable Groq through Render configuration and test with a synthetic resume. Disable the server integration if provider availability or quality drops. Templates and matching continue to operate.

## Decisions and dependencies

Use the previously configured Groq account and the documented structured-output model, subject to the account's quota. The user approved setting the key on Render and keeping the existing Send dialog. Offer manual consent before each AI-assisted upload. Apply contact redaction as a reduction in exposure. Resume content can still contain names, employers and education. [Groq structured outputs](https://console.groq.com/docs/structured-outputs) · [Groq data handling](https://console.groq.com/docs/your-data)
