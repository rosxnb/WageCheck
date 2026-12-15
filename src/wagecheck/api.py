"""HTTP API. It also serves the built web app, so one process is the whole product."""

import os
from datetime import date
from functools import cache
from importlib.metadata import version
from pathlib import Path
from typing import Annotated, Any, NamedTuple

from fastapi import Depends, FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from wagecheck.audit import Audit, AuditError, audit_csv, audit_to_csv
from wagecheck.extraction.documents import (
    MAX_BYTES,
    MAX_CHARACTERS,
    DocumentError,
    clean_text,
    read_document,
)
from wagecheck.extraction.extract import Extraction, extract
from wagecheck.extraction.llm import (
    LLM,
    LLMClient,
    LLMError,
    LLMNotConfigured,
    LLMQuotaExceeded,
)
from wagecheck.limits import DailyLimit, LimitReached
from wagecheck.models import PayFacts
from wagecheck.rates import Rate, load_rates
from wagecheck.reference import JURISDICTIONS
from wagecheck.samples import Sample, load_samples, sample_extraction
from wagecheck.sources import LegalRule, load_rules
from wagecheck.store import DecisionRecord, DecisionStore, Replay, replay


class Deployment(BaseModel):
    """How this server runs. `public` is the hosted demo: anyone can reach it and there is no
    login, so model reads are limited and decisions are kept in memory, shown only to the
    browser that made them."""

    public: bool = False
    reads_per_visitor: int = Field(default=10, ge=1)
    reads_per_day: int = Field(default=200, ge=1)
    checks_per_visitor: int = Field(default=200, ge=1)
    checks_per_day: int = Field(default=5000, ge=1)


@cache
def get_deployment() -> Deployment:
    """Read once from the environment, e.g. WAGECHECK_PUBLIC=1, WAGECHECK_READS_PER_DAY=100."""
    settings: dict[str, object] = {"public": os.environ.get("WAGECHECK_PUBLIC") == "1"}
    for name in ("reads_per_visitor", "reads_per_day", "checks_per_visitor", "checks_per_day"):
        if (value := os.environ.get(f"WAGECHECK_{name.upper()}")) is not None:
            settings[name] = value
    return Deployment.model_validate(settings)


Setup = Annotated[Deployment, Depends(get_deployment)]


@cache
def get_store() -> DecisionStore:
    if get_deployment().public:
        return DecisionStore()
    return DecisionStore(Path(os.environ.get("WAGECHECK_DB", "data/decisions.db")))


def get_llm() -> LLM:
    return LLMClient()


class Limits(NamedTuple):
    reads: DailyLimit
    checks: DailyLimit


@cache
def get_limits() -> Limits:
    d = get_deployment()
    return Limits(
        reads=DailyLimit("document reads", d.reads_per_visitor, d.reads_per_day),
        checks=DailyLimit("checks", d.checks_per_visitor, d.checks_per_day),
    )


Quota = Annotated[Limits, Depends(get_limits)]


def _visitor(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def count_read(request: Request, setup: Setup, quota: Quota) -> None:
    if setup.public:
        quota.reads.take(_visitor(request))


def count_check(request: Request, setup: Setup, quota: Quota) -> None:
    if setup.public:
        quota.checks.take(_visitor(request))


Store = Annotated[DecisionStore, Depends(get_store)]
Model = Annotated[LLM, Depends(get_llm)]


class RateView(Rate):
    title: str


class Citations(BaseModel):
    rates: list[RateView]
    rules: list[LegalRule]


class DocumentText(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(max_length=MAX_CHARACTERS + 1000)


class ExtractedDocument(BaseModel):
    text: str
    extraction: Extraction


class CheckRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    facts: PayFacts
    document_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    extraction_model: str | None = Field(default=None, max_length=100)


class CheckResponse(BaseModel):
    record: DecisionRecord
    citations: Citations


class ReplayResponse(CheckResponse):
    replay: Replay


class Problem(BaseModel):
    detail: str


app = FastAPI(
    title="WageCheck",
    version=version("wagecheck"),
    description="Checks US pay against the minimum wage. An engineering project, not legal advice.",
)
# Refusing other host names stops a web page elsewhere from reaching this local server.
# A hosted copy adds its own name: Render sets RENDER_EXTERNAL_HOSTNAME by itself.
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]", "testserver"] + [
    host.strip()
    for host in (
        os.environ.get("WAGECHECK_ALLOWED_HOSTS", "").split(",")
        + [os.environ.get("RENDER_EXTERNAL_HOSTNAME", "")]
    )
    if host.strip()
]
app.add_middleware(TrustedHostMiddleware, allowed_hosts=ALLOWED_HOSTS)


@app.exception_handler(LimitReached)
def limit_reached(_: Request, error: LimitReached) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=429)


@app.exception_handler(DocumentError)
@app.exception_handler(AuditError)
def unusable_file(_: Request, error: Exception) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=422)


@app.exception_handler(LLMError)
def model_problem(_: Request, error: LLMError) -> JSONResponse:
    if isinstance(error, LLMNotConfigured):
        return JSONResponse(
            {"detail": f"Reading documents needs a model key. {error}. The samples work without."},
            status_code=503,
        )
    if isinstance(error, LLMQuotaExceeded):
        return JSONResponse(
            {"detail": "The free model quota is used up. Try later, or enter the facts by hand."},
            status_code=429,
        )
    return JSONResponse(
        {
            "detail": "The model could not read this document. Try again, or enter the facts by hand."
        },
        status_code=502,
    )


