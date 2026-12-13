"""Checks that a quote is really in the document and really supports the value taken from it."""

import re
import unicodedata
from datetime import date
from decimal import Decimal

from wagecheck.models import PayUnit

_PUNCTUATION = {
    0x2018: "'", 0x2019: "'", 0x201C: '"', 0x201D: '"',
    0x2010: "-", 0x2011: "-", 0x2012: "-", 0x2013: "-", 0x2014: "-", 0x2212: "-",
}  # fmt: skip

STATE_NAMES = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California",
    "CO": "Colorado", "CT": "Connecticut", "DE": "Delaware", "DC": "District of Columbia",
    "FL": "Florida", "GA": "Georgia", "HI": "Hawaii", "ID": "Idaho", "IL": "Illinois",
    "IN": "Indiana", "IA": "Iowa", "KS": "Kansas", "KY": "Kentucky", "LA": "Louisiana",
    "ME": "Maine", "MD": "Maryland", "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota",
    "MS": "Mississippi", "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada",
    "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York",
    "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma", "OR": "Oregon",
    "PA": "Pennsylvania", "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota",
    "TN": "Tennessee", "TX": "Texas", "UT": "Utah", "VT": "Vermont", "VA": "Virginia",
    "WA": "Washington", "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming",
}  # fmt: skip

_NUMBER = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?(?:\s?k\b)?", re.IGNORECASE)
_FOREIGN_MONEY = re.compile(
    r"[€£¥₹₩₱]|\b(?:CAD|AUD|NZD|HKD|SGD|MXN|EUR|GBP|INR|JPY|CNY|NPR|pesos?|euros?|rupees?)\b"
    r"|\b(?:canadian|australian|hong kong|singapore|new zealand) dollars?\b"
    r"|\b(?:C|CA|A|AU|NZ|HK|S|MX)\$",
    re.IGNORECASE,
)
_MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()  # noqa: SIM905


def locate(quote: str, document: str) -> tuple[int, int] | None:
    """Where the quote sits in the document, ignoring case, spacing and punctuation style."""
    wanted = "".join(character for character, _ in _letters(quote))
    if not wanted:
        return None
    letters = _letters(document)
    start = "".join(character for character, _ in letters).find(wanted)
    if start < 0:
        return None
    return letters[start][1], letters[start + len(wanted) - 1][1] + 1


def _letters(text: str) -> list[tuple[str, int]]:
    """Every visible character in a comparable form, with its position in the original."""
    found = []
    for position, original in enumerate(text):
        plain = unicodedata.normalize("NFKC", original).translate(_PUNCTUATION).casefold()
        found += [(c, position) for c in plain if not c.isspace()]
    return found


def numbers_in(quote: str) -> set[Decimal]:
    found = set()
    for match in _NUMBER.finditer(quote):
        text = match.group().replace(",", "").lower()
        thousand = text.endswith("k")
        value = Decimal(text.removesuffix("k").strip())
        found.add(value * 1000 if thousand else value)
    return found


_AMOUNT = r"(\$\s?\d[\d,]*(?:\.\d+)?|\d[\d,]*\.\d\d)"
_EACH = r"\s?(?:/|per|an?|each|every)\s?"
_AFTER_AMOUNT = {
    PayUnit.HOUR: rf"(?:{_EACH}(?:hour|hr|h)\b|\s?hourly)",
    PayUnit.WEEK: rf"(?:{_EACH}(?:week|wk)\b|\s?weekly)",
    PayUnit.BIWEEK: r"\s?(?:every (?:two|2|other) weeks?|bi-?weekly)",
    PayUnit.SEMIMONTH: r"\s?(?:twice (?:a|per) month|semi-?monthly)",
    PayUnit.MONTH: rf"(?:{_EACH}(?:month|mo)\b|\s?monthly)",
    PayUnit.YEAR: rf"(?:{_EACH}(?:year|yr|annum)\b|\s?(?:annually|yearly))",
}


def rates_in(document: str, unit: PayUnit) -> set[Decimal]:
    """Every amount the document gives for that period, including both ends of a range."""
    plain = unicodedata.normalize("NFKC", document).translate(_PUNCTUATION)
    pattern = rf"(?:{_AMOUNT}\s?(?:-|to|and)\s?)?{_AMOUNT}{_AFTER_AMOUNT[unit]}"
    amounts = [a for pair in re.findall(pattern, plain, re.IGNORECASE) for a in pair if a]
    return {Decimal(re.sub(r"[$,\s]", "", a)) for a in amounts}


def is_foreign_money(quote: str) -> bool:
    return bool(_FOREIGN_MONEY.search(quote))


def is_foreign_in(document: str, amount: Decimal) -> bool:
    """Looks beside the amount wherever it appears, because a quote can leave the currency out."""
    for line in document.splitlines():
        for match in _NUMBER.finditer(line):
            beside = line[max(0, match.start() - 8) : match.end() + 20]
            if amount in numbers_in(match.group()) and is_foreign_money(beside):
                return True
    return False


def names_state(quote: str, code: str) -> bool:
    name = STATE_NAMES.get(code)
    if name is None:
        return False
    # Codes must be capitals, or "in", "or" and "me" would count as states.
    return bool(re.search(rf"\b{code}\b", quote) or re.search(rf"\b{name}\b", quote, re.IGNORECASE))


def names_date(quote: str, day: date) -> bool:
    """The full date must be written. A year filled in by the model does not count."""
    numbers = {int(n) for n in re.findall(r"\d+", quote)}
    year = day.year in numbers or re.search(rf"[/.-]{day.year % 100:02d}\b", quote)
    month = day.month in numbers or re.search(
        rf"\b{_MONTHS[day.month - 1]}[a-z]*\b", quote, re.IGNORECASE
    )
    return bool(year and month and day.day in numbers)
