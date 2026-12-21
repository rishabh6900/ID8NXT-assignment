"""The two jobs given to a model: say what an email is asking, and word a reply.

Three interchangeable classes do those jobs:
  RulesModel   keyword rules and no reply wording. Needs no key. The default.
  GeminiModel  Gemini through the google-genai SDK. Used with `python run.py --llm`.
  (tests use their own fake model)

Both jobs receive redacted text only. Neither decides the outcome: policy.py
does that, and reply.py fills in every date.
"""

import os
import re
from typing import Literal

from pydantic import BaseModel

Category = Literal[
    "status_query",
    "refund",
    "cancellation",
    "new_booking",
    "complaint",
    "safety",
    "documents",
    "supplier_or_vendor",
    "sales_pitch",
    "other",
]
Language = Literal["english", "hinglish", "hindi", "other"]


class Classification(BaseModel):
    category: Category
    language: Language
    confidence: Literal["high", "medium", "low"]
    reason: str


class DraftReply(BaseModel):
    reply_text: str


# --------------------------------------------------------------------------
# Rules: the no-key mode, and the fallback when a model call fails.
# --------------------------------------------------------------------------

_HINGLISH_WORDS = {
    "kab", "aayega", "aayenge", "hai", "hain", "hoga", "hogi", "batao", "bataiye", "mera",
    "meri", "bhaiya", "kal", "rahe", "raha", "kar", "nahi", "nahin", "kya", "abhi", "se",
}
_DEVANAGARI = re.compile(r"[\u0900-\u097F]")

_CATEGORY_RULES: list[tuple[str, list[str]]] = [
    ("supplier_or_vendor", [r"\binvoice\b.*\b(?:payment|overdue)\b", r"\bpvt\.? ltd\b", r"\barrange payment\b"]),
    ("sales_pitch", [r"\bpartnership\b", r"\b15 minutes\b", r"\bused by \d+\+? brands\b", r"\bdemo\b"]),
    ("cancellation", [r"\bcancel"]),
    ("refund", [r"\brefund", r"\bmoney back\b"]),
    ("new_booking", [r"\bbook\b.*\binstall", r"\binstallation\b", r"\bhow do i (?:book|register)\b"]),
    ("status_query", [
        r"\bsr[\s\-]*\d", r"\bstatus\b", r"\btechnician\b", r"\bkab\b", r"\bwhen (?:will|is)\b",
        r"\bservice date\b", r"\bvisit\b", r"\bupdate\b",
    ]),
]


def detect_language(text: str) -> str:
    if _DEVANAGARI.search(text):
        return "hindi"
    words = set(re.findall(r"[a-z]+", text.lower()))
    return "hinglish" if len(words & _HINGLISH_WORDS) >= 2 else "english"


class RulesModel:
    """Keyword classifier. Brittle by design; see the README for what would replace it."""

    name = "rules (no model)"

    def classify(self, subject: str, body: str) -> tuple[Classification, str]:
        text = f"{subject}\n{body}".lower().replace("\n", " ")
        language = detect_language(text)
        for category, patterns in _CATEGORY_RULES:
            for pattern in patterns:
                if re.search(pattern, text):
                    result = Classification(
                        category=category, language=language, confidence="high",
                        reason=f"Keyword rule for {category.replace('_', ' ')}.",
                    )
                    return result, "rules"
        result = Classification(category="other", language=language, confidence="low", reason="No keyword rule matched.")
        return result, "rules"

    def draft(self, kind: str, language: str, subject: str, body: str) -> str | None:
        return None  # fixed templates are used


# --------------------------------------------------------------------------
# Gemini
# --------------------------------------------------------------------------

# A small, fast model is enough for sorting short emails and wording short replies.
DEFAULT_MODEL = "gemini-3.5-flash-lite"

REQUEST_TIMEOUT_MS = 30_000
# After this many failed calls in a row, stop asking the model and use rules for the rest.
MAX_FAILURES_IN_A_ROW = 3

