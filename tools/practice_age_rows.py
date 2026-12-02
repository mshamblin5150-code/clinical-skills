"""Locate explicit recommendation groups by age in completed years."""

from dataclasses import dataclass
import re

from practice_numbers import PARTIAL_ELAPSED, SPELLED_CARDINAL, number_value


AGE = r"(?<![\d.])\d{1,3}(?![\d.])"
QUESTION_AGE = re.compile(rf"\b({AGE})(?:[- ]year[- ]old| years old)\b|\b(?:aged|age(?: is| was)?) ({AGE})(?: years?)?\b", re.I)
ADDITIONAL_POINT = re.compile(
    rf"(?P<old>{SPELLED_CARDINAL})(?:[-\s\u2010\u2011]year[-\s\u2010\u2011]old| years old)\b|"
    rf"(?P<visit>\b{AGE}\b|{SPELLED_CARDINAL})[-\u2010\u2011]year\s+(?:well[- ]child\s+)?visit\b"
    r"(?!\s+(?:cycle|interval|schedule|series)\b)", re.I,
)
PEDIATRIC = re.compile(r"\b(?:child|children|adolescent|pa?ediatric|infant|toddler|youth)\b", re.I)
UNSTATED_POINT = re.compile(
    rf"\b(?:about|around|roughly|nearly|approximately|not|rather than)(?:\s+(?:a|an))?\s*$|"
    r"\b(?:hundred|thousand|million)(?:\s+and)?\s*$|"
    rf"(?:{AGE}|{SPELLED_CARDINAL})\s*[-\u2010\u2011]?\s+(?:and|or|to|through)\s*$", re.I,
)
POPULATION_LABEL = re.compile(
    r"^\s*(?:infants?|children|adolescents?|youth|adults?|patients?|people|persons?|participants?|applicants?|"
    r"residents?|individuals?|(?:pregnant\s+)?women|men)\b", re.I,
)
AGE_CUE = r"(?:age|aged|ages)\b(?:\s+(?:is|was|estimated|recorded|reported|somewhere|as)){0,5}\s+"
RANGE = rf"(?P<lower>{AGE})\s*(?:[-–—]|\bto\b|\bthrough\b|\band\b)\s*(?P<upper>{AGE})"
QUESTION_RANGE = re.compile(rf"(?:\b{AGE_CUE}(?:from\s+|between\s+)?)?{RANGE}\s*(?:-year-old|years? old)\b", re.I)
PREFIX_RANGE = re.compile(rf"\b{AGE_CUE}(?:from\s+|between\s+)?{RANGE}", re.I)
ONE_SIDED = re.compile(
    rf"\b(?P<operator>at least|no less than|over|older than|greater than|at most|no more than|no older than|under|younger than|below|less than)\s+"
    rf"(?P<inline_age>age\s+)?(?P<age>{AGE})(?P<unit>\s+years?(?:\s+old|\s+of age)?)?\b", re.I,
)
OPEN_BAND = re.compile(rf"\b(?P<age>{AGE})(?P<unit>\s+years?)?\s*(?:(?:or|and)\s+(?P<direction>older|younger)|(?P<plus>\+))", re.I)
AGE_UNKNOWN = re.compile(
    r"\b(?:age|birth date|date of birth)\b(?:\s+(?:is|was|remains|currently|still|has been|has not been|could not be)){0,3}\s+"
    r"(?:unknown|uncertain|unconfirmed|unavailable|unstated|not\s+(?:known|confirmed|documented|recorded))\b"
    r"|\b(?:unknown|uncertain|unconfirmed|unavailable|unrecorded|not\s+(?:known|confirmed|documented|recorded)|no\s+(?:exact|confirmed|recorded))[^.!?\n]{0,32}\b(?:age|birth date|date of birth)\b"
    rf"|\b(?:around|about|approximately|roughly|nearly)\s+(?:age\s+)?{AGE}\s+years?\s+old\b"
    rf"|\b{AGE_CUE}(?:around|about|approximately|roughly|nearly)\s+{AGE}\b", re.I,
)
GRADE_HEADER = "Population | Recommendation | Grade"
MAX_AGE = 999
AFTER_AGE_CUE = re.compile(rf"\b{AGE_CUE}$", re.I)
OTHER_PERSON = r"(?:mother|father|parent|sister|brother|sibling|daughter|son|grandmother|grandfather|grandparent|spouse|partner|relative)"
FAMILY_AGE = re.compile(rf"\b(?:family history|{OTHER_PERSON}(?:'s)?)\b", re.I)
AGE_SUBJECT = re.compile(r"\b(?:adults?|people|patients?|persons?|participants?|applicants?|residents?|individuals?)\s+$", re.I)


@dataclass(frozen=True)
class AgeInterval:
    lower: int
    upper: int

    def overlaps(self, other: "AgeInterval") -> bool:
        return self.lower <= other.upper and other.lower <= self.upper


