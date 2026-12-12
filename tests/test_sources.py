from pathlib import Path

import httpx

from wagecheck.places import city_jurisdiction
from wagecheck.rates import load_rates
from wagecheck.reference import JURISDICTIONS, build_reference
from wagecheck.sources import CheckResult, check_sources, document_text, load_rules, normalise

ROOT = Path(__file__).parent.parent


def test_the_legal_reference_matches_the_rule_data():
    written = (ROOT / "docs/LEGAL_REFERENCE.md").read_text(encoding="utf-8")
    assert written == build_reference(), "run: uv run wagecheck reference"


def test_every_jurisdiction_has_a_title():
    assert {r.jurisdiction for r in load_rates()} == set(JURISDICTIONS)


def test_rate_and_rule_ids_never_collide():
    assert not {r.id for r in load_rates()} & {r.id for r in load_rules()}


def test_each_rate_appears_in_its_own_quote():
    for rate in load_rates():
        short = str(rate.rate).removesuffix(".00")
        assert f"${short}" in rate.quote, rate.id


def test_source_check_tells_changed_from_unreachable():
    found, changed, blocked = load_rules()[:3]

    def fetcher(url: str) -> str:
        if url == found.url:
            return f"<b>{found.quote.upper()}</b>"
        if url == changed.url:
            return "a different page"
        raise httpx.ConnectError("blocked")

    results = {s.id: r for s, r in check_sources([found, changed, blocked], fetcher)}
    assert results == {
        found.id: CheckResult.FOUND,
        changed.id: CheckResult.CHANGED,
        blocked.id: CheckResult.UNREACHABLE,
    }


def test_layout_does_not_hide_a_quote():
    page = document_text(
        b"<p>must  be <b>pa\xc3\xafd</b>\n the worker&#8217;s wage</p>", "text/html"
    )
    assert normalise("be païd the worker's wage") in normalise(page)


def test_city_names_match_exactly_or_not_at_all():
    assert city_jurisdiction("San Jose") == city_jurisdiction("San José") == "US-CA-SJ"
    assert city_jurisdiction("East Los Angeles") is None
