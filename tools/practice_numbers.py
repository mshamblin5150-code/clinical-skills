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


def _label(context: str) -> set[str]:
    tail = re.split(r"[.,;:!?\n]|\band\b|\bbut\b", context.casefold())[-1]
    return set(re.findall(r"[a-z][a-z0-9]*", tail)[-8:]) - FILLER


def _unit(text: str) -> str:
    unit = re.sub(r"\s+", "", text.casefold().replace("percent", "%").replace("-", ""))
    return unit.removesuffix("s")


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
