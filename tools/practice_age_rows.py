"""Locate the published grade-table row matching a single stated age in years."""

import re


QUESTION_AGE = re.compile(r"\b(\d{1,3})(?:[- ]year[- ]old| years old)\b|\baged (\d{1,3}) years?\b", re.I)
CLOSED_BAND = re.compile(r"\baged? (\d{1,3}) (?:to|through) (\d{1,3}) years\b", re.I)
OPEN_BAND = re.compile(r"\b(\d{1,3}) years (?:or|and) older\b", re.I)
GRADE_HEADER = "Population | Recommendation | Grade"


def select_age_row(question: str, table: str, *, header: str | None = None) -> str | None:
    """Prefer an intact row; all other population qualifiers still require review."""
    ages = {int(first or second) for first, second in QUESTION_AGE.findall(question)}
    if len(ages) != 1 or not (header == GRADE_HEADER or GRADE_HEADER in table.splitlines()):
        return None
    age = ages.pop()
    matches = []
    for line in table.splitlines():
        cells = line.split("|")
        if len(cells) != 3 or cells[2].strip() not in {"A", "B", "C", "D", "I"}:
            continue
        if band := CLOSED_BAND.search(cells[0]):
            if int(band[1]) <= age <= int(band[2]):
                matches.append(line)
        elif band := OPEN_BAND.search(cells[0]):
            if age >= int(band[1]):
                matches.append(line)
    return matches[0] if len(matches) == 1 else None
