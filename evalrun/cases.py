"""Parse eval case files into typed records."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

REQUIRED_FIELDS = ("prompt", "response", "expected")


class CaseError(ValueError):
    """Raised when a case file cannot be parsed."""


@dataclass(frozen=True)
class Case:
    name: str
    prompt: str
    response: str
    expected: str


def _build(section):
    name = section["name"]
    if not name:
        raise CaseError("case section needs a name")
    missing = [key for key in REQUIRED_FIELDS if not section.get(key)]
    if missing:
        raise CaseError(f"case {name}: missing {', '.join(missing)}")
    return Case(
        name=name,
        prompt=section["prompt"],
        response=section["response"],
        expected=section["expected"],
    )


def parse_cases(text):
    cases = []
    current = None
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line[0] in "#;":
            continue
        if line.startswith("[") and line.endswith("]"):
            if current is not None:
                cases.append(_build(current))
            current = {"name": line[1:-1].strip()}
            continue
        if current is None:
            raise CaseError(f"line {lineno}: key outside a case section")
        if "=" not in line:
            raise CaseError(f"line {lineno}: expected key = value")
        key, value = line.split("=", 1)
        current[key.strip()] = value.strip()
    if current is not None:
        cases.append(_build(current))
    if not cases:
        raise CaseError("no cases found")
    return cases


def load_cases(path):
    return parse_cases(Path(path).read_text(encoding="utf-8"))
