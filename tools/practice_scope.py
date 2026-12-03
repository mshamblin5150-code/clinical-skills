"""Keep recommendation conditions distinct from the scenario's stated facts."""

import re


ABSENT_CONTEXT = re.compile(
    r"\b(?:no|without|denies|does not have)\s+(?:(?:a|an|any|the|current|active|recent|known)\s+)*"
    r"(?P<context>[a-z]{4,})\b(?!\s+(?:that|which|requiring|meeting|except|other than)\b)", re.IGNORECASE,
)
TARGET_OPERATION = re.compile(
    r"\b(?:screen(?:s|ed|ing)?|test(?:s|ed|ing)?|detect(?:s|ed|ing|ion)?)\b[^.!?;:\n|]{0,140}$",
    re.IGNORECASE,
)
ESTABLISHED_RESULT = re.compile(r"\b(?:positive|confirmed)\s*$", re.IGNORECASE)
ASSERTED_CERTAINTY = re.compile(
    r"\b(?:(?:is|are|was|were)\s+(?:already\s+)?(?:verified|confirmed)|"
    r"(?:definitely|conclusively)\s+(?:applies|apply|holds|hold))\b", re.IGNORECASE,
)
EQUIVALENT_BRANCHES = re.compile(
    r"\bno\s+(?:distinction|difference)\s+between\s+(.+?)\s+(?:and|or|versus)\s+(.+)", re.IGNORECASE,
)
QUALIFIED_CLAIM = re.compile(r"\b(?:if|when|unless|until|before|after|once|provided|not|never|cannot|can['’]t)\b", re.I)
CLEARANCE_CHECK = re.compile(
    r"\btest[- ]of[- ]cure\b|\b(?:confirm|document|verify)\s+"
    r"(?:(?:the|successful|microbiologi(?:c|cal))\s+){0,2}(?:cure|eradication|clearance)\b", re.I,
)


def unsupported_disputed_claim(answer: str, witness: str) -> bool:
    """Check claims that verify a disputed record or explicitly equate two branches."""
    for clause in re.split(r"[.!?;]|\s+(?:but|yet)\s+", answer):
        if ASSERTED_CERTAINTY.search(clause) and not QUALIFIED_CLAIM.search(clause):
            return True
    comparison = EQUIVALENT_BRANCHES.search(answer)
    if comparison is None or QUALIFIED_CLAIM.search(answer[:comparison.start()]):
        return False
    first, second = (set(re.findall(r"\b[a-z\d]{3,}\b", branch.casefold())) - {"the", "and", "for"}
                     for branch in comparison.groups())
    established = set(re.findall(r"\b[a-z\d]{3,}\b", witness.casefold()))
    return not ((first - second) & established and (second - first) & established)


def absent_context(question: str) -> tuple[str, ...]:
    return tuple(dict.fromkeys(
        match["context"].casefold().removesuffix("s") for match in ABSENT_CONTEXT.finditer(question)
        if match["context"].casefold() not in {
            "current", "active", "recent", "known", "older", "younger", "earlier", "later", "more", "less", "fewer",
        }
    ))


def contradicts_context(absences: tuple[str, ...], *source_fields: str) -> bool:
    """Return whether a positive source scope depends on an expressly absent context."""
    for context in absences:
        scope = re.compile(
            rf"\b(?P<relation>with|for|after|during|in the setting of)\s+(?:(?:a|an|any|all|the|current|active)\s+)*"
            rf"{re.escape(context)}s?\b(?![- ](?:free|negative|absent)\b)", re.IGNORECASE,
        )
        for field in source_fields:
            for match in scope.finditer(field):
                prefix = field[:match.start()]
                target = (match["relation"].casefold() == "for" and TARGET_OPERATION.search(prefix)
                          and not ESTABLISHED_RESULT.search(prefix))
                if not target:
                    return True
    return False
