# Indian startup founder dataset

Collected on 7 December 2026 for the job-seeker outreach project.

## Deliverables

- `indian_startup_founders.csv` contains 300 distinct founders across 157 startups. UTF-8 with BOM supports spreadsheet imports.
- `indian_startup_founders.json` contains the same records with native arrays, integers, booleans, and null values for application imports.
- `collection_report.json` records coverage and missing values.
- `company_facts.json` contains selected factual fields retrieved from YC company pages. It includes candidates excluded from the final selection.
- `supplement_sources.json` contains factual records curated from six public Peak XV portfolio pages.
- `additional_candidates.json` preserves discovery URLs for extra candidates.
- `collect_founders.py` reproduces the exports from saved facts with `python data/collect_founders.py --offline`. Online collection needs Python, requests and beautifulsoup4, and refreshes uncached company pages only.

## Selection and provenance

FounderTrace's public India directory supplied initial discovery candidates. YC public India, city, and industry landing pages supplied additional candidates. Each of the 284 selected YC founder records was checked against the public company page, requiring country `IN`, company status `Active`, and founder active flag `true`. Their `source_url` identifies the company page that supplied the facts. These are directory checks, and independent confirmation with each company remains pending.

The remaining 16 founders come from Peak XV's public portfolio pages for Elivaas, Ethereal Machines, Mindgrove, Newtrace, SalarySe, and Ambak. The pages establish founder identities and an India connection. They do not supply a comparable operational or founder-active flag. These records carry `company_status=portfolio_listed_unconfirmed`, `founder_active=null`, and a distinct verification status. Ambak's founder header lists five people, while its descriptive narrative mentions three launch founders. All five header names are retained, and current roles need confirmation.

Deduplication uses source founder ID, normalized LinkedIn URL when available, and normalized name. Duplicate names are conservatively collapsed, which can omit different people sharing the same name. Companies with multiple founders occupy multiple rows.

Known founding years determine descending sort order. Of 300 founders, 191 belong to companies founded from 2020 onward, including 35 from 2024 onward. Known years range from 2011 through 2026. Older companies were included to meet the requested count. This is a founder dataset with a preference for newer startups, rather than a strict recent-founding-year cohort. YC batch is stored separately from founding year.

There are 32 missing founding years and 20 missing founder LinkedIn URLs. Missing values are blank in CSV and null or empty strings in JSON as appropriate. Founding years reflect the cited source's reported value and may differ from incorporation dates or other reports. For example, Peak XV's company pages supply 2016 for Ethereal Machines and 2021 for Mindgrove.

Sector tags use source tags for YC and manually normalized categories for the six supplemental companies. The role is the source's generic Founder label, with no inferred CEO or CTO designation. Location is company location and does not establish a founder's residence or nationality. Company status does not establish that the company is currently hiring.

Email research is deferred. Every email field is empty and marked `not_researched`.

## Source access

Discovery sources include https://foundertrace.com/places/india/ and https://www.ycombinator.com/companies/location/india. Supplemental sources use https://surge.peakxv.com/companies/{company-slug}. Individual provenance and retrieval timestamps appear in every exported record.

Collection used public pages without login. A query-based pagination attempt was rejected by automatic approval review and was not executed. Collection continued through permitted public landing and company pages. Stale source slugs that could not be resolved were skipped.
