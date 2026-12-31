#!/usr/bin/env python3
"""Generate a small fake resume PDF for testing the Scope 2 flow.
(The hunt rules allow only your own or a made-up resume - this is the made-up one.)
Run from backend/:  python -m scripts.make_fake_resume  ->  data/uploads/fake_resume.pdf
"""
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

TEXT = """Amrutha Tester
AI Engineer (mid-level, 4 years)

SKILLS
Python, FastAPI, React, LangChain, RAG, vector databases, Docker, PostgreSQL,
Git, prompt engineering, evaluation of LLM systems

EXPERIENCE
Software Engineer, ExampleCorp (2022-2026)
- Built retrieval-augmented chatbots for internal knowledge bases
- Shipped a resume-screening tool with an LLM pipeline
Junior Developer, StartupX (2021-2022)
- REST APIs in Python, React dashboards

EDUCATION
B.Tech Computer Science, 2021

TARGET ROLES
AI Engineer, Forward Deployed Engineer
"""


def main(out: str | None = None):
    out = out or str(Path(__file__).resolve().parent.parent / "data" / "uploads" / "fake_resume.pdf")
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(out, pagesize=A4)
    y = 800
    for line in TEXT.strip().splitlines():
        c.setFont("Helvetica-Bold" if line.isupper() and line.strip() else "Helvetica", 10)
        c.drawString(50, y, line)
        y -= 14
    c.save()
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
