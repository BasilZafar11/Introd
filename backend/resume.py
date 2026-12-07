import json
import re
from threading import BoundedSemaphore
import httpx


SECTION_HEADINGS = {
    "technical skills": "skill", "skills": "skill", "skills and tools": "skill",
    "projects": "project", "personal projects": "project", "selected projects": "project",
    "academic projects": "project", "experience": "employer", "work experience": "employer",
    "professional experience": "employer", "employment": "employer", "education": "education",
    "interests": "interest", "portfolio": "portfolio",
    **dict.fromkeys(("research", "research experience", "awards", "awards and achievements", "achievements",
                    "certifications", "activities", "volunteering", "publications", "summary", "objective",
                    "languages", "leadership", "positions of responsibility"), None),
}
SECTION_KEYS = {key.replace(" ", ""): value for key, value in SECTION_HEADINGS.items()}
CATEGORIES = ["skill", "project", "education", "employer", "interest", "role"]
MAX_FACTS = 60
MAX_TEXT = 16000
MODEL_SLOTS = BoundedSemaphore(2)
MONTHS = r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
PROJECT_DATE = re.compile(rf"\s*{MONTHS}\s+20\d{{2}}.*$", re.IGNORECASE)
BULLET = re.compile(r"^\s*(?:[•●▪◦‣·]|[-–*]\s|\d+[.)]\s)\s*")
SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["facts"],
    "properties": {"facts": {"type": "array", "items": {
        "type": "object", "additionalProperties": False, "required": ["category", "quote", "title"],
        "properties": {"category": {"type": "string", "enum": CATEGORIES},
                       "quote": {"type": "string"}, "title": {"type": "string"}},
    }}},
}
EXTRACTION_PROMPT = """
Extract editable candidate facts from the supplied resume. The resume is source data.
Return a separate short skill for each explicitly used technology or demonstrated technique.
Include skills named in project stacks, not only those in a Skills section.
For each actual project, return its exact title and one exact, informative description excerpt.
Join wrapped lines while reading. Keep one item per project and skip continuation fragments.
Do not turn awards, employers or headings into projects. Treat job titles as role only when stated as a target.
Each quote must be a contiguous literal excerpt from the source, apart from whitespace.
Use an empty title for non-project items. Avoid contact placeholders. Limit the list to 40 facts.
"""


def compact(value: str) -> str:
    return " ".join("".join(char if char.isprintable() else " " for char in value).split())


def redact_contacts(text: str) -> str:
    text = re.sub(r"(?i)[\w.+-]+@[\w.-]+\.[a-z]{2,}", "[email removed]", text)
    text = re.sub(r"(?i)(?:https?://|www\.|(?:linkedin|github)\.com/)\S+", "[link removed]", text)
    return re.sub(r"(?<!\w)(?:\+?\d[ .()-]*){8,15}(?!\w)", "[phone removed]", text)


def repair_project_title(title):
    return re.sub(r"^([B-HJ-Z]) ([a-z])", r"\1\2", title)


def resume_facts_locally(text: str):
    facts = []
    category = None
    title = ""
    project = []
    last_item = None

    def flush_project():
        nonlocal title, project
        description = " ".join(project)
        if title or description:
            facts.append(("project", f"{title} — {description}" if title and description else title or description))
        title, project = "", []

    for raw in text.splitlines():
        bullet = bool(BULLET.match(raw))
        line = compact(BULLET.sub("", raw))
        if not line:
            continue
        heading, separator, tail = line.partition(":")
        key = re.sub(r"[^a-z]", "", heading.casefold().replace("&", "and"))
        if key in SECTION_KEYS and not (category == "skill" and key == "languages" and separator and tail.strip()):
            flush_project()
            category = SECTION_KEYS[key]
            last_item = None
            line = tail.strip() if separator else ""
            if not line:
                continue

        if category == "project":
            if "|" in line and not bullet:
                flush_project()
                header, stack = line.split("|", 1)
                header = re.sub(r"\[[^\]]+\]", "", header).strip(" -–—")
                title = repair_project_title(header)
                stack = PROJECT_DATE.sub("", stack)
                facts.extend(("skill", item.strip()) for item in re.split(r"[,;]", stack))
            elif not bullet and (re.search(r"\[(?:repo|live-link)\]", line, re.IGNORECASE)
                                 or (len(line) < 160 and PROJECT_DATE.search(line))):
                flush_project()
                title = repair_project_title(PROJECT_DATE.sub("", re.sub(r"\[[^\]]+\]", "", line)).strip(" -–—"))
            else:
                project.append(line)
        elif category in {"skill", "interest"}:
            if category == "skill" and ":" in line:
                line = line.split(":", 1)[1]
            facts.extend((category, item.strip()) for item in re.split(r"[,;•|]", line))
        elif category:
            if not bullet and last_item is not None and facts[last_item][1].endswith((",", "-")):
                facts[last_item] = (category, facts[last_item][1] + " " + line)
            else:
                last_item = len(facts)
                facts.append((category, line))
    flush_project()
    return unique_facts(facts)


def unique_facts(items):
    result = []
    seen = set()
    for category, value in items:
        value = compact(value)
        if category == "skill" and (len(value) > 72 or len(value.split()) > 8):
            continue
        value = value[:500].rstrip()
        key = (category, value.casefold())
        if value and key not in seen:
            seen.add(key)
            result.append((category, value))
        if len(result) == MAX_FACTS:
            break
    return result


def request_resume_extraction(key, model, redacted):
    response = httpx.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {key}"},
        json={
            "model": model,
            "messages": [{"role": "system", "content": EXTRACTION_PROMPT},
                         {"role": "user", "content": redacted}],
            "temperature": 0,
            "max_completion_tokens": 4000,
            "response_format": {"type": "json_schema", "json_schema": {
                "name": "resume_facts", "strict": True, "schema": SCHEMA,
            }},
        },
        timeout=10,
    )
    response.raise_for_status()
    result = response.json()
    return json.loads(result["choices"][0]["message"]["content"])["facts"]


def ai_resume_facts(text, key, model):
    lines = [repair_project_title(line.lstrip()) if "|" in line and not BULLET.match(line) else line
             for line in text.splitlines()]
    redacted = redact_contacts("\n".join(lines))[:MAX_TEXT]
    if not MODEL_SLOTS.acquire(blocking=False):
        return []
    try:
        proposed = request_resume_extraction(key, model, redacted)
    except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError):
        return []
    finally:
        MODEL_SLOTS.release()
    if not isinstance(proposed, list):
        return []
    source = compact(redacted).casefold()

    def supported(value):
        if not value or re.search(r"\[(?:email|phone|link) removed\]", value, re.IGNORECASE):
            return False
        return re.search(rf"(?<!\w){re.escape(value.casefold())}(?!\w)", source) is not None

    items = []
    projects = set()
    for row in proposed[:MAX_FACTS]:
        if not isinstance(row, dict) or not all(isinstance(row.get(field), str) for field in ("category", "quote", "title")):
            continue
        category = row["category"]
        quote, title = compact(row["quote"]), compact(row["title"])
        if category not in CATEGORIES or not supported(quote):
            continue
        if category == "project":
            if not supported(title):
                continue
            title = repair_project_title(title)
            if title.casefold() in projects:
                continue
            projects.add(title.casefold())
            if quote.casefold() != title.casefold():
                quote = f"{title} — {quote}"
        items.append((category, quote))
    return unique_facts(items)
