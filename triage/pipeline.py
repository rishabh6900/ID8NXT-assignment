"""Run the graph over a whole inbox, then group repeat emails about the same ticket."""

from collections import Counter, defaultdict

from . import policy
from .graph import build_graph
from .tickets import TicketBook

# What ends up in the output for each email. Raw (unredacted) text is never included.
_RECORD_FIELDS = [
    "id", "received", "subject", "body", "pii_found",
    "category", "language", "confidence", "classified_by", "classify_reason",
    "action", "queue", "priority", "reason", "draft", "draft_source",
]


def _to_record(state: dict) -> dict:
    record = {field: state.get(field) for field in _RECORD_FIELDS}
    ref = state["ticket_ref"]
    ticket = state.get("ticket")
    record["ticket_ref"] = ref["ticket_id"] or ref["raw"]
    record["ticket_ref_kind"] = ref["kind"]
    record["order_ref"] = state.get("order_ref")
    record["ticket_status"] = ticket["status"] if ticket else None
    record["ticket_visit_date"] = ticket["visit_date"] if ticket else None
    record["ticket_slot"] = ticket["slot"] if ticket else None
    record["thread"] = [record["id"]]
    record["reply_on"] = record["id"] if record["draft"] else None
    return record


def _raise_priority(record: dict, at_least: str) -> None:
    if policy.PRIORITIES.index(record["priority"]) < policy.PRIORITIES.index(at_least):
        record["priority"] = at_least


def group_threads(records: list[dict]) -> None:
    """Link emails that name the same ticket, so the customer gets one reply, not three.

    The sample has no sender address, so the ticket number is the only link we have.
    The reply goes on the latest email; a customer who had to chase gets a higher priority.
    """
    by_ticket: dict[str, list[dict]] = defaultdict(list)
    for record in records:
        if record["ticket_ref_kind"] == "valid":
            by_ticket[record["ticket_ref"]].append(record)

    for ticket_id, group in by_ticket.items():
        if len(group) < 2:
            continue
        group.sort(key=lambda r: r["received"])
        ids = [r["id"] for r in group]
        latest = group[-1]
        for record in group:
            record["thread"] = ids
            _raise_priority(record, "urgent" if len(group) >= 3 else "high")
            record["reason"] += f" Customer has written {len(group)} times about {ticket_id}."
            if record is latest:
                continue
            if latest["action"] == policy.ESCALATE and record["action"] != policy.ESCALATE:
                record["reason"] += f" The latest email in this thread ({latest['id']}) was escalated to {latest['queue']}."
            if record["draft"]:
                record["draft"] = None
                record["draft_source"] = None
                record["reply_on"] = latest["id"] if latest["draft"] else None


def run_inbox(data: dict, model) -> dict:
    """Triage every email in the inbox. Returns {"summary": ..., "messages": [...]}."""
    book = TicketBook(data["open_tickets_export"])
    graph = build_graph(book, model)

    records = []
    for email in data["inbox"]:
        state = graph.invoke({
            "id": email["id"],
            "received": email["received"],
            "raw_subject": email["subject"],
            "raw_body": email["body"],
        })
        records.append(_to_record(state))

    group_threads(records)

    counts = Counter(r["action"] for r in records)
    summary = {
        "mode": model.name,
        "ticket_export_taken_at": book.exported_label,
        "emails": len(records),
        "by_action": {action: counts.get(action, 0) for action in policy.ACTIONS},
        "drafts_to_approve": sum(1 for r in records if r["draft"]),
        "answered_from_ticket_data": sorted(r["id"] for r in records if r["action"] == policy.DRAFT_REPLY),
        "model_usage": getattr(model, "usage", None),
        "model_call_failures": list(getattr(model, "failures", [])),
        "sending": "Nothing is sent. Every draft waits for a person to approve it.",
    }
    return {"summary": summary, "messages": records}
