"""Tests for the parts that must not go wrong.

The worst things this tool could do are: tell a customer a wrong date, auto-reply
to a safety or legal email, or leak an identity number. Each has a test below.
No test needs an API key: a fake model stands in for Gemini, and the fake is
deliberately wrong, to prove the code around the model holds.

    python -m unittest
"""

import json
import re
import unittest
from datetime import date
from pathlib import Path

from triage import policy, reply
from triage.llm import Classification, RulesModel
from triage.pipeline import run_inbox
from triage.report import render_review
from triage.tickets import find_ticket_ref

DATA = json.loads((Path(__file__).resolve().parent.parent / "data" / "client-inbox.json").read_text(encoding="utf-8"))

AADHAAR = "4521 8890 1234"
PHONE = "90000 11223"


class FakeModel:
    """A model that says every email is a simple status question, and can write a bad draft."""

    name = "fake model"

    def __init__(self, draft_text: str | None = None):
        self.draft_text = draft_text
        self.seen: list[str] = []       # every piece of text the model was shown
        self.classified: list[str] = []  # bodies it was asked to classify

    def classify(self, subject, body):
        self.seen += [subject, body]
        self.classified.append(body)
        result = Classification(category="status_query", language="english", confidence="high", reason="fake")
        return result, self.name

    def draft(self, kind, language, subject, body):
        self.seen += [subject, body]
        return self.draft_text


def by_id(results: dict) -> dict:
    return {record["id"]: record for record in results["messages"]}


class TicketMatching(unittest.TestCase):
    def test_short_ticket_number_matches_nothing(self):
        ref = find_ticket_ref("SR-4011 status please, booked on Monday.")
        self.assertEqual(ref.kind, "malformed")
        self.assertIsNone(ref.ticket_id)

    def test_loose_formatting_is_normalised(self):
        self.assertEqual(find_ticket_ref("sr 40133 kab hoga please batao").ticket_id, "SR-40133")

    def test_m14_gets_no_date_and_no_guess(self):
        record = by_id(run_inbox(DATA, RulesModel()))["m14"]
        self.assertEqual(record["action"], policy.ASK_CUSTOMER)
        self.assertIsNone(record["ticket_status"])
        self.assertIn("SR-4011", record["draft"])
        # SR-4011 is a prefix of two real tickets. Neither may appear, nor any date or time.
        for forbidden in ("SR-40112", "SR-40118", "December", "2026"):
            self.assertNotIn(forbidden, record["draft"])
        self.assertIsNone(re.search(r"\d{1,2}:\d{2}", record["draft"]))

    def test_ticket_missing_from_export_goes_to_a_person(self):
        record = by_id(run_inbox(DATA, RulesModel()))["m21"]
        self.assertEqual(record["action"], policy.NEEDS_HUMAN)
        self.assertIsNone(record["draft"])


class ModelCannotOverrideGuards(unittest.TestCase):
    def test_safety_legal_and_conduct_emails_never_get_a_reply(self):
        fake = FakeModel()
        records = by_id(run_inbox(DATA, fake))
        for message_id in ("m03", "m11", "m20"):
            with self.subTest(message=message_id):
                self.assertEqual(records[message_id]["action"], policy.ESCALATE)
                self.assertIsNone(records[message_id]["draft"])
                # The model was not even asked about this email.
                self.assertNotIn(records[message_id]["body"], fake.classified)

    def test_model_raised_safety_concern_is_escalated(self):
        decision = policy.decide(
            guard=None, category="safety", confidence="high",
            ref=find_ticket_ref("SR-40087"), ticket=None, order_ref=None,
            received=date(2026, 12, 11), exported_at="",
        )
        self.assertEqual(decision.action, policy.ESCALATE)

    def test_unsure_model_sends_email_to_a_person(self):
        class UnsureModel(FakeModel):
            def classify(self, subject, body):
                result = Classification(category="status_query", language="english", confidence="low", reason="unsure")
                return result, self.name

        records = by_id(run_inbox(DATA, UnsureModel()))
        self.assertEqual(records["m05"]["action"], policy.NEEDS_HUMAN)
        self.assertIsNone(records["m05"]["draft"])


class PersonalDataStaysOut(unittest.TestCase):
    def test_identity_and_phone_numbers_never_reach_the_model_or_the_output(self):
        fake = FakeModel(draft_text="Your {product} request {ticket} is set for {date}, {slot}.")
        results = run_inbox(DATA, fake)
        shown_to_model = "\n".join(fake.seen)
        written = json.dumps(results, ensure_ascii=False) + render_review(results)
        for secret in (AADHAAR, AADHAAR.replace(" ", ""), PHONE):
            with self.subTest(secret=secret):
                self.assertNotIn(secret, shown_to_model)
                self.assertNotIn(secret, written)
        self.assertIn("aadhaar", by_id(results)["m08"]["pii_found"])
        self.assertIn("phone", by_id(results)["m03"]["pii_found"])