CLASSIFY_SYSTEM = """\
You sort emails that arrive in the customer-support inbox of Kelvin Home Appliances, an appliance maker in India with its own field-service team. Technician visits are tracked as service requests with numbers like SR-40112.

Your label decides which team's queue the email lands in. Separate code handles ticket lookup, dates and the final decision, so your job is only to say what the sender is asking for. Personal identifiers have already been replaced with tags like [PHONE REDACTED].

Categories:
- status_query: wants to know when a technician visit will happen, or what state a service request is in.
- refund: asks about money owed for a returned or cancelled order.
- cancellation: wants a service request or order cancelled.
- new_booking: wants to book a new service, repair or installation.
- complaint: unhappy about service quality, repeated failed repairs or staff behaviour, or threatens to escalate.
- safety: describes a possible hazard such as a burning smell, smoke, sparks or an electric shock, or asks whether a product is safe to use.
- documents: is sending or asking about documents for a warranty or claim.
- supplier_or_vendor: from a supplier, vendor or partner about invoices, payments or deliveries. Not a customer.
- sales_pitch: unsolicited selling.
- other: none of the above.

When an email fits safety or complaint as well as another category, choose safety or complaint. Those go straight to a person, and missing one is the most costly mistake this system can make.

language: the language the sender wrote in. Use "hinglish" for Hindi written in Latin letters, with or without English mixed in.

confidence: use "low" whenever you had to guess. Low-confidence emails go to a person, which is always an acceptable outcome.

reason: one short sentence a support agent can read at a glance."""

DRAFT_SYSTEM = """\
You write the wording of short email replies for the customer-support team of Kelvin Home Appliances. A support agent reads every reply before it is sent.

You are given a customer's email and the one fact we know about their service request. Write a reply that tells them that fact plainly and politely.

Your reply is a template. Other code fills in the real details afterwards, because dates must come from the scheduling system and never from you. So:
- Write {ticket} where the service request number goes, and {product} where the appliance name goes.
- When the fact says the visit is scheduled, write {date} where the visit date goes and {slot} where the time window goes. Use each exactly once. For any other fact, do not use {date} or {slot}.
- {date} is replaced by text like "Saturday, 12 December 2026" and {slot} by text like "2:00 pm to 5:00 pm". Write the sentence so it reads correctly once they are filled in, for example "on {date}, from {slot}".
- Do not write any digit, date, weekday, month or time yourself, and do not use words like today, tomorrow, aaj or kal. A reply containing any of these is discarded and a fixed template is sent instead.

Say only what the fact supports. Do not promise a callback, a deadline, compensation or anything else we have not told you.

Reply in the customer's language. For Hinglish, write Hindi in Latin letters, the way the customer did. Keep the reply under 80 words, in plain text, with no subject line.

Lay it out as a short email: a greeting on its own line, a blank line, one or two short paragraphs, a blank line, then the sign-off "Kelvin Home Appliances Support" on its own line."""

_FACTS = {
    "scheduled": (
        "The visit is scheduled. The schedule is a snapshot that can change, so say this is "
        "according to our latest schedule."
    ),
    "awaiting_part": (
        "The service request is waiting for a spare part. No visit date has been set yet. "
        "We have passed the customer's message to our scheduling team so they can confirm a date."
    ),
    "unassigned": (
        "The service request is registered, but no technician has been assigned yet, so "
        "there is no visit date. We have passed the customer's message to our scheduling team "
        "so they can confirm a date."
    ),
}


