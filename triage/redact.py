"""Remove personal identifiers from email text.

This runs first. Every later step, including the model, sees only the redacted
text, and only the redacted text is written to the output files.
"""

import re

# Aadhaar: 12 digits, usually written in groups of four.
_AADHAAR = re.compile(r"(?<!\d)\d{4}[ -]?\d{4}[ -]?\d{4}(?!\d)")

# Indian mobile number: optional +91 / 91 / 0 prefix, then 10 digits starting 6-9.
# Ticket and order numbers have 5 digits, so they cannot match.
_PHONE = re.compile(r"(?<![\d-])(?:\+?91[ -]?|0)?[6-9]\d{4}[ -]?\d{5}(?!\d)")

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")

# Order matters: Aadhaar first, so its last 10 digits are not read as a phone number.
_PATTERNS = [
    ("aadhaar", _AADHAAR, "[AADHAAR REDACTED]"),
    ("phone", _PHONE, "[PHONE REDACTED]"),
    ("email", _EMAIL, "[EMAIL REDACTED]"),
]


def redact(text: str) -> tuple[str, list[str]]:
    """Return the text with identifiers replaced, and the kinds that were found."""
    found = []
    for kind, pattern, tag in _PATTERNS:
        text, count = pattern.subn(tag, text)
        if count:
            found.append(kind)
    return text, found
