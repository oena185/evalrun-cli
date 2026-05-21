"""Command line entry point for the prompt eval runner."""
import argparse
import json
import sys
from datetime import datetime, timezone

from . import cases as case_mod
from . import store

SCORERS = {
    "exact": lambda case: case.response == case.expected,
}


def build_parser():
    parser = argparse.ArgumentParser(
        prog="evalrun",
        description="Score prompt cases against a local stub.",
    )
    parser.add_argument("cases", help="path to cases.ini")
    parser.add_argument("--scorer", choices=sorted(SCORERS), default="exact")
    parser.add_argument("--db", default="evalrun.sqlite3", help="sqlite file for run history")
    parser.add_argument("--json", action="store_true", help="print the report as json")
    return parser


def evaluate(cases, scorer_name):
    scorer = SCORERS[scorer_name]
    return [(case.name, case.prompt, bool(scorer(case))) for case in cases]


def format_report(rows, summary):
    lines = [f"run {summary['run_id']}: {summary['passed']}/{summary['total']} passed"]
    for name, _prompt, passed in rows:
        lines.append(f"  {'pass' if passed else 'fail'}  {name}")
    return "\n".join(lines)


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        loaded = case_mod.load_cases(args.cases)
    except (OSError, case_mod.CaseError) as exc:
        print(f"evalrun: {exc}", file=sys.stderr)
        return 2
    rows = evaluate(loaded, args.scorer)
    created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    conn = store.connect(args.db)
    try:
        run_id = store.record_run(conn, args.cases, args.scorer, rows, created_at)
        summary = store.summarize(conn, run_id)
    finally:
        conn.close()
    if args.json:
        payload = {
            "summary": summary,
            "cases": [{"name": name, "passed": passed} for name, _prompt, passed in rows],
        }
        print(json.dumps(payload, indent=2))
    else:
        print(format_report(rows, summary))
    return 0 if summary["failed"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
