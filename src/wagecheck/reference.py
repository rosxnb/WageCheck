"""Builds docs/LEGAL_REFERENCE.md from the rule data, so the document cannot drift from the code."""

from itertools import groupby

from wagecheck.places import CITIES
from wagecheck.rates import load_rates
from wagecheck.sources import ReadVia, Source, load_rules

JURISDICTIONS = {
    "US": "Federal",
    "US-CA": "California",
    "US-CA/fast-food": "California fast food",
    "US-CA/health-large-system": "California health care: 10,000 or more employees",
    "US-CA/health-dialysis": "California health care: dialysis clinics",
    "US-CA/health-safety-net": "California health care: safety net hospitals",
    "US-CA/health-community-clinic": "California health care: community and rural clinics",
    "US-CA/health-other-covered": "California health care: other covered facilities",
    "US-CA/agriculture": "California farm work under an approved job order",
    **{code: name for code, (name, _, _) in CITIES.items()},
}

HEADER = """\
# Legal reference

Every rate and legal rule WageCheck relies on, with the exact words of the source.

This file is generated from `src/wagecheck/rules/`. Change the data there, then run
`uv run wagecheck reference`. To check that every quote is still at its source, run
`uv run wagecheck sources`.

- **Read** says how the source was opened. *Direct* means a script can fetch it. *Browser* means
  the site refuses scripts, so it was read in a browser. *Search excerpt* means only an excerpt
  was seen and the page itself was not opened.
- **Reviewed** stays "not yet" until a person has read the source and agrees.

This is an engineering project, not legal advice.
"""


def _provenance(source: Source) -> str:
    via = {
        ReadVia.DIRECT: "direct",
        ReadVia.BROWSER: "browser",
        ReadVia.SEARCH_EXCERPT: "search excerpt only",
    }[source.read_via]
    return f"Read: {via}, {source.checked}. Reviewed: {source.reviewed_by or 'not yet'}."


def build_reference() -> str:
    parts = [HEADER, "## Rates\n"]
    for jurisdiction, title in JURISDICTIONS.items():
        rows = sorted(
            (r for r in load_rates() if r.jurisdiction == jurisdiction), key=lambda r: r.effective
        )
        parts.append(f"### {title}\n")
        parts.append("| Rate | From | Verified through | Rule ID |\n|---|---|---|---|")
        for row in rows:
            end = row.known_through or "next row"
            parts.append(f"| ${row.rate} | {row.effective} | {end} | `{row.id}` |")
        parts.append("")
        for (source, url), group in groupby(rows, key=lambda r: (r.source, r.url)):
            cited = list(group)
            parts.append(f"[{source}]({url}). {_provenance(cited[0])}\n")
            parts += [f"> {quote}\n" for quote in dict.fromkeys(r.quote for r in cited)]

    parts.append("## Rules\n")
    for topic, group in groupby(load_rules(), key=lambda r: r.topic):
        parts.append(f"### {topic}\n")
        for rule in group:
            parts.append(f"**{rule.conclusion}**\n")
            parts.append(f"> {rule.quote}\n")
            parts.append(
                f"[{rule.source}]({rule.url}) ({rule.strength}). {_provenance(rule)}  \n"
                f"Used for: {rule.used_by}. ID: `{rule.id}`\n"
            )
    return "\n".join(parts).rstrip() + "\n"