class OnlyCodeWritesDates(unittest.TestCase):
    def test_model_draft_with_a_wrong_date_is_replaced_by_the_template(self):
        fake = FakeModel(draft_text="Hello, your {product} visit for {ticket} is on 25 December at 9 am. {date} {slot}")
        record = by_id(run_inbox(DATA, fake))["m05"]
        self.assertNotIn("25 December", record["draft"])
        self.assertIn("Saturday, 12 December 2026", record["draft"])
        self.assertIn("2:00 pm to 5:00 pm", record["draft"])
        self.assertIn("rejected", record["draft_source"])

    def test_model_draft_with_placeholders_is_filled_from_the_export(self):
        fake = FakeModel(draft_text="Hello, your {product} visit for {ticket} is on {date}, {slot}.")
        record = by_id(run_inbox(DATA, fake))["m09"]
        self.assertEqual(record["draft"], "Hello, your Dishwasher visit for SR-40155 is on Tuesday, 15 December 2026, 10:00 am to 1:00 pm.")

    def test_draft_checker_rejects_what_it_should(self):
        ok = "Your {product} request {ticket} is on {date} in the {slot} window."
        self.assertIsNone(reply.check_model_draft(ok, reply.SCHEDULED))
        rejected = {
            "a number": "Your request {ticket} is on {date} {slot}, call 1800",
            "a weekday": "Your request {ticket} is on Monday. {date} {slot}",
            "a relative day": "Your request {ticket} is tomorrow. {date} {slot}",
            "a missing date": "Your request {ticket} is scheduled in the {slot} window.",
            "an invented placeholder": "Your request {ticket} is on {date} {slot} with {technician}.",
        }
        for label, text in rejected.items():
            with self.subTest(case=label):
                self.assertIsNotNone(reply.check_model_draft(text, reply.SCHEDULED))
        # A ticket with no visit date must not get a date placeholder at all.
        self.assertIsNotNone(reply.check_model_draft("Request {ticket} is on {date}.", reply.AWAITING_PART))


class ModelOutageDoesNotStopTheTool(unittest.TestCase):
    def test_failed_model_calls_fall_back_to_rules_and_then_stop_trying(self):
        import os
        from unittest import mock

        import httpx

        from triage import llm

        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "not-a-real-key"}):
            model = llm.GeminiModel()
        attempts = []

        def always_times_out(system, user, schema):
            attempts.append(user)
            raise httpx.ReadTimeout("simulated timeout")

        model._generate = always_times_out  # no network is touched

        results = run_inbox(DATA, model)

        # The model was tried only until it was switched off, not once per email.
        self.assertEqual(len(attempts), llm.MAX_FAILURES_IN_A_ROW)
        # Every email still got the same outcome as the no-key run.
        self.assertEqual({r["id"]: r["action"] for r in results["messages"]}, WholeInbox.EXPECTED)
        self.assertTrue(any("switched off" in note for note in results["summary"]["model_call_failures"]))


class WholeInbox(unittest.TestCase):
    EXPECTED = {
        "m01": policy.NEEDS_HUMAN, "m02": policy.NEEDS_HUMAN, "m03": policy.ESCALATE,
        "m04": policy.HOLDING_REPLY, "m05": policy.DRAFT_REPLY, "m06": policy.NEEDS_HUMAN,
        "m07": policy.NEEDS_HUMAN, "m08": policy.NEEDS_HUMAN, "m09": policy.DRAFT_REPLY,
        "m10": policy.HOLDING_REPLY, "m11": policy.ESCALATE, "m12": policy.DRAFT_REPLY,
        "m13": policy.NEEDS_HUMAN, "m14": policy.ASK_CUSTOMER, "m15": policy.NEEDS_HUMAN,
        "m16": policy.NO_REPLY, "m17": policy.DRAFT_REPLY, "m18": policy.NEEDS_HUMAN,
        "m19": policy.DRAFT_REPLY, "m20": policy.ESCALATE, "m21": policy.NEEDS_HUMAN,
        "m22": policy.DRAFT_REPLY, "m23": policy.NEEDS_HUMAN, "m24": policy.DRAFT_REPLY,
    }

    @classmethod
    def setUpClass(cls):
        cls.results = run_inbox(DATA, RulesModel())
        cls.records = by_id(cls.results)

    def test_every_email_gets_exactly_one_expected_outcome(self):
        self.assertEqual(len(self.results["messages"]), 24)
        self.assertEqual({k: v["action"] for k, v in self.records.items()}, self.EXPECTED)

    def test_a_date_appears_only_for_a_scheduled_exact_match(self):
        tickets = {t["ticket"]: t for t in DATA["open_tickets_export"]["tickets"]}
        for record in self.results["messages"]:
            draft = record["draft"] or ""
            if "December" not in draft:
                continue
            with self.subTest(message=record["id"]):
                ticket = tickets[record["ticket_ref"]]
                self.assertEqual(ticket["status"], "scheduled")
                self.assertIn(reply.format_date(ticket["visit_date"]), draft)
                self.assertIn(reply.format_slot(ticket["slot"]), draft)
                self.assertEqual(draft.count("December"), 1)

    def test_only_reply_actions_carry_a_draft(self):
        may_reply = {policy.DRAFT_REPLY, policy.HOLDING_REPLY, policy.ASK_CUSTOMER}
        for record in self.results["messages"]:
            if record["draft"]:
                self.assertIn(record["action"], may_reply, record["id"])

    def test_repeat_emails_about_one_ticket_get_one_reply(self):
        self.assertEqual(self.records["m15"]["thread"], ["m01", "m07", "m15"])
        self.assertEqual(self.records["m15"]["priority"], "urgent")
        self.assertIsNone(self.records["m12"]["draft"])
        self.assertEqual(self.records["m12"]["reply_on"], "m22")
        self.assertIsNotNone(self.records["m22"]["draft"])

    def test_hinglish_customers_get_a_hinglish_reply(self):
        for message_id in ("m04", "m24"):
            self.assertIn("Namaste", self.records[message_id]["draft"], message_id)


if __name__ == "__main__":
    unittest.main()