def cite(rule_ids: tuple[str, ...]) -> Citations:
    wanted = set(rule_ids)
    return Citations(
        # Highest first, because that is the one that decides.
        rates=sorted(
            (_rate_view(r) for r in load_rates() if r.id in wanted), key=lambda r: -r.rate
        ),
        rules=[r for r in load_rules() if r.id in wanted],
    )


def _rate_view(rate: Rate) -> RateView:
    return RateView(**rate.model_dump(), title=JURISDICTIONS[rate.jurisdiction])


def _record_or_404(store: DecisionStore, decision_id: str) -> DecisionRecord:
    record = store.get(decision_id)
    if record is None:
        raise HTTPException(404, "There is no decision with that ID.")
    return record


def _read_upload(file: UploadFile, limit: int) -> bytes:
    content = file.file.read(limit + 1)
    if len(content) > limit:
        raise HTTPException(413, f"The file is larger than {limit // 1024 // 1024} MB.")
    return content


MODEL_ERRORS: dict[int | str, dict[str, Any]] = {
    code: {"model": Problem} for code in (422, 429, 502, 503)
}
Upload = Annotated[UploadFile, File()]


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/deployment")
def deployment(setup: Setup) -> Deployment:
    """Lets the web app tell visitors about the demo's limits."""
    return setup


@app.get("/api/samples")
def samples() -> list[Sample]:
    return load_samples()


@app.get("/api/samples/{sample_id}", responses={404: {"model": Problem}})
def read_sample(sample_id: str) -> ExtractedDocument:
    """A prepared document with a saved model answer, so it works without a key."""
    found = sample_extraction(sample_id)
    if found is None:
        raise HTTPException(404, "There is no sample with that ID.")
    text, extraction = found
    return ExtractedDocument(text=text, extraction=extraction)


@app.post("/api/extract", responses=MODEL_ERRORS, dependencies=[Depends(count_read)])
def extract_text(body: DocumentText, llm: Model) -> ExtractedDocument:
    text = clean_text(body.text)
    return ExtractedDocument(text=text, extraction=extract(text, llm))


@app.post(
    "/api/extract-file",
    responses={**MODEL_ERRORS, 413: {"model": Problem}},
    dependencies=[Depends(count_read)],
)
def extract_file(file: Upload, llm: Model) -> ExtractedDocument:
    text = read_document(_read_upload(file, MAX_BYTES))
    return ExtractedDocument(text=text, extraction=extract(text, llm))


@app.post("/api/check", responses={429: {"model": Problem}}, dependencies=[Depends(count_check)])
def check_pay(body: CheckRequest, store: Store) -> CheckResponse:
    record = store.record(body.facts, body.document_sha256, body.extraction_model)
    return CheckResponse(record=record, citations=cite(record.decision.rule_ids))


@app.get("/api/decisions", responses={403: {"model": Problem}})
def decisions(
    store: Store,
    setup: Setup,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    ids: Annotated[list[str] | None, Query(max_length=200)] = None,
) -> list[DecisionRecord]:
    """The latest decisions, or only those named in `ids`.

    The public demo answers only with `ids`, so a visitor sees the decisions their own browser
    made and never anyone else's facts.
    """
    if ids is not None:
        return store.chosen(ids)[:limit]
    if setup.public:
        raise HTTPException(403, "The public demo shows only the decisions made in your browser.")
    return store.latest(limit)


@app.get("/api/decisions/{decision_id}", responses={404: {"model": Problem}})
def decision(decision_id: str, store: Store) -> ReplayResponse:
    """The recorded decision, and what today's engine and rules say about the same facts."""
    record = _record_or_404(store, decision_id)
    return ReplayResponse(
        record=record, citations=cite(record.decision.rule_ids), replay=replay(record)
    )


@app.post("/api/audit", responses={413: {"model": Problem}, 422: {"model": Problem}})
def audit(file: Upload) -> Audit:
    """Nothing is stored, because a payroll file is personal data about many people."""
    return audit_csv(_decode(_read_upload(file, MAX_BYTES)))


@app.post("/api/audit/export", responses={413: {"model": Problem}, 422: {"model": Problem}})
def audit_export(file: Upload) -> Response:
    text = audit_to_csv(audit_csv(_decode(_read_upload(file, MAX_BYTES))))
    headers = {"Content-Disposition": f'attachment; filename="wagecheck-{date.today()}.csv"'}
    return Response(text, media_type="text/csv; charset=utf-8", headers=headers)


def _decode(content: bytes) -> str:
    try:
        return content.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise AuditError("The file is not a UTF-8 CSV.") from error


@app.get("/api/rates")
def rates() -> Citations:
    return Citations(rates=[_rate_view(r) for r in load_rates()], rules=list(load_rules()))


WEB = Path(os.environ.get("WAGECHECK_WEB", Path(__file__).parents[2] / "web" / "dist"))
if WEB.is_dir():  # absent in API-only development and in tests
    app.mount("/", StaticFiles(directory=WEB, html=True), name="web")
