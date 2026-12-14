"""Collects model answers: `uv run python -m eval.run --provider gemini --split dev`.

Every answer is saved, so a run that stops on a quota continues where it left off, and the report
can be rebuilt without calling a model.
"""

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

from eval.approaches import APPROACHES, Approach
from eval.documents import Document, build_documents
from eval.hard import FRESH_HARD_DOCUMENTS, HARD_DOCUMENTS
from wagecheck.extraction.llm import LLMClient, LLMError, LLMQuotaExceeded

RESPONSES = Path(__file__).parent / "responses"
SMALL_SAMPLE = 30


def small_sample(documents: list[Document]) -> list[Document]:
    """For providers with a small daily quota: one document from each of 30 held-out scenarios,
    in an order set by a hash of the name, so nobody chose them."""
    firsts = [d for d in documents if not d.development and d.id.endswith("-1")]
    return sorted(firsts, key=lambda d: hashlib.sha256(d.id.encode()).hexdigest())[:SMALL_SAMPLE]


def response_path(model: str, approach: Approach, document: Document) -> Path:
    return RESPONSES / model.replace("/", "_") / approach.name / f"{document.id}.json"


def saved_answer(model: str, approach: Approach, document: Document) -> dict | None:
    path = response_path(model, approach, document)
    if not path.exists():
        return None
    saved = json.loads(path.read_text(encoding="utf-8"))
    return saved if saved["fingerprint"] == approach.fingerprint(document.text) else None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", required=True)
    parser.add_argument("--model")
    parser.add_argument("--split", choices=["dev", "test", "small", "hard"], required=True)
    parser.add_argument("--pause", type=float, default=0, help="seconds between calls")
    args = parser.parse_args()
    load_dotenv(Path(__file__).parent.parent / ".env")

    documents = build_documents()
    if args.split == "small":
        documents = small_sample(documents)
    elif args.split == "hard":
        documents = [*HARD_DOCUMENTS, *FRESH_HARD_DOCUMENTS]
    else:
        documents = [d for d in documents if d.development == (args.split == "dev")]
    llm = LLMClient(args.provider, args.model)
    failures = 0
    # Document by document, so a run that stops early still compares like with like.
    for number, document in enumerate(documents, 1):
        for approach in APPROACHES:
            if saved_answer(llm.name, approach, document):
                continue
            started = time.perf_counter()
            record: dict = {"fingerprint": approach.fingerprint(document.text)}
            try:
                record["answer"] = llm.complete_json(*approach.prompt(document.text))
            except LLMQuotaExceeded as error:
                print(f"Stopped at {document.id}: {error}", file=sys.stderr)
                return 2
            except LLMError as error:
                failures += 1
                print(f"{document.id} {approach.name}: {error}", file=sys.stderr)
                continue
            record["seconds"] = round(time.perf_counter() - started, 2)
            path = response_path(llm.name, approach, document)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n", "utf-8")
            time.sleep(args.pause)
        print(f"{number}/{len(documents)} {document.id}", flush=True)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
