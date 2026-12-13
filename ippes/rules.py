"""Deterministic recognition of requirement checks and qualifications in normalised text.

The patterns live in data/rubric.json. They are the transparent baseline that the
LLM judge is compared with.
"""
import re
from datetime import date
from functools import cache

from ippes.case import Check, Requirement
from ippes.text import MONTHS

QUALIFICATION = "Qualification in the bid"
DATE_QUALIFICATION = "Validity does not cover the required date"

_NEGATED = re.compile(r"\b(?:no|neither|never|without|does not|do not|cannot|not yet)\b[^.;!?]{0,38}$", re.ASCII)
_REFUSED = re.compile(r"\b(?:does not|do not|will not|cannot)\b[^,.;!?]*$", re.ASCII)
_EXCLUDED = re.compile(r"\b(outside our offer|is excluded|are excluded|cannot be (?:provided|accepted))\b", re.ASCII)
_SENTENCE_END = re.compile(r"[.!?;](?:\s|$)")
_DATE = re.compile(r"\b(\d{1,2}) (" + "|".join(MONTHS) + r") (\d{4})\b", re.ASCII)
_STARTS = re.compile(r"(?:valid from|starts? on|effective from)\s*$", re.ASCII)
_ENDS = re.compile(
    r"(?:until|through|ending|ends?(?: on)?|expires?(?: on)?|expired(?: on)?|"
    r"expiry(?: date)?(?: (?:is|of|on))?|valid to|to)\s*$", re.ASCII)
_COVERS = re.compile(r"(?:covers?|valid (?:at|on)) (?:the )?(?:bid closing (?:date )?(?:of )?)?\s*$", re.ASCII)


def recognized(check: Check, text: str) -> bool:
    """Whether normalised text states the condition without negating or excluding it."""
    if check.date_target:
        return validity(text, check)["met"]
    units = [text] if check.scope == "passage" else _SENTENCE_END.split(text)
    return any(_states(check, unit) for unit in units)


def validity(text: str, check: Check) -> dict[str, bool]:
    """Compare the validity window stated in the text with the check's target date."""
    start = finish = None
    for m in _DATE.finditer(text):
        iso = _iso_date(*m.groups())
        if not iso:
            continue
        before = text[max(0, m.start() - 55):m.start()]
        if _STARTS.search(before):
            start = iso
        if _ENDS.search(before):
            finish = iso
        if not finish and check.date_role == "licence" and _COVERS.search(before) and iso == check.date_target:
            finish = iso
    target = check.date_target
    return {
        "met": bool(finish and finish >= target and (not start or start <= target)),
        "adverse": bool((finish and finish < target) or (start and start > target)),
    }


def qualifications(requirement: Requirement, text: str) -> list[str]:
    """Reasons the text limits or contradicts the requirement."""
    found = []
    for expression in requirement.adverse:
        m = _compiled(expression).search(text)
        if m and not _NEGATED.search(text[:m.start()]):
            found.append(QUALIFICATION)
            break
    if any(c.date_target and validity(text, c)["adverse"] for c in requirement.checks):
        found.append(DATE_QUALIFICATION)
    return found


def _states(check: Check, sentence: str) -> bool:
    m = _compiled(check.pattern).search(sentence)
    if not m or (check.exclude and _compiled(check.exclude).search(sentence)):
        return False
    prefix = sentence[:m.start()]
    if _NEGATED.search(prefix) or _REFUSED.search(prefix):
        return False
    return not _EXCLUDED.search(sentence)


@cache
def _compiled(pattern: str) -> re.Pattern:
    return re.compile(pattern, re.IGNORECASE | re.ASCII)


def _iso_date(day: str, month: str, year: str) -> str | None:
    try:
        return date(int(year), MONTHS.index(month) + 1, int(day)).isoformat()
    except ValueError:
        return None
