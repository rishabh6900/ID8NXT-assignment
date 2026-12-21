"""Reply wording, and the rule that only code may put a date into a reply.

A reply is a template with placeholders. The wording can come from the fixed
templates below or from the model. Either way, code fills in the ticket
number, product, date and time window from the ticket export. A model draft
that contains any digit, weekday, month or relative day is thrown away.
"""

import re
from datetime import date

SIGN_OFF = "Kelvin Home Appliances Support"

_WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
_MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]

# Kinds of reply. The first one states a date; the others must not.
SCHEDULED = "scheduled"
AWAITING_PART = "awaiting_part"
UNASSIGNED = "unassigned"
CLARIFY_TICKET = "clarify_ticket"
ASK_TICKET = "ask_ticket"

MODEL_WRITABLE = {SCHEDULED, AWAITING_PART, UNASSIGNED}

_TEMPLATES = {
    (SCHEDULED, "english"): (
        "Hello,\n\n"
        "Thank you for contacting Kelvin Home Appliances. Your {product} service request "
        "{ticket} is scheduled for {date}, in the {slot} window.\n\n"
        "This is from our schedule as of this morning. If you need a different day, "
        "please reply to this email.\n\n"
        f"Regards,\n{SIGN_OFF}"
    ),
    (SCHEDULED, "hinglish"): (
        "Namaste,\n\n"
        "Kelvin Home Appliances se sampark karne ke liye dhanyavaad. Aapka {product} service "
        "request {ticket} {date} ko, {slot} ke time slot mein scheduled hai.\n\n"
        "Yeh jaankari aaj subah ke schedule ke hisaab se hai. Agar aapko koi aur din chahiye, "
        "to isi email ka reply karein.\n\n"
        f"Dhanyavaad,\n{SIGN_OFF}"
    ),
    (AWAITING_PART, "english"): (
        "Hello,\n\n"
        "Thank you for your patience. Your {product} service request {ticket} is waiting for "
        "a spare part, so a visit date has not been set yet.\n\n"
        "We have shared your message with our scheduling team so they can confirm a date "
        "with you once the part is available.\n\n"
        f"Regards,\n{SIGN_OFF}"
    ),
    (AWAITING_PART, "hinglish"): (
        "Namaste,\n\n"
        "Aapke dhairya ke liye dhanyavaad. Aapka {product} service request {ticket} ek spare "
        "part ka intezaar kar raha hai, isliye visit ki date abhi tay nahi hui hai.\n\n"
        "Humne aapka message scheduling team ko bhej diya hai, taaki part aate hi woh aapke "
        "saath date confirm kar sakein.\n\n"
        f"Dhanyavaad,\n{SIGN_OFF}"
    ),
    (UNASSIGNED, "english"): (
        "Hello,\n\n"
        "Thank you for writing to us, and sorry for the wait. Your {product} service request "
        "{ticket} is registered with us, but a technician has not been assigned yet, so we do "
        "not have a visit date to share right now.\n\n"
        "We have shared your message with our scheduling team so they can confirm a date "
        "with you.\n\n"
        f"Regards,\n{SIGN_OFF}"
    ),
    (UNASSIGNED, "hinglish"): (
        "Namaste,\n\n"
        "Intezaar ke liye maafi chahte hain. Aapka {product} service request {ticket} humare "
        "paas registered hai, lekin abhi technician assign nahi hua hai, isliye visit ki date "
        "abhi hum nahi bata sakte.\n\n"
        "Humne aapka message scheduling team ko bhej diya hai, taaki woh aapke saath date "
        "confirm kar sakein.\n\n"
        f"Dhanyavaad,\n{SIGN_OFF}"
    ),
    (CLARIFY_TICKET, "english"): (
        "Hello,\n\n"
        "Thank you for contacting Kelvin Home Appliances. We could not find a service request "
        "matching the number in your email ({raw_ref}). Service request numbers have the "
        "letters SR followed by five digits.\n\n"
        "Could you please check your booking confirmation and reply with the full number? "
        "We will then share the status.\n\n"
        f"Regards,\n{SIGN_OFF}"
    ),
    (CLARIFY_TICKET, "hinglish"): (
        "Namaste,\n\n"
        "Aapke email mein diya gaya number ({raw_ref}) humare kisi service request se match "
        "nahi ho raha hai. Service request number mein SR ke baad paanch ank hote hain.\n\n"
        "Kripya apna booking confirmation dekhkar poora number reply mein bhejein, taaki hum "
        "aapko status bata sakein.\n\n"
        f"Dhanyavaad,\n{SIGN_OFF}"
    ),
    (ASK_TICKET, "english"): (
        "Hello,\n\n"
        "Thank you for contacting Kelvin Home Appliances. To check the status we need your "
        "service request number: the letters SR followed by five digits, shown on your "
        "booking confirmation.\n\n"
        "Could you please reply with that number? We will then share the status.\n\n"
        f"Regards,\n{SIGN_OFF}"
    ),
    (ASK_TICKET, "hinglish"): (
        "Namaste,\n\n"
        "Status check karne ke liye humein aapka service request number chahiye: SR ke baad "
        "paanch ank, jo aapke booking confirmation par likha hota hai.\n\n"
        "Kripya woh number reply mein bhejein, taaki hum aapko status bata sakein.\n\n"
        f"Dhanyavaad,\n{SIGN_OFF}"
    ),
}

