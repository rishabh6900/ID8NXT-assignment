"""Write the results: a JSON file for machines and a Markdown review queue for the team."""

import json
from pathlib import Path

from . import policy

_SECTIONS = [
    (policy.ESCALATE, "Escalations", "A person must handle these first. No reply is drafted."),
    (policy.NEEDS_HUMAN, "Needs a person", "The tool cannot answer these from the data it has. No reply is drafted."),
    (policy.DRAFT_REPLY, "Drafts to approve: visit date found", "Answered from an exact ticket match. Check and send."),
    (policy.HOLDING_REPLY, "Drafts to approve: no date yet", "Honest holding reply. Dispatch also needs to set a date."),
    (policy.ASK_CUSTOMER, "Drafts to approve: ticket number unclear", "Asks the customer for the full number instead of guessing."),
    (policy.NO_REPLY, "No reply", "Nothing to send."),
]

_PRIORITY_ORDER = {name: rank for rank, name in enumerate(reversed(policy.PRIORITIES))}


def _quote(text: str) -> str:
    return "\n".join(f"> {line}" if line else ">" for line in text.splitlines())


def _ticket_line(record: dict) -> str:
    if record["ticket_ref_kind"] == "none":
        return record["order_ref"] or "none"
    if record["ticket_ref_kind"] != "valid":
        return f"{record['ticket_ref']} ({record['ticket_ref_kind']}, not matched)"
    if record["ticket_status"] is None:
        return f"{record['ticket_ref']} (not in export)"
    line = f"{record['ticket_ref']} ({record['ticket_status']}"
    if record["ticket_visit_date"]:
        line += f", {record['ticket_visit_date']} {record['ticket_slot']}"
    return line + ")"


def _message_block(record: dict) -> str:
    lines = [
        f"### {record['id']}: {record['subject']}",
        "",
        f"- **Priority:** {record['priority']}",
        f"- **Queue:** {record['queue']}",
        f"- **Why:** {record['reason']}",
        f"- **Ticket:** {_ticket_line(record)}",
        f"- **Category:** {record['category']}, from {record['classified_by']}",
    ]
    if len(record["thread"]) > 1:
        lines.append(f"- **Same ticket as:** {', '.join(i for i in record['thread'] if i != record['id'])}")
    if record["pii_found"]:
        lines.append(f"- **Redacted:** {', '.join(record['pii_found'])}")
    lines += ["", _quote(record["body"]), ""]
    if record["draft"]:
        lines += [f"Draft reply ({record['draft_source']}):", "", "```text", record["draft"], "```", ""]
    elif record["reply_on"]:
        lines += [f"One reply covers this thread; see the draft on {record['reply_on']}.", ""]
    return "\n".join(lines)


def render_review(results: dict) -> str:
    summary, records = results["summary"], results["messages"]
    out = [
        "# Support inbox review queue",
        "",
        f"{summary['emails']} emails triaged. Mode: {summary['mode']}. "
        f"Ticket data is a snapshot taken at {summary['ticket_export_taken_at']}.",
        "",
        f"**{summary['sending']}**",
        "",
        "| Outcome | Emails | IDs |",
        "|---|---|---|",
    ]
    for action, title, _ in _SECTIONS:
        ids = [r["id"] for r in records if r["action"] == action]
        out.append(f"| {title} | {len(ids)} | {', '.join(ids) or '-'} |")
    out.append("")
    if summary["model_call_failures"]:
        out += [f"Model calls that failed and fell back to rules: {len(summary['model_call_failures'])}.", ""]

    for action, title, note in _SECTIONS:
        section = [r for r in records if r["action"] == action]
        if not section:
            continue
        section.sort(key=lambda r: (_PRIORITY_ORDER[r["priority"]], r["received"]))
        out += [f"## {title}", "", note, ""]
        out += [_message_block(record) for record in section]
    return "\n".join(out).rstrip() + "\n"


def write_outputs(results: dict, out_dir: Path) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "results.json"
    review_path = out_dir / "review.md"
    json_path.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    review_path.write_text(render_review(results), encoding="utf-8")
    return json_path, review_path