class GeminiModel:
    """Gemini through the google-genai SDK, with structured output.

    The key is read from the environment (GEMINI_API_KEY), which run.py loads
    from a local .env file. Nothing is read from or written to the repository.
    """

    def __init__(self, model: str | None = None):
        # Imported here so the no-key mode does not need these packages.
        import httpx
        from google import genai
        from google.genai import errors, types

        if not (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")):
            raise SystemExit(
                "No Gemini key found. Copy .env.example to .env and set GEMINI_API_KEY, "
                "or run without --llm."
            )
        self._errors, self._types, self._httpx = errors, types, httpx
        # Free-tier keys allow only a few requests a minute, so wait and retry when
        # rate limited (429) or when the model is briefly overloaded (503).
        # The waits add up to about a minute, long enough for a per-minute limit to reset.
        retry = types.HttpRetryOptions(attempts=5, initial_delay=4.0, max_delay=30.0, http_status_codes=[429, 503])
        self.client = genai.Client(
            http_options=types.HttpOptions(timeout=REQUEST_TIMEOUT_MS, retry_options=retry)
        )
        self.model = model or os.environ.get("TRIAGE_MODEL", DEFAULT_MODEL)
        self.name = self.model
        self._rules = RulesModel()
        self.failures: list[str] = []
        self._failures_in_a_row = 0
        self.usage = {"calls": 0, "input_tokens": 0, "output_tokens": 0}

    def _generate(self, system: str, user: str, schema: type[BaseModel]):
        """One structured-output call. Returns the parsed object, or None if there is none."""
        response = self.client.models.generate_content(
            model=self.model,
            contents=user,
            config=self._types.GenerateContentConfig(
                system_instruction=system,
                response_mime_type="application/json",
                response_schema=schema,
            ),
        )
        used = response.usage_metadata
        if used is not None:
            self.usage["calls"] += 1
            self.usage["input_tokens"] += used.prompt_token_count or 0
            # Thinking tokens are billed as output.
            self.usage["output_tokens"] += (used.candidates_token_count or 0) + (used.thoughts_token_count or 0)
        parsed = response.parsed
        return parsed if isinstance(parsed, schema) else None

    def _call(self, what: str, system: str, user: str, schema: type[BaseModel]):
        """Call the model. Any failure returns None, and the caller falls back to rules or templates."""
        if self._failures_in_a_row >= MAX_FAILURES_IN_A_ROW:
            return None  # the model is down; do not make every remaining email wait for a timeout

        errors = self._errors
        problem = None
        result = None
        try:
            result = self._generate(system, user, schema)
        except errors.ClientError as err:
            message = err.message or ""
            if err.code in (401, 403) or "API key" in message:
                # No point trying the other emails with a key that does not work.
                raise SystemExit("Gemini rejected the API key. Check GEMINI_API_KEY in .env, or run without --llm.") from err
            if err.code == 404:
                raise SystemExit(f"Model '{self.model}' is not available. Check TRIAGE_MODEL.") from err
            problem = f"API error {err.code}"
        except errors.APIError as err:
            problem = f"API error {err.code}"
        except self._httpx.TransportError:
            problem = "network error or timeout"
        else:
            if result is None:
                problem = "no usable answer from the model"

        if problem is None:
            self._failures_in_a_row = 0
            return result
        self._failures_in_a_row += 1
        self.failures.append(f"{what}: {problem}")
        if self._failures_in_a_row == MAX_FAILURES_IN_A_ROW:
            self.failures.append(f"model switched off after {MAX_FAILURES_IN_A_ROW} failures in a row; rules used for the rest")
        return None

    def classify(self, subject: str, body: str) -> tuple[Classification, str]:
        result = self._call("classify", CLASSIFY_SYSTEM, f"Subject: {subject}\n\n{body}", Classification)
        if result is None:
            fallback, _ = self._rules.classify(subject, body)
            return fallback, "rules (model call failed)"
        return result, self.model

    def draft(self, kind: str, language: str, subject: str, body: str) -> str | None:
        fact = _FACTS.get(kind)
        if fact is None:
            return None
        user = (
            f"Customer's language: {language}\n\n"
            f"What we know: {fact}\n\n"
            f"Customer's email:\nSubject: {subject}\n\n{body}"
        )
        result = self._call("draft", DRAFT_SYSTEM, user, DraftReply)
        return result.reply_text if result is not None else None