_PLACEHOLDER = re.compile(r"\{(\w+)\}")
_ALLOWED = {"ticket", "product", "date", "slot"}

# Words that state or imply a day. The model may not use any of them.
# "May" is left out because it is also an ordinary word ("you may reply"); a
# date written with it would still need a digit, which is rejected anyway.
_DAY_WORDS = re.compile(
    r"\b(?:"
    + "|".join(_WEEKDAYS + [m for m in _MONTHS if m != "May"])
    + r"|today|tomorrow|tonight|yesterday|aaj|kal|parso|parson)\b",
    re.IGNORECASE,
)

MAX_DRAFT_CHARS = 1200


def format_date(iso_date: str) -> str:
    """'2026-12-12' -> 'Saturday, 12 December 2026'."""
    d = date.fromisoformat(iso_date)
    return f"{_WEEKDAYS[d.weekday()]}, {d.day} {_MONTHS[d.month - 1]} {d.year}"


def _format_time(hhmm: str) -> str:
    hour, minute = (int(part) for part in hhmm.split(":"))
    suffix = "am" if hour < 12 else "pm"
    return f"{hour % 12 or 12}:{minute:02d} {suffix}"


def format_slot(slot: str) -> str:
    """'14:00-17:00' -> '2:00 pm to 5:00 pm'."""
    start, end = slot.split("-")
    return f"{_format_time(start)} to {_format_time(end)}"


def template_for(kind: str, language: str | None) -> str:
    lang = "hinglish" if language in ("hinglish", "hindi") else "english"
    return _TEMPLATES[(kind, lang)]


def check_model_draft(text: str, kind: str) -> str | None:
    """Return why a model draft must be rejected, or None when it is acceptable."""
    if not text or not text.strip():
        return "empty draft"
    if len(text) > MAX_DRAFT_CHARS:
        return "draft too long"

    placeholders = _PLACEHOLDER.findall(text)
    unknown = sorted(set(placeholders) - _ALLOWED)
    if unknown:
        return f"unknown placeholder {{{unknown[0]}}}"

    bare = _PLACEHOLDER.sub("", text)
    if "{" in bare or "}" in bare:
        return "stray braces"
    if re.search(r"\d", bare):
        return "model wrote a number"
    day_word = _DAY_WORDS.search(bare)
    if day_word:
        return f"model wrote a day or date word ('{day_word.group(0)}')"

    if "ticket" not in placeholders:
        return "missing {ticket}"
    if kind == SCHEDULED:
        if placeholders.count("date") != 1 or placeholders.count("slot") != 1:
            return "scheduled reply must use {date} and {slot} exactly once"
    elif "date" in placeholders or "slot" in placeholders:
        return "reply for a ticket with no visit date must not use {date} or {slot}"
    return None


def fill(text: str, *, ticket: dict | None = None, raw_ref: str | None = None) -> str:
    """Fill placeholders from the ticket export. Never from the model."""
    values = {"raw_ref": raw_ref or ""}
    if ticket:
        values["ticket"] = ticket["ticket"]
        values["product"] = ticket["product"]
        if ticket.get("visit_date"):
            values["date"] = format_date(ticket["visit_date"])
        if ticket.get("slot"):
            values["slot"] = format_slot(ticket["slot"])
    for key, value in values.items():
        text = text.replace("{" + key + "}", value)
    return text


def build_draft(
    kind: str,
    language: str | None,
    *,
    ticket: dict | None = None,
    raw_ref: str | None = None,
    model_text: str | None = None,
) -> tuple[str, str]:
    """Return (draft, source). Falls back to the fixed template when the model draft is rejected."""
    source = "template"
    wording = template_for(kind, language)
    if model_text is not None and kind in MODEL_WRITABLE:
        problem = check_model_draft(model_text, kind)
        if problem is None:
            wording, source = model_text.strip(), "model wording, dates filled by code"
        else:
            source = f"template (model draft rejected: {problem})"

    draft = fill(wording, ticket=ticket, raw_ref=raw_ref)
    if _PLACEHOLDER.search(draft):
        # A placeholder with no value in the export. Never send that to a customer.
        raise ValueError(f"unfilled placeholder in draft for kind '{kind}'")
    return draft, source
