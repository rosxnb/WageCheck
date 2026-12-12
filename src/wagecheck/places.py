"""California cities whose rate we hold, and the names people write for them."""

import re
import unicodedata

CITIES = {
    "US-CA-SF": ("San Francisco", "sf-two-hours", {"sf", "san fran"}),
    "US-CA-LA": ("Los Angeles", "la-two-hours", {"la"}),
    "US-CA-SD": ("San Diego", "sd-two-hours", set()),
    "US-CA-SJ": ("San José", "san-jose-two-hours", set()),
    "US-CA-OAK": ("Oakland", "oakland-two-hours", set()),
    "US-CA-BER": ("Berkeley", "berkeley-two-hours", set()),
    "US-CA-EMV": ("Emeryville", "emeryville-two-hours", set()),
}


def _key(name: str) -> str:
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    words = re.sub(r"[^a-z ]", "", plain.casefold()).split()
    return " ".join(words).removeprefix("city of ").removesuffix(" california").removesuffix(" ca")


_BY_NAME = {
    _key(alias): jurisdiction
    for jurisdiction, (name, _, aliases) in CITIES.items()
    for alias in {name, *aliases}
}


def city_jurisdiction(city: str) -> str | None:
    """Exact names only. "South San Francisco" is a different city, so no partial matching."""
    return _BY_NAME.get(_key(city))
