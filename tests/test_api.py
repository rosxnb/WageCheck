from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from wagecheck.api import app, get_llm, get_store
from wagecheck.extraction.llm import LLMError, LLMNotConfigured, LLMQuotaExceeded
from wagecheck.store import DecisionStore

FACTS = {
    "work_date": "2026-12-01",
    "state": "CA",
    "city": "San Francisco",
    "hours_per_week": "40",
    "hours_in_city": "40",
    "pay_amount": "19.60",
    "pay_unit": "hour",
    "classification": "nonexempt",
    "industry": "other",
}


class FakeLLM:
    name = "fake/model"

    def __init__(self, answer=None, error: LLMError | None = None):
        self.answer, self.error = answer or {}, error

    def complete_json(self, system, user, schema):
        if self.error:
            raise self.error
        return self.answer


@pytest.fixture
def client(tmp_path: Path):
    store = DecisionStore(tmp_path / "decisions.db")
    app.dependency_overrides[get_store] = lambda: store
    yield TestClient(app)
    app.dependency_overrides.clear()


def use_llm(llm: FakeLLM) -> None:
    app.dependency_overrides[get_llm] = lambda: llm


def test_a_check_is_cited_recorded_and_replayable(client):
    body = client.post("/api/check", json={"facts": FACTS}).json()
    decision = body["record"]["decision"]
    assert decision["verdict"] == "violation"
    assert decision["required_rate"] == "19.61"  # a string, so no browser turns it into a float
    cited = {c["id"] for c in body["citations"]["rates"] + body["citations"]["rules"]}
    assert cited == set(decision["rule_ids"])

    record_id = body["record"]["id"]
    again = client.get(f"/api/decisions/{record_id}").json()
    assert again["replay"]["same"] is True
    assert client.get("/api/decisions").json()[0]["id"] == record_id
    assert client.get("/api/decisions/nope").status_code == 404


def test_bad_facts_are_refused(client):
    for change in ({"hours_per_week": "200"}, {"salary": "1"}, {"pay_amount": "-5"}):
        assert client.post("/api/check", json={"facts": FACTS | change}).status_code == 422


def test_every_sample_works_without_a_key(client):
    samples = client.get("/api/samples").json()
    assert len(samples) >= 5
    verdicts = set()
    for sample in samples:
        document = client.get(f"/api/samples/{sample['id']}").json()
        assert not document["extraction"]["warnings"], sample["id"]
        facts = document["extraction"]["facts"]
        record = client.post("/api/check", json={"facts": facts}).json()["record"]
        verdicts.add(record["decision"]["verdict"])
    assert verdicts == {"pass", "violation", "needs_info", "escalate"}


def test_extracting_text_and_files(client):
    quote = {"value": "20", "quote": "$20 an hour"}
    use_llm(FakeLLM({"pay_amount": quote}))
    by_text = client.post("/api/extract", json={"text": "Pay: $20 an hour"}).json()
    assert by_text["extraction"]["facts"]["pay_amount"] == "20"
    by_file = client.post("/api/extract-file", files={"file": ("a.txt", b"Pay: $20 an hour")})
    assert by_file.json() == by_text
    assert client.post("/api/extract", json={"text": "  "}).status_code == 422
    big = client.post("/api/extract-file", files={"file": ("a.txt", b"x" * (5 * 1024 * 1024 + 1))})
    assert big.status_code == 413


@pytest.mark.parametrize(
    ("error", "status"),
    [
        (LLMNotConfigured("Set GROQ_API_KEY"), 503),
        (LLMQuotaExceeded("out"), 429),
        (LLMError("groq: HTTP 400: internal detail"), 502),
    ],
)
def test_model_problems_are_explained_without_internals(client, error, status):
    use_llm(FakeLLM(error=error))
    response = client.post("/api/extract", json={"text": "Pay"})
    assert response.status_code == status
    assert "internal detail" not in response.text


def test_audit_and_export(client):
    content = b"worker,state\nA,CA\n"
    body = client.post("/api/audit", files={"file": ("p.csv", content)}).json()
    assert body["counts"]["needs_info"] == 1
    export = client.post("/api/audit/export", files={"file": ("p.csv", content)})
    assert export.headers["content-type"].startswith("text/csv")
    assert client.post("/api/audit", files={"file": ("p.csv", b"\xff\xfe")}).status_code == 422
    assert client.get("/api/decisions").json() == []  # payroll files are not stored


def test_other_host_names_are_refused(client):
    assert client.get("/api/health", headers={"host": "evil.example"}).status_code == 400
    assert client.get("/api/health").json() == {"status": "ok"}


def test_rates_are_public_with_their_review_state(client):
    body = client.get("/api/rates").json()
    assert {"title", "quote", "url", "reviewed_by"} <= set(body["rates"][0])
