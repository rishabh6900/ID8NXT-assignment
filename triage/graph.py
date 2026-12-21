"""The triage flow for one email, as a LangGraph graph.

    redact_pii -> extract_ticket -> check_guards --(guard fired)--------+
                                         |                              |
                                         v                              v
                                   classify_email --------------> lookup_ticket
                                                                        |
                                                                  decide_action
                                                                        |
                                              (a reply is allowed) -----+----- (no reply) -> END
                                                        |
                                                   write_draft -> END

When a guard fires, the model is skipped: it is never asked about a safety,
legal, misconduct or identity-document email.
"""

from dataclasses import asdict
from datetime import datetime
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from . import policy, reply
from .guards import Guard, check_guards
from .redact import redact
from .tickets import TicketBook, TicketRef, find_order_ref, find_ticket_ref


class TriageState(TypedDict, total=False):
    # input
    id: str
    received: str
    raw_subject: str
    raw_body: str
    # redact_pii: the only text any later step reads
    subject: str
    body: str
    pii_found: list[str]
    # extract_ticket
    ticket_ref: dict
    order_ref: str | None
    # check_guards
    guard: dict | None
    # classify_email
    category: str
    language: str | None
    confidence: str | None
    classify_reason: str
    classified_by: str
    # lookup_ticket
    ticket: dict | None
    # decide_action
    action: str
    queue: str
    priority: str
    reason: str
    draft_kind: str | None
    # write_draft
    draft: str | None
    draft_source: str | None


def build_graph(book: TicketBook, model):
    """Compile the graph. `model` is anything with classify() and draft() (see llm.py)."""

    def redact_pii(state: TriageState) -> dict:
        subject, found_subject = redact(state["raw_subject"])
        body, found_body = redact(state["raw_body"])
        return {"subject": subject, "body": body, "pii_found": sorted(set(found_subject + found_body))}

    def extract_ticket(state: TriageState) -> dict:
        text = f"{state['subject']}\n{state['body']}"
        return {"ticket_ref": asdict(find_ticket_ref(text)), "order_ref": find_order_ref(text)}

    def check_guards_node(state: TriageState) -> dict:
        guard = check_guards(f"{state['subject']}\n{state['body']}", state["pii_found"])
        if guard is None:
            return {"guard": None}
        return {
            "guard": asdict(guard),
            "category": guard.name,
            "language": None,
            "confidence": None,
            "classify_reason": guard.reason,
            "classified_by": "guard rule, model not asked",
        }

    def classify_email(state: TriageState) -> dict:
        result, source = model.classify(state["subject"], state["body"])
        return {
            "category": result.category,
            "language": result.language,
            "confidence": result.confidence,
            "classify_reason": result.reason,
            "classified_by": source,
        }

    def lookup_ticket(state: TriageState) -> dict:
        return {"ticket": book.get(state["ticket_ref"]["ticket_id"])}

    def decide_action(state: TriageState) -> dict:
        decision = policy.decide(
            guard=Guard(**state["guard"]) if state.get("guard") else None,
            category=state.get("category"),
            confidence=state.get("confidence"),
            ref=TicketRef(**state["ticket_ref"]),
            ticket=state.get("ticket"),
            order_ref=state.get("order_ref"),
            received=datetime.fromisoformat(state["received"]).date(),
            exported_at=book.exported_label,
        )
        return {**asdict(decision), "draft": None, "draft_source": None}

    def write_draft(state: TriageState) -> dict:
        kind = state["draft_kind"]
        model_text = None
        if kind in reply.MODEL_WRITABLE:
            model_text = model.draft(kind, state.get("language") or "english", state["subject"], state["body"])
        draft, source = reply.build_draft(
            kind,
            state.get("language"),
            ticket=state.get("ticket"),
            raw_ref=state["ticket_ref"].get("raw"),
            model_text=model_text,
        )
        return {"draft": draft, "draft_source": source}

    graph = StateGraph(TriageState)
    graph.add_node("redact_pii", redact_pii)
    graph.add_node("extract_ticket", extract_ticket)
    graph.add_node("check_guards", check_guards_node)
    graph.add_node("classify_email", classify_email)
    graph.add_node("lookup_ticket", lookup_ticket)
    graph.add_node("decide_action", decide_action)
    graph.add_node("write_draft", write_draft)

    graph.add_edge(START, "redact_pii")
    graph.add_edge("redact_pii", "extract_ticket")
    graph.add_edge("extract_ticket", "check_guards")
    graph.add_conditional_edges(
        "check_guards",
        lambda state: "guard_fired" if state.get("guard") else "ask_model",
        {"guard_fired": "lookup_ticket", "ask_model": "classify_email"},
    )
    graph.add_edge("classify_email", "lookup_ticket")
    graph.add_edge("lookup_ticket", "decide_action")
    graph.add_conditional_edges(
        "decide_action",
        lambda state: "reply" if state.get("draft_kind") else "no_reply",
        {"reply": "write_draft", "no_reply": END},
    )
    graph.add_edge("write_draft", END)
    return graph.compile()
