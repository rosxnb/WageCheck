"""Command line entry point: `uv run wagecheck --help`."""

import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from wagecheck.audit import AuditError, audit_csv, audit_to_csv
from wagecheck.rates import load_rates
from wagecheck.reference import build_reference
from wagecheck.sources import CheckResult, check_sources, load_rules
from wagecheck.store import DecisionStore, replay


def write_reference(args: argparse.Namespace) -> int:
    path: Path = args.output
    text = build_reference()
    if args.check:
        if path.read_text(encoding="utf-8") == text:
            return 0
        print(f"{path} is out of date. Run: uv run wagecheck reference", file=sys.stderr)
        return 1
    path.write_text(text, encoding="utf-8")
    print(f"Wrote {path}")
    return 0


def check_all_sources(args: argparse.Namespace) -> int:
    """Fails only when a page opened and the quote was gone. Blocked sites are reported."""
    results = check_sources([*load_rates(), *load_rules()])
    for source, result in results:
        if result is not CheckResult.FOUND:
            print(f"{result:<12} {source.id} (read via {source.read_via})\n{'':13}{source.url}")
    counts = {r: sum(1 for _, result in results if result is r) for r in CheckResult}
    print(", ".join(f"{count} {result}" for result, count in counts.items()))
    changed = [s for s, r in results if r is CheckResult.CHANGED and s.read_via == "direct"]
    return 1 if changed else 0


def replay_decision(args: argparse.Namespace) -> int:
    record = DecisionStore(args.db).get(args.id)
    if record is None:
        print("There is no decision with that ID.", file=sys.stderr)
        return 2
    result = replay(record)
    print(f"Recorded {record.created_at:%Y-%m-%d}: {record.decision.verdict}")
    print(f"Now: {result.now.verdict}. {result.now.reason}")
    if result.same:
        print("Same decision.")
        return 0
    changed = [n for n in ("engine", "rules") if getattr(result, f"{n}_changed")]
    print(f"The decision differs. Changed since: {' and '.join(changed) or 'nothing recorded'}.")
    return 1


def audit_file(args: argparse.Namespace) -> int:
    try:
        audit = audit_csv(args.file.read_text(encoding="utf-8-sig"))
    except (AuditError, UnicodeDecodeError, OSError) as error:
        print(error, file=sys.stderr)
        return 2
    sys.stdout.write(audit_to_csv(audit))
    counts = ", ".join(f"{count} {verdict}" for verdict, count in audit.counts.items())
    print(f"{len(audit.rows)} rows: {counts}, {audit.errors} unreadable", file=sys.stderr)
    return 0


def serve(args: argparse.Namespace) -> int:
    import uvicorn

    uvicorn.run("wagecheck.api:app", host=args.host, port=args.port)
    return 0


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    parser = argparse.ArgumentParser(prog="wagecheck", description=__doc__)
    commands = parser.add_subparsers(required=True)

    reference = commands.add_parser("reference", help="write docs/LEGAL_REFERENCE.md")
    reference.add_argument("--output", type=Path, default=Path("docs/LEGAL_REFERENCE.md"))
    reference.add_argument("--check", action="store_true", help="only check it is up to date")
    reference.set_defaults(run=write_reference)

    sources = commands.add_parser("sources", help="check every quote is still at its source")
    sources.set_defaults(run=check_all_sources)

    db = Path(os.environ.get("WAGECHECK_DB", "data/decisions.db"))
    replaying = commands.add_parser("replay", help="run a recorded decision again")
    replaying.add_argument("id")
    replaying.add_argument("--db", type=Path, default=db)
    replaying.set_defaults(run=replay_decision)

    auditing = commands.add_parser("audit", help="check a payroll CSV and print the results")
    auditing.add_argument("file", type=Path)
    auditing.set_defaults(run=audit_file)

    serving = commands.add_parser("serve", help="run the API and web app")
    serving.add_argument("--host", default="127.0.0.1")
    # Hosts such as Render choose the port and pass it in PORT.
    serving.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")))
    serving.set_defaults(run=serve)

    args = parser.parse_args(argv)
    return args.run(args)


if __name__ == "__main__":
    sys.exit(main())
