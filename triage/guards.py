"""Rules that send an email to a person no matter what the model would say.

These run before the model. When one fires, the model is not asked at all.
A miss here is the worst failure of the whole tool, so the rules are plain
patterns that can be read and tested.
"""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Guard:
    name: str
    action: str  # "escalate" or "needs_human"
    queue: str
    priority: str
    reason: str


# (name, action, queue, priority, what to tell the reviewer, patterns)
_RULES = [
    (
        "safety",
        "escalate",
        "safety",
        "urgent",
        "Possible safety hazard",
        [
            r"\bburn(?:ing|t|s)?\b",
            r"\bsmok(?:e|ing)\b",
            r"\bspark",
            r"\bshock",
            r"\bfire\b",
            r"\bgas (?:leak|smell)",
            r"\bshort[ -]circuit",
            r"\bexplo(?:de|sion)",
            r"\bunsafe\b",
            r"\bsafe to use\b",
            r"\bcurrent lag",
        ],
    ),
    (
        "legal_threat",
        "escalate",
        "customer_care_lead",
        "urgent",
        "Customer mentions legal or regulatory action",
        [
            r"\bconsumer (?:forum|court|commission)",
            r"\blegal\b",
            r"\blawyer",
            r"\bcourt\b",
            r"\bsue\b",
            r"\bpolice\b",
        ],
    ),
    (
        "staff_conduct",
        "escalate",
        "customer_care_lead",
        "high",
        "Complaint about staff behaviour or a request for cash",
        [
            r"\brude\b",
            r"\bmisbehav",
            r"\bbribe",
            r"\bharass",
            r"\babus(?:e|ed|ive)\b",
            r"\bin cash\b",
        ],
    ),
    (
        "repeat_failure",
        "escalate",
        "service_quality",
        "high",
        "Customer reports the same fault after a repair",
        [
            r"\b(?:second|third|fourth|2nd|3rd|4th) visit\b",
            r"\bleak\w*\s+again\b",
            r"\bsame (?:problem|issue|fault)\b",
            r"\bstill not (?:fixed|working)\b",
        ],
    ),
    (
        "sensitive_documents",
        "needs_human",
        "warranty",
        "normal",
        "Identity document details in the email (redacted here); handle in the secure channel",
        [
            r"\baa?dhaa?r\b",
            r"\bpan card\b",
            r"\bpassport\b",
            r"\bbank account\b",
            r"\bcard number\b",
            r"\botp\b",
            r"\bpassword\b",
        ],
    ),
]

_COMPILED = [
    (name, action, queue, priority, reason, [re.compile(p, re.IGNORECASE) for p in patterns])
    for name, action, queue, priority, reason, patterns in _RULES
]


def check_guards(text: str, pii_found: list[str]) -> Guard | None:
    """Return the first guard that fires, or None. Rules are in priority order."""
    for name, action, queue, priority, reason, patterns in _COMPILED:
        for pattern in patterns:
            match = pattern.search(text)
            if match:
                return Guard(name, action, queue, priority, f"{reason} (matched \"{match.group(0).lower()}\").")
        if name == "sensitive_documents" and "aadhaar" in pii_found:
            return Guard(name, action, queue, priority, f"{reason}.")
    return None
