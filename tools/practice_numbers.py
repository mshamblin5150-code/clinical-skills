"""Compare explicit point measurements to named cutoffs in the same units."""

from __future__ import annotations

from collections import defaultdict
from decimal import Decimal
import operator
import re


NUMBER = r"(?<![\w.\-])\d+(?:\.\d+)?"
UNIT = r"(?:percent\b|%|mg\s*/\s*d[lL]\b|mmol\s*/\s*[lL]\b|mm\s*Hg\b|pack[- ]years?\b|days?\b|weeks?\b|months?\b|hours?\b)"
MEASUREMENT = re.compile(rf"(?P<value>{NUMBER})\s*(?P<unit>{UNIT})", re.I)
RELATIONS = {
    "at least": (">=", operator.ge), "greater than or equal to": (">=", operator.ge),
    "no less than": (">=", operator.ge), ">=": (">=", operator.ge), "≥": (">=", operator.ge),
    "more than": (">", operator.gt), "greater than": (">", operator.gt), ">": (">", operator.gt),
    "at most": ("<=", operator.le), "no more than": ("<=", operator.le), "<=": ("<=", operator.le),
    "less than or equal to": ("<=", operator.le), "≤": ("<=", operator.le),
    "under": ("<", operator.lt), "less than": ("<", operator.lt), "<": ("<", operator.lt),
}
BOUND = re.compile("(" + "|".join(re.escape(k) for k in sorted(RELATIONS, key=len, reverse=True)) + r")\s*$", re.I)
VAGUE = re.compile(r"\b(?:about|around|approximately|below|above|under|over|nearly|between|to)\b|[<>≤≥±~–—]", re.I)
FILLER = frozenset("a an the or of and for on in at is are was were has have if must be value result level measured measurement threshold cutoff criteria equals with recorded before after than minimum maximum".split())
SMALL_CARDINALS = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
                   "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen")
TENS = ("twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety")
SPELLED_CARDINAL = rf"\b(?:(?:{'|'.join(TENS)})(?:[ \-\u2010\u2011](?:{'|'.join(SMALL_CARDINALS[1:10])}))?|{'|'.join(SMALL_CARDINALS)})\b"
DURATION_NUMBER = rf"{NUMBER}|{SPELLED_CARDINAL}"
ELAPSED = re.compile(rf"(?P<value>{DURATION_NUMBER})\s+(?P<unit>days?|weeks?|months?|years?)\s+ago\b", re.I)
ELAPSED_MINIMUM = re.compile(
    rf"\b(?:at least|no less than)\s+(?P<value>{DURATION_NUMBER})\s+(?P<unit>days?|weeks?|months?|years?)\s+(?:ago|old)\b", re.I,
)
ELAPSED_GATE = re.compile(r"\b(?:once|only when|only if|only after)\b", re.I)
UNCERTAIN_ELAPSED = re.compile(
    r"\b(?:no|not|never|may|might|maybe|near|perhaps|possibly|uncertain|unknown|roughly|estimated|either|or|through)\b"
    r"|\b\w+n['’]t\b", re.I,
)
PARTIAL_ELAPSED = re.compile(rf"(?:{DURATION_NUMBER}|\b(?:hundred|thousand|million)\b)\s*[-/–—]?\s*$", re.I)


def _label(context: str) -> set[str]:
    tail = re.split(r"[.,;:!?\n]|\band\b|\bbut\b", context.casefold())[-1]
    return set(re.findall(r"[a-z][a-z0-9]*", tail)[-8:]) - FILLER


def _unit(text: str) -> str:
    unit = re.sub(r"\s+", "", text.casefold().replace("percent", "%").replace("-", ""))
    return unit.removesuffix("s")


def number_value(value: str) -> Decimal:
    if value[0].isdigit():
        return Decimal(value)
    first, *rest = re.split(r"[ \-\u2010\u2011]", value.casefold())
    if first in SMALL_CARDINALS:
        return Decimal(SMALL_CARDINALS.index(first))
    tail = SMALL_CARDINALS.index(rest[0]) if rest else 0
    return Decimal((TENS.index(first) + 2) * 10 + tail)


