"""The rules that pick the outcome for an email.

Inputs: what the guards found, what the classifier said, and what the ticket
export says. Output: one action. This is plain code so every outcome can be
explained and tested. The classifier can only make an outcome more cautious.
"""

from dataclasses import dataclass
from datetime import date

from . import reply
from .guards import Guard
from .tickets import TicketRef

# Actions
DRAFT_REPLY = "draft_reply"      # answers the question from the export; a person approves it
HOLDING_REPLY = "holding_reply"  # honest "no date yet" reply, plus a flag to dispatch
ASK_CUSTOMER = "ask_customer"    # asks the customer for a usable ticket number
NEEDS_HUMAN = "needs_human"      # a person must handle it; no draft
ESCALATE = "escalate"            # a person must handle it first; no draft
NO_REPLY = "no_reply"            # nothing to send

ACTIONS = [ESCALATE, NEEDS_HUMAN, DRAFT_REPLY, HOLDING_REPLY, ASK_CUSTOMER, NO_REPLY]

PRIORITIES = ["low", "normal", "high", "urgent"]


@dataclass(frozen=True)
class Decision:
    action: str
    queue: str
    priority: str
    reason: str
    draft_kind: str | None = None


def decide(
    *,
    guard: Guard | None,
    category: str | None,
    confidence: str | None,
    ref: TicketRef,
    ticket: dict | None,
    order_ref: str | None,
    received: date,
    exported_at: str,
) -> Decision:
    if guard is not None:
        reason = guard.reason
        if ticket and ticket["status"] == "closed":
            reason += f" Ticket {ticket['ticket']} shows as closed in the export."
        return Decision(guard.action, guard.queue, guard.priority, reason)

    # The classifier may raise a concern the patterns missed. It goes to a person.
    if category == "safety":
        return Decision(ESCALATE, "safety", "urgent", "Classifier flagged a possible safety hazard.")
    if category == "complaint":
        return Decision(ESCALATE, "customer_care_lead", "high", "Classifier flagged a complaint.")

    if confidence == "low":
        return Decision(NEEDS_HUMAN, "support", "normal", "Classifier was unsure what this email is asking.")

    if category == "supplier_or_vendor":
        return Decision(NEEDS_HUMAN, "accounts", "low", "From a supplier, not a customer. Forward to accounts; no customer reply.")
    if category == "sales_pitch":
        return Decision(NO_REPLY, "none", "low", "Unsolicited sales email.")
    if category == "refund":
        about = f" for order {order_ref}" if order_ref else ""
        return Decision(NEEDS_HUMAN, "refunds", "normal", f"Refund question{about}. The tool has no order or refund data.")
    if category == "cancellation":
        about = f" {ref.ticket_id}" if ref.ticket_id else ""
        return Decision(NEEDS_HUMAN, "dispatch", "normal", f"Asks to cancel{about}. That needs a change in the field-service system, not a reply.")
    if category == "new_booking":
        return Decision(NEEDS_HUMAN, "bookings", "normal", "Wants to book a new service. The tool has no booking process to quote.")
    if category == "documents":
        return Decision(NEEDS_HUMAN, "warranty", "normal", "About warranty or claim documents.")
    if category != "status_query":
        return Decision(NEEDS_HUMAN, "support", "normal", "Not a question the tool can answer.")

    return _decide_status_query(ref, ticket, received, exported_at)


def _decide_status_query(ref: TicketRef, ticket: dict | None, received: date, exported_at: str) -> Decision:
    if ref.kind == "none":
        return Decision(ASK_CUSTOMER, "support", "normal", "Status question with no service request number.", reply.ASK_TICKET)
    if ref.kind == "malformed":
        return Decision(
            ASK_CUSTOMER, "support", "normal",
            f"\"{ref.raw}\" is not a full service request number (five digits needed). Not guessing which ticket it is.",
            reply.CLARIFY_TICKET,
        )
    if ref.kind == "ambiguous":
        return Decision(NEEDS_HUMAN, "dispatch", "normal", f"Email names more than one service request ({ref.raw}).")
    if ticket is None:
        return Decision(
            NEEDS_HUMAN, "dispatch", "normal",
            f"{ref.ticket_id} is not in the ticket export ({exported_at}). It may be newer than the export.",
        )

    status = ticket["status"]
    if status == "scheduled":
        if not ticket.get("visit_date") or not ticket.get("slot"):
            return Decision(NEEDS_HUMAN, "dispatch", "normal", f"{ref.ticket_id} is marked scheduled but has no date or slot.")
        visit = date.fromisoformat(ticket["visit_date"])
        if visit > received:
            return Decision(
                DRAFT_REPLY, "support", "normal",
                f"Exact match on {ref.ticket_id}; visit is scheduled on a later date.",
                reply.SCHEDULED,
            )
        if visit == received:
            return Decision(
                NEEDS_HUMAN, "dispatch", "high",
                f"Visit for {ref.ticket_id} is on the day the customer wrote. A ticket export from "
                f"{exported_at} cannot say where the technician is.",
            )
        return Decision(NEEDS_HUMAN, "dispatch", "high", f"Scheduled visit date for {ref.ticket_id} has passed and the ticket is still open.")
    if status == "awaiting_part":
        return Decision(HOLDING_REPLY, "dispatch", "normal", f"{ref.ticket_id} is waiting for a part; no visit date to give.", reply.AWAITING_PART)
    if status == "unassigned":
        return Decision(HOLDING_REPLY, "dispatch", "high", f"{ref.ticket_id} has no technician assigned; no visit date to give.", reply.UNASSIGNED)
    if status == "closed":
        return Decision(NEEDS_HUMAN, "dispatch", "normal", f"{ref.ticket_id} is closed, but the customer is still asking about it.")
    return Decision(NEEDS_HUMAN, "dispatch", "normal", f"{ref.ticket_id} has status \"{status}\", which the tool does not answer.")
