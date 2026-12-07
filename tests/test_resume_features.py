from backend import resume


RESUME = """Alex Example
alex@example.test | +91 98765 43210 | https://portfolio.example.test
Projects
F raud Review API — [repo]|FastAPI, Scikit-learn, Apache Kafka, MySQLMarch 2026
• Built a review service that scores incoming transactions for
  fraud risk.
• Simulated a stream of incoming payments.
V enture Notes — [repo]|React, PostgreSQLJuly 2026
• Built an interactive market research map for founders.
Research
Presented a research poster.
A wards & Achievements
Won a college challenge.
Skills
Languages: Python, JavaScript, FastAPI
"""


def test_local_resume_groups_wrapped_projects_and_stack_skills():
    facts = resume.resume_facts_locally(RESUME)
    projects = [text for category, text in facts if category == "project"]
    skills = [text for category, text in facts if category == "skill"]
    assert len(projects) == 2
    assert projects[0].startswith("Fraud Review API — Built")
    assert "transactions for fraud risk." in projects[0]
    assert projects[1].startswith("Venture Notes — Built")
    assert {"FastAPI", "Scikit-learn", "Apache Kafka", "MySQL", "React", "PostgreSQL", "Python"}.issubset(skills)
    assert skills.count("FastAPI") == 1
    assert not any("college challenge" in project or "research poster" in project for project in projects)


def test_ai_quotes_are_grounded_and_contact_data_is_removed(monkeypatch):
    def extract(_key, _model, redacted):
        for private in ("alex@", "98765", "portfolio.example.test"):
            assert private not in redacted
        return [
            {"category": "skill", "quote": "FastAPI", "title": ""},
            {"category": "skill", "quote": "FastAPI", "title": ""},
            {"category": "skill", "quote": "Rust", "title": ""},
            {"category": "skill", "quote": "[email removed]", "title": ""},
            {"category": "project", "quote": "Built a review service that scores incoming transactions for fraud risk.",
             "title": "Fraud Review API"},
            {"category": "project", "quote": "Won a college challenge.", "title": "Imaginary product"},
        ]

    monkeypatch.setattr(resume, "request_resume_extraction", extract)
    assert resume.ai_resume_facts(RESUME, "fake", "fake") == [
        ("skill", "FastAPI"),
        ("project", "Fraud Review API — Built a review service that scores incoming transactions for fraud risk."),
    ]
