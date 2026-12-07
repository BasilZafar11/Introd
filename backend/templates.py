from dataclasses import dataclass


@dataclass(frozen=True)
class Template:
    label: str
    description: str
    subject: str
    paragraphs: tuple[str, ...]


TEMPLATES = {
    "project-led": Template(
        "Project-led introduction", "Lead with a piece of relevant work.", "A project and an introduction to {company}",
        ("One part of my background I'd like to share is {fact}.",
         "I came across {company} while exploring {focus}. Would you be open to a short conversation about how your team approaches this area?"),
    ),
    "internship": Template(
        "Internship inquiry", "Ask about an internship or short project.", "Internship inquiry at {company}",
        ("I'm exploring internship opportunities. One part of my background I'd like to build on is {fact}.",
         "I came across {company} while looking into {focus}. Would you be open to discussing whether an intern could contribute to a project on your team?"),
    ),
    "early-career": Template(
        "Early-career role inquiry", "Ask about potential early-career roles.", "Early-career opportunities at {company}",
        ("I'm exploring early-career roles and wanted to introduce myself. A relevant part of my background is {fact}.",
         "I found {company} while looking into {focus}. If there is someone I should speak with about future roles, I'd appreciate being pointed in the right direction."),
    ),
    "product": Template(
        "Product conversation", "Ask how the team approaches a product problem.", "A product question for {company}",
        ("I came across {company} while researching {focus}. I'm curious how your team decides which customer problem to tackle first.",
         "For context, I've been working from this part of my background: {fact}. If you have a moment, I'd appreciate hearing how you approach that decision."),
    ),
    "technical": Template(
        "Technical conversation", "Start with an engineering question.", "An engineering question for {company}",
        ("I wanted to reach out after finding {company} while exploring {focus}. A relevant part of my background is {fact}.",
         "Would you be open to sharing one technical trade-off your team has had to make in this area? I'd be happy to keep it to a short conversation."),
    ),
    "sector-transition": Template(
        "Sector transition", "Explain why you're exploring a new area.", "Exploring {focus} and the work at {company}",
        ("I'm exploring work connected to {focus} and came across {company}. The experience I'd bring from my current background is {fact}.",
         "What would you suggest someone with that background learn first to become useful to a team like yours?"),
    ),
    "research": Template(
        "Research conversation", "Ask about an area you want to investigate.", "A research conversation on {focus}",
        ("I'm looking at questions related to {focus} and came across {company}. One starting point from my background is {fact}.",
         "Would you be open to a short exchange about an underexplored question you see in this area?"),
    ),
    "small-project": Template(
        "Small-project pitch", "Explore a focused way to contribute.", "A possible small project with {company}",
        ("I found {company} while exploring {focus}. For context, one thing I can bring is {fact}.",
         "I'd like to explore whether a small, clearly scoped project could be useful to your team. Would a short conversation about what would help be worthwhile?"),
    ),
    "portfolio": Template(
        "Portfolio introduction", "Offer to share a relevant example.", "Work samples for {company}",
        ("I came across {company} while learning about {focus}. One example from my background is {fact}.",
         "If that overlaps with what your team is working on, I'd be glad to share a short walkthrough. Would that be useful?"),
    ),
    "local": Template(
        "Local ecosystem introduction", "Connect around the startup's local ecosystem.", "An introduction to {company} in {location}",
        ("I'm getting to know the startup ecosystem around {location} and came across {company}. For context, part of my background is {fact}.",
         "I'd appreciate hearing what you've found useful about building there. Would you be open to a brief introduction?"),
    ),
    "advice": Template(
        "Career advice request", "Ask for one piece of practical advice.", "One question about working in {focus}",
        ("I came across {company} while exploring {focus}. A relevant part of my background is {fact}.",
         "What's one skill or project you would recommend someone develop before approaching a team like yours? Even a short reply would help."),
    ),
    "concise": Template(
        "Concise introduction", "Keep the first message short and direct.", "A quick introduction for {company}",
        ("I found {company} while looking into {focus}. My relevant background is {fact}.",
         "Would you be open to a brief conversation?"),
    ),
}


def render_template(template_id, founder, sender, evidence):
    template = TEMPLATES[template_id]
    company = founder.company
    match = evidence[0]
    focus = match["directory_value"] if match["kind"] != "location_preference" else (
        company.sectors[0] if company.sectors else "startups in " + company.location
    )
    fact = match["candidate_text"].strip(" .")
    if match["kind"] == "location_preference":
        candidate = next((item["candidate_text"] for item in evidence if item["kind"] != "location_preference"), None)
        fact = candidate or "my interest in working in " + fact
    values = {
        "company": company.name, "location": company.location, "focus": focus,
        "fact": "“" + fact + "”",
    }
    subject = " ".join(template.subject.format_map(values).split())[:170]
    body = "\n\n".join([f"Hi {founder.name.split()[0]},",
                         *(paragraph.format_map(values) for paragraph in template.paragraphs),
                         f"Thanks,\n{sender}"])
    return subject, body
