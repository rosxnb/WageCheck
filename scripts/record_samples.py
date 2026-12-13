"""Records the model's answers for the prepared samples: `uv run python scripts/record_samples.py`.

Run it again when the extraction prompt changes.
"""

import json
from pathlib import Path

from dotenv import load_dotenv

from wagecheck.engine import check
from wagecheck.extraction.extract import (
    SYSTEM_PROMPT,
    build_extraction,
    extraction_schema,
    user_prompt,
)
from wagecheck.extraction.llm import LLMClient

ROOT = Path(__file__).parent.parent
OUTPUT = ROOT / "src/wagecheck/samples/samples.json"

SAMPLES = [
    (
        "city-rate",
        "Offer letter, San Francisco",
        "Pay meets the state rate but not the city's",
        """Harbor & Finch Books
1440 Larkin Street, San Francisco, CA

November 2, 2026

Dear Priya,

We are delighted to offer you the position of Bookseller at Harbor & Finch Books, an independent bookstore. Your first day will be November 16, 2026.

You will work 32 hours per week, all of them at our San Francisco, California store. Your rate of pay will be $18.75 per hour. This is a non-exempt position, so you will be paid overtime when you earn it.

After 90 days you will be eligible for a $250 bonus and our book discount.

Warm regards,
Elena Finch""",
    ),
    (
        "monthly-salary",
        "Email, monthly salary",
        "A salary that looks fine until it is converted correctly",
        """Subject: Front desk role

Hi Marcus,

Great to meet you on Thursday! We'd like you to run the front desk at Lindqvist Dental Supply, our wholesale office in San Francisco, California. You'd start on December 1, 2026.

It's a salary of $3,380 a month for a 40 hours per week schedule, always on site in San Francisco. The job is nonexempt. Four weeks at 40 hours works out to more than $21 an hour, so you're well above minimum wage.

Let me know by Friday!
Anna""",
    ),
    (
        "fast-food",
        "Hiring form, fast food chain",
        "California's separate fast food rate",
        """NEW HIRE FORM
Employee: Tomas Reyes
Title: Crew Member
Employer: Copper Griddle, a counter-service burger chain with 340 locations nationwide
First day of work: 12/01/2026
Work location: Fresno, California (this restaurant only)
Hours: 25 hours per week
Base pay: $18.50 per hour
FLSA status: Nonexempt""",
    ),
    (
        "missing-facts",
        "Short note, facts missing",
        "The answer depends on things the note does not say",
        """Hi Jo, welcome aboard! Starting January 11, 2027 you'll be paid $19.75 an hour, 30 hours per week, at our San Francisco, CA location. All shifts are there. You are non-exempt. See you Monday!""",
    ),
    (
        "other-city",
        "Offer letter, Palo Alto",
        "A city whose rate we have not researched",
        """Dear Wen,

Orchard Lane Accounting, a bookkeeping firm, is pleased to offer you the role of Office Assistant from November 16, 2026.

You will work 40 hours per week, entirely at our Palo Alto, California office, at $18.00 per hour. The position is non-exempt.

Sincerely,
Harold Voss""",
    ),
    (
        "pass",
        "Offer letter, Houston",
        "A clear pass under federal law",
        """Dear Andre,

We are pleased to offer you the position of Warehouse Associate with Bluebonnet Freight, a trucking company, starting November 30, 2026.

You will work 40 hours per week at our Houston, Texas warehouse at $17.25 per hour. The position is non-exempt and does not receive tips.

Regards,
People Team""",
    ),
]  # fmt: skip


def main() -> None:
    load_dotenv(ROOT / ".env")
    llm = LLMClient("gemini")
    saved = []
    for id, title, shows, text in SAMPLES:
        answer = llm.complete_json(SYSTEM_PROMPT, user_prompt(text), extraction_schema())
        extraction = build_extraction(text, answer, llm.name)
        print(id, check(extraction.facts).verdict, *extraction.warnings, sep=" | ")
        saved.append(
            {"id": id, "title": title, "shows": shows, "text": text, "model": llm.name,
             "answer": answer}
        )  # fmt: skip
    OUTPUT.write_text(json.dumps(saved, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