def elapsed_below_minimum(question: str, witness: str) -> str | None:
    """Attest an elapsed interval below an explicit action trigger for the same event."""
    bounds = list(ELAPSED_MINIMUM.finditer(witness))
    if len(bounds) != 1:
        return None
    bound = bounds[0]
    boundary = list(ELAPSED_GATE.finditer(witness[:bound.start()]))
    if not boundary:
        return None
    unit = _unit(bound["unit"])
    common = {"last", "latest", "recent", "most", "prior", "previous", "ago", "old", "had", "got"}
    event = _label(witness[boundary[-1].end():bound.start()]) - common
    if not event:
        return None
    points = [match for match in ELAPSED.finditer(question) if _unit(match["unit"]) == unit and event <= (
        _label(question[max(0, match.start()-100):match.start()]) - common)]
    if len(points) != 1:
        return None
    before_point = question[max(0, points[0].start()-100):points[0].start()]
    clause = re.split(r"[.;:!?\n]", before_point)[-1]
    trailing = re.split(r"[.;:!?\n]", question[points[0].end():points[0].end()+70])[0]
    if (VAGUE.search(clause + trailing) or UNCERTAIN_ELAPSED.search(clause + trailing)
            or BOUND.search(clause) or PARTIAL_ELAPSED.search(clause)):
        return None
    elapsed, minimum = number_value(points[0]["value"]), number_value(bound["value"])
    if elapsed >= minimum:
        return None
    return f"{elapsed} {unit}s is less than {minimum} {unit}s. The source's stated minimum elapsed interval has not been reached."


def elapsed_rule_scope(witness: str) -> str | None:
    """Isolate a separately stated scope when the remaining rule has a single elapsed condition."""
    scope, comma, action = witness.partition(",")
    gate = ELAPSED_GATE.search(action)
    if not comma or gate is None or not re.match(r"^(?:for|among|in|with)\b", scope, re.I):
        return None
    verb = action[:gate.start()]
    condition = action[gate.end():]
    if re.search(r"[,;]|\b(?:if|when|unless|except|provided|subject to)\b", verb, re.I):
        return None
    bound = ELAPSED_MINIMUM.search(condition)
    if bound is None or condition[bound.end():].strip() not in {"", "."}:
        return None
    if re.search(r"[,;]|\b(?:and|or|unless|except|provided|subject to)\b", condition[:bound.start()], re.I):
        return None
    return scope


def comparisons(question: str, source_text: str) -> list[str]:
    """Report arithmetic, without deciding clinical applicability or converting units."""
    points: dict[str, list[tuple[str, set[str]]]] = defaultdict(list)
    for match in MEASUREMENT.finditer(question):
        context = question[max(0, match.start()-100):match.start()]
        clause = re.split(r"[.;:!?\n]", context)[-1]
        if BOUND.search(clause) or VAGUE.search(clause) or re.search(r"\d\s*[-/]\s*$", clause):
            continue
        points[_unit(match["unit"])].append((match["value"], _label(context)))
    facts = []
    for cut in MEASUREMENT.finditer(source_text):
        prefix = source_text[max(0, cut.start()-120):cut.start()]
        bound = BOUND.search(prefix)
        candidates = points.get(_unit(cut["unit"]), [])
        if not bound or len(candidates) != 1:
            continue
        value, labels = candidates[0]
        shared = labels & _label(prefix[:bound.start()])
        if not shared:
            continue
        symbol, compare = RELATIONS[bound[1].casefold()]
        result = compare(Decimal(value), Decimal(cut["value"]))
        facts.append(f"{' '.join(sorted(shared))} ({cut['unit']}): "
                     f"{value} {symbol} {cut['value']} is {str(result).lower()}.")
    return facts
