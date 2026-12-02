"""Catch absolute recommendations attributed solely to an explicitly optional rule."""

import re


OPTIONAL = re.compile(
    r"\b(?:may (?:be |receive|choose|consider|offer|use|undergo)|"
    r"(?:can|could) be (?:offered|considered)|optional|on an individual basis|"
    r"selectively offer|shared decision[- ]making)\b", re.I,
)
REQUIRED = re.compile(
    r"\b(?:routinely|routine\b|must|mandatory|required|always|every(?:one)?|"
    r"all (?:people|adults|patients|participants)|contraindicated|prohibited|never)\b", re.I,
)
NEGATED = re.compile(r"\b(?:not|except|incorrect|false|least appropriate)\b", re.I)


def overstates_witness(question: str, answer: str, witness: str) -> bool:
    if NEGATED.search(question) or not OPTIONAL.search(witness):
        return False
    if REQUIRED.search(witness) or OPTIONAL.search(answer) or NEGATED.search(answer):
        return False
    return bool(REQUIRED.search(answer))