def _bounds(text: str) -> AgeInterval | None:
    span = PREFIX_RANGE.search(text) or QUESTION_RANGE.search(text)
    if span:
        lower, upper = int(span["lower"]), int(span["upper"])
        return AgeInterval(lower, upper) if lower <= upper else None
    for threshold in ONE_SIDED.finditer(text):
        age, operator = int(threshold["age"]), threshold["operator"].casefold()
        prefix = text[:threshold.start()]
        if not (threshold["inline_age"] or AFTER_AGE_CUE.search(prefix)
                or re.search(r"\b(?:old|of age)\b", threshold["unit"] or "", re.I)
                or (re.search(r"\byears?\b", threshold["unit"] or "", re.I) and AGE_SUBJECT.search(prefix))
                or "older than" in operator or operator == "younger than"):
            continue
        if operator in {"at least", "no less than"}:
            return AgeInterval(age, MAX_AGE)
        if operator in {"over", "older than", "greater than"}:
            return AgeInterval(age + 1, MAX_AGE)
        return AgeInterval(0, age if operator in {"at most", "no more than", "no older than"} else age - 1)
    open_band = OPEN_BAND.search(text)
    if open_band and (open_band["direction"] or open_band["unit"] or AFTER_AGE_CUE.search(text[:open_band.start()])):
        age = int(open_band["age"])
        return AgeInterval(0, age) if open_band["direction"] == "younger" else AgeInterval(age, MAX_AGE)
    return None


def question_age(question: str) -> AgeInterval | None:
    clauses = re.split(rf"(?<!\d)\.|\.(?!\d)|[!?;,\n]|\bwhose\s+(?={OTHER_PERSON}\b)", question, flags=re.I)
    scenario = [clause for clause in clauses if not FAMILY_AGE.search(clause)]
    for clause in scenario:
        if re.search(r"\b(?:age|aged|ages|years? old|years? of age|years? or older|years? and older|older than|younger than)\b",
                     clause, re.I) and (bounds := _bounds(clause)):
            return bounds
    if any(AGE_UNKNOWN.search(clause) for clause in scenario):
        return AgeInterval(0, MAX_AGE)
    ages = {int(first or second) for clause in scenario for first, second in QUESTION_AGE.findall(clause)}
    for clause in scenario:
        for match in ADDITIONAL_POINT.finditer(clause):
            if match["visit"] and not PEDIATRIC.search(clause):
                continue
            prefix = clause[:match.start()]
            if PARTIAL_ELAPSED.search(prefix) or UNSTATED_POINT.search(prefix):
                continue
            ages.add(int(number_value(match["old"] or match["visit"])))
    return AgeInterval(min(ages), max(ages)) if len(ages) == 1 else None


def age_rule(witness: str) -> tuple[AgeInterval, str] | None:
    """Read a table population cell or a prose rule's explicit opening population clause."""
    cells = witness.split("|")
    if len(cells) == 3 and cells[-1].strip() in {"A", "B", "C", "D", "I"}:
        population, policy = cells[0], " | ".join(cells[1:])
    elif (label := cells[-1].partition(":"))[1] and POPULATION_LABEL.match(label[0]):
        population, _, policy = label
    else:
        population, separator, policy = witness.partition(",")
        if not separator or not re.match(r"^\s*(?:for|among|in)\b", population, re.I):
            return None
    if not re.search(r"\b(?:age|aged|ages|years old|years of age|years (?:or|and) (?:older|younger)|older than|younger than)\b"
                     r"|\b(?:adults?|people|patients?|participants?|applicants?)\s+(?:under|over|at least|at most)\s+\d+\s+years?\b",
                     population, re.I):
        return None
    bounds = _bounds(population)
    return (bounds, " ".join(policy.casefold().split())) if bounds and policy.strip() else None


def without_age_estimate(question: str) -> str:
    for pattern in (PREFIX_RANGE, QUESTION_RANGE, AGE_UNKNOWN):
        question = pattern.sub("[age considered separately]", question)
    return question


def non_age_population(witness: str) -> str:
    population = re.split(r"[,|]", witness, maxsplit=1)[0]
    age = PREFIX_RANGE.search(population) or QUESTION_RANGE.search(population) or ONE_SIDED.search(population) or OPEN_BAND.search(population)
    if age is None:
        return population
    before = re.sub(r"\b(?:(?:from|at)\s+)?(?:age|ages|aged)\s*$", "", population[:age.start()], flags=re.I)
    return (before + population[age.end():]).strip()


def wholly_covered(age: AgeInterval, bands: list[AgeInterval]) -> bool:
    next_age = age.lower
    for band in sorted(bands, key=lambda item: item.lower):
        if band.lower > next_age:
            break
        next_age = max(next_age, band.upper + 1)
        if next_age > age.upper:
            return True
    return False


def select_age_row(question: str, table: str, *, header: str | None = None) -> str | None:
    """Prefer an intact row; all other population qualifiers still require review."""
    age = question_age(question)
    if age is None or not (header == GRADE_HEADER or GRADE_HEADER in table.splitlines()):
        return None
    matches = [(line, rule[0]) for line in table.splitlines() if (rule := age_rule(line)) and age.overlaps(rule[0])]
    return matches[0][0] if len(matches) == 1 and wholly_covered(age, [matches[0][1]]) else None
