"""Append-only log of decisions, so any of them can be explained and replayed later.

It keeps the facts, the verdict and a fingerprint of the rules, but never the document itself:
pay documents are personal data, and the hash is enough to show which one was used.
"""

import hashlib
import json
import sqlite3
import uuid
from collections.abc import Iterator
from contextlib import closing, contextmanager
from datetime import UTC, datetime
from functools import cache
from importlib.resources import files
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from wagecheck.engine import ENGINE_VERSION, check
from wagecheck.models import Decision, PayFacts

SCHEMA = """
CREATE TABLE IF NOT EXISTS decisions (
    position INTEGER PRIMARY KEY AUTOINCREMENT,
    id TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL,
    facts TEXT NOT NULL,
    decision TEXT NOT NULL,
    engine_version TEXT NOT NULL,
    rules_sha256 TEXT NOT NULL,
    document_sha256 TEXT,
    extraction_model TEXT
);
CREATE TRIGGER IF NOT EXISTS decisions_never_change BEFORE UPDATE ON decisions
BEGIN SELECT RAISE(ABORT, 'decisions are append-only'); END;
CREATE TRIGGER IF NOT EXISTS decisions_never_go BEFORE DELETE ON decisions
BEGIN SELECT RAISE(ABORT, 'decisions are append-only'); END;
"""


@cache
def rules_sha256() -> str:
    rules = files("wagecheck").joinpath("rules")
    digest = hashlib.sha256()
    for name in ("minimum_wage.toml", "legal_rules.toml"):
        digest.update(rules.joinpath(name).read_bytes())
    return digest.hexdigest()


class DecisionRecord(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    created_at: datetime
    facts: PayFacts
    decision: Decision
    engine_version: str
    rules_sha256: str
    document_sha256: str | None = None
    extraction_model: str | None = None


class Replay(BaseModel):
    model_config = ConfigDict(frozen=True)

    recorded: Decision
    now: Decision
    same: bool
    engine_changed: bool
    rules_changed: bool


class DecisionStore:
    """Kept in a SQLite file, or in memory when no path is given.

    The public demo uses memory, so nothing a visitor enters is written to disk.
    """

    def __init__(self, path: Path | None = None) -> None:
        if path is None:
            # A shared-cache memory database lasts while one connection to it is open,
            # so this one stays open for the store's whole life.
            self._target, self._uri = f"file:{uuid.uuid4().hex}?mode=memory&cache=shared", True
            self._keep_alive = sqlite3.connect(self._target, uri=True, check_same_thread=False)
        else:
            self._target, self._uri = str(path), False
            path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.executescript(SCHEMA)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        # One short connection per call: simple, and safe across the API's worker threads.
        with closing(sqlite3.connect(self._target, timeout=10, uri=self._uri)) as db, db:
            db.row_factory = sqlite3.Row
            yield db

    def record(
        self,
        facts: PayFacts,
        document_sha256: str | None = None,
        extraction_model: str | None = None,
    ) -> DecisionRecord:
        entry = DecisionRecord(
            id=uuid.uuid4().hex,
            created_at=datetime.now(UTC),
            facts=facts,
            decision=check(facts),
            engine_version=ENGINE_VERSION,
            rules_sha256=rules_sha256(),
            document_sha256=document_sha256,
            extraction_model=extraction_model,
        )
        row = entry.model_dump(mode="json")
        row["facts"], row["decision"] = json.dumps(row["facts"]), json.dumps(row["decision"])
        names = list(row)
        with self._connect() as db:
            db.execute(
                f"INSERT INTO decisions ({', '.join(names)}) "
                f"VALUES ({', '.join(':' + n for n in names)})",
                row,
            )
        return entry

    def get(self, decision_id: str) -> DecisionRecord | None:
        with self._connect() as db:
            row = db.execute("SELECT * FROM decisions WHERE id = ?", (decision_id,)).fetchone()
        return _to_record(row) if row else None

    def latest(self, limit: int = 50) -> list[DecisionRecord]:
        with self._connect() as db:
            rows = db.execute(
                "SELECT * FROM decisions ORDER BY position DESC LIMIT ?", (limit,)
            ).fetchall()
        return [_to_record(row) for row in rows]

    def chosen(self, ids: list[str]) -> list[DecisionRecord]:
        """Only these decisions, newest first. The public demo shows visitors their own only."""
        marks = ", ".join("?" * len(ids))
        with self._connect() as db:
            rows = db.execute(
                f"SELECT * FROM decisions WHERE id IN ({marks}) ORDER BY position DESC", ids
            ).fetchall()
        return [_to_record(row) for row in rows]


def _to_record(row: sqlite3.Row) -> DecisionRecord:
    values = dict(row)
    del values["position"]
    values["facts"] = json.loads(values["facts"])
    values["decision"] = json.loads(values["decision"])
    return DecisionRecord.model_validate(values)


def replay(record: DecisionRecord) -> Replay:
    now = check(record.facts)
    return Replay(
        recorded=record.decision,
        now=now,
        same=now == record.decision,
        engine_changed=record.engine_version != ENGINE_VERSION,
        rules_changed=record.rules_sha256 != rules_sha256(),
    )
