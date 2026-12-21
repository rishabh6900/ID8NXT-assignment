"""Find service request numbers in an email and look them up.

The rule here is strict on purpose: a ticket matches only when the email
contains "SR" followed by exactly five digits, and that exact number is in the
export. "SR-4011" is never completed to SR-40112 or SR-40118.
"""

import re
from dataclasses import dataclass
from datetime import datetime

_SR = re.compile(r"\bSR[\s\-\u2013]*(\d+)\b", re.IGNORECASE)
_ORDER = re.compile(r"\bKH[\s\-\u2013]*(\d{5})\b", re.IGNORECASE)

TICKET_DIGITS = 5


@dataclass(frozen=True)
class TicketRef:
    """What the email says about a ticket number.

    kind is one of:
      "valid"      one well-formed number, in ticket_id
      "malformed"  something like SR-4011; raw holds what the customer wrote
      "ambiguous"  more than one different well-formed number
      "none"       no service request number at all
    """

    kind: str
    ticket_id: str | None = None
    raw: str | None = None


def find_ticket_ref(text: str) -> TicketRef:
    valid: list[str] = []
    malformed: list[str] = []
    for match in _SR.finditer(text):
        digits = match.group(1)
        if len(digits) == TICKET_DIGITS:
            valid.append(f"SR-{digits}")
        else:
            malformed.append(match.group(0))

    unique = list(dict.fromkeys(valid))
    if len(unique) == 1:
        return TicketRef("valid", ticket_id=unique[0], raw=unique[0])
    if len(unique) > 1:
        return TicketRef("ambiguous", raw=", ".join(unique))
    if malformed:
        return TicketRef("malformed", raw=malformed[0])
    return TicketRef("none")


def find_order_ref(text: str) -> str | None:
    match = _ORDER.search(text)
    return f"KH-{match.group(1)}" if match else None


class TicketBook:
    """The ticket export, looked up by exact ticket number only."""

    def __init__(self, export: dict):
        self.exported_at: str = export.get("exported_at", "")
        self._by_id = {t["ticket"]: t for t in export.get("tickets", [])}

    @property
    def exported_label(self) -> str:
        """'2026-12-11T07:00:00+05:30' -> '07:00 on 11 December 2026', for people to read."""
        try:
            taken = datetime.fromisoformat(self.exported_at)
        except ValueError:
            return self.exported_at or "an unknown time"
        return f"{taken:%H:%M} on {taken.day} {taken:%B %Y}"

    def get(self, ticket_id: str | None) -> dict | None:
        if ticket_id is None:
            return None
        return self._by_id.get(ticket_id)
