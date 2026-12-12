"""Where every rate and rule comes from, and whether the source still says it."""

import io
import re
import tomllib
import unicodedata
from collections.abc import Callable, Iterable
from datetime import date
from enum import StrEnum
from functools import cache
from html import unescape
from importlib.resources import files
from typing import Literal

import httpx
from pydantic import BaseModel, ConfigDict


class ReadVia(StrEnum):
    DIRECT = "direct"  # a script can fetch the page
    BROWSER = "browser"  # the site refuses scripts, so it was read in a browser
    SEARCH_EXCERPT = "search-excerpt"  # only an excerpt was seen, the page itself was not opened


class Source(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str
    source: str
    url: str
    quote: str
    checked: date
    read_via: ReadVia
    reviewed_by: str


class LegalRule(Source):
    topic: str
    conclusion: str
    strength: Literal["statute", "regulation", "court", "guidance"]
    used_by: str


def read_rules_file(name: str) -> dict:
    text = files("wagecheck").joinpath("rules", name).read_text(encoding="utf-8")
    return tomllib.loads(text)


@cache
def load_rules() -> tuple[LegalRule, ...]:
    rules = tuple(
        LegalRule.model_validate(row) for row in read_rules_file("legal_rules.toml")["rule"]
    )
    if len(rules) != len({r.id for r in rules}):
        raise ValueError("duplicate rule id")
    return rules


class CheckResult(StrEnum):
    FOUND = "found"
    CHANGED = "changed"  # the page opened but the quote is gone: a person must look
    UNREACHABLE = "unreachable"


def normalise(text: str) -> str:
    """Reduce layout noise so a quote matches its source: whitespace, ligatures, curly quotes."""
    text = unicodedata.normalize("NFKC", text).translate({0x2019: "'", 0x201C: '"', 0x201D: '"'})
    return re.sub(r"\s+", "", text).casefold()


def document_text(content: bytes, content_type: str) -> str:
    if content.startswith(b"%PDF"):
        from pypdf import PdfReader

        return "\n".join(page.extract_text() for page in PdfReader(io.BytesIO(content)).pages)
    text = content.decode("utf-8", errors="replace")
    if "xml" in content_type or "html" in content_type:
        text = re.sub(r"(?is)<(script|style).*?</\1>", "", text)
        text = unescape(re.sub(r"<[^>]+>", " ", text))
    return text


def fetch_url(url: str) -> str:
    """eCFR pages refuse scripts, but the same text is served by its public API."""
    match = re.fullmatch(r"https://www\.ecfr\.gov/current/title-29/section-((\d+)\.\d+)", url)
    if not match:
        return url
    titles = httpx.get("https://www.ecfr.gov/api/versioner/v1/titles.json", timeout=40).json()
    day = next(t["up_to_date_as_of"] for t in titles["titles"] if t["number"] == 29)
    section, part = match.groups()
    return (
        f"https://www.ecfr.gov/api/versioner/v1/full/{day}/title-29.xml"
        f"?part={part}&section={section}"
    )


def fetch(url: str) -> str:
    headers = {"User-Agent": "Mozilla/5.0 (WageCheck source check)", "Accept": "*/*"}
    response = httpx.get(fetch_url(url), headers=headers, follow_redirects=True, timeout=60)
    response.raise_for_status()
    return document_text(response.content, response.headers.get("content-type", ""))


def check_sources(
    sources: Iterable[Source], fetcher: Callable[[str], str] = fetch
) -> list[tuple[Source, CheckResult]]:
    """Fetch each page once and look for every quote we take from it."""
    pages: dict[str, str | None] = {}
    results = []
    for source in sources:
        if source.url not in pages:
            try:
                pages[source.url] = normalise(fetcher(source.url))
            except (httpx.HTTPError, ValueError, OSError):
                pages[source.url] = None
        page = pages[source.url]
        if page is None:
            result = CheckResult.UNREACHABLE
        else:
            found = normalise(source.quote) in page
            result = CheckResult.FOUND if found else CheckResult.CHANGED
        results.append((source, result))
    return results
