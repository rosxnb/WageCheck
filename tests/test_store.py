import sqlite3
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from wagecheck.models import PayFacts, PayUnit, Verdict
from wagecheck.store import DecisionStore, replay

FACTS = PayFacts(work_date=date(2026, 12, 1), pay_amount=Decimal("19.610"), pay_unit=PayUnit.HOUR)


@pytest.fixture
def store(tmp_path: Path) -> DecisionStore:
    return DecisionStore(tmp_path / "log" / "decisions.db")


def test_a_decision_survives_a_round_trip_exactly(store):
    saved = store.record(FACTS, document_sha256="a" * 64, extraction_model="m")
    assert store.get(saved.id) == saved
    assert str(saved.facts.pay_amount) == "19.610"  # no float on the way
    assert store.get("missing") is None


def test_latest_comes_first(store):
    ids = [store.record(FACTS).id for _ in range(3)]
    assert [r.id for r in store.latest(2)] == [ids[2], ids[1]]


@pytest.mark.parametrize("change", ["UPDATE decisions SET facts = '{}'", "DELETE FROM decisions"])
def test_the_log_is_append_only(tmp_path, change):
    path = tmp_path / "decisions.db"
    DecisionStore(path).record(FACTS)
    with sqlite3.connect(path) as db, pytest.raises(sqlite3.IntegrityError, match="append"):
        db.execute(change)


def test_a_memory_store_keeps_decisions_between_calls_and_apart_from_others():
    memory = DecisionStore()
    saved = memory.record(FACTS)
    assert memory.get(saved.id) == saved
    assert DecisionStore().get(saved.id) is None


def test_chosen_returns_only_the_named_decisions_newest_first(store):
    ids = [store.record(FACTS).id for _ in range(3)]
    assert [r.id for r in store.chosen([ids[0], ids[2], "missing"])] == [ids[2], ids[0]]


def test_replay_reports_what_changed(store):
    saved = store.record(FACTS)
    assert replay(saved).same
    older = saved.model_copy(
        update={
            "decision": saved.decision.model_copy(update={"verdict": Verdict.PASS}),
            "engine_version": "0.9.0",
        }
    )
    result = replay(older)
    assert (result.same, result.engine_changed, result.rules_changed) == (False, True, False)
