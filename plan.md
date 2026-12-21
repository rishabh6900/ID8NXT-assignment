# Plan: Kelvin Home Appliances support inbox take-home

Time budget: about 60 minutes.

**Status: built.** See [README.md](README.md) for how to run it and what was
checked. Two things changed from this plan while building, both marked below:
the model is Gemini, called through Google's own SDK and not a LangChain
wrapper, and the model is switched on with `python run.py --llm`.

## 1. The decision

The client asked for AI that replies automatically to every email, live by Monday.
The data does not support that. Only 7 of the 24 sample emails can be answered
safely from what they sent.

So the first thing to put in front of their team is a **triage tool**:

- It drafts replies for "when is my technician coming" emails (14 of 24 are this kind).
- It sends everything else to a person, with a reason.
- Nothing is sent to a customer automatically in week one. The team approves drafts.

Note: the brief says "Use Codex to build it". Build it in Codex, or say clearly
in the README which tool was used.

## 2. What the data shows

| Group | Messages | What the tool does |
|---|---|---|
| Status question, ticket has a date | m05, m09, m12, m17, m19, m22, m24 | Draft a reply with date and slot |
| Ticket found, but no date | m04 (unassigned), m10 (awaiting part) | Draft an honest holding reply, flag to dispatch |
| Same ticket chased three times | m01, m07, m15 (SR-40112) | Group as one thread, mark urgent, one reply |
| Ticket cannot be matched | m14 (`SR-4011`), m21 (SR-40160 not in export) | Never guess; ask the customer to confirm |
| Must go to a person | m03, m11, m20 | Escalate, no automatic reply |
| Needs data or an action we do not have | m02, m18, m13, m23 | Send to the right team |
| Sensitive | m08 (Aadhaar number in body) | Redact, send to warranty team |
| Not a customer | m06 (supplier invoice), m16 (sales pitch) | Send to accounts / no reply |

Total: 7 + 2 + 3 + 2 + 3 + 4 + 1 + 2 = 24.

### Expected outcome per message

| ID | Ticket | Category | Action | Why |
|---|---|---|---|---|
| m01 | SR-40112 | status | escalate (thread) | Visit is today, customer has no call yet |
| m02 | KH-77821 | refund | human | No order or refund data |
| m03 | SR-39877 | complaint | escalate | Third failed repair, legal threat, ticket shows closed |
| m04 | SR-40130 | status | holding draft | Ticket unassigned, no date; reply in Hinglish |
| m05 | SR-40087 | status | draft | Scheduled 12 Dec, 14:00-17:00 |
| m06 | none | supplier | route to accounts | Invoice reminder, not a customer |
| m07 | SR-40112 | status | escalate (thread) | Second chase of m01 |
| m08 | SR-40141 | documents | human, redacted | Aadhaar number in body |
| m09 | SR-40155 | status | draft | Scheduled 15 Dec, 10:00-13:00 |
| m10 | SR-40102 | status | holding draft | Awaiting part, no date |
| m11 | none | safety | escalate, urgent | Burning smell; never auto-reply |
| m12 | SR-40099 | status | draft | Scheduled 12 Dec, 10:00-13:00 |
| m13 | SR-40126 | cancel | human | Needs an action in the service system |
| m14 | SR-4011 | status | ask to confirm | Could be SR-40112 or SR-40118; do not guess |
| m15 | SR-40112 | status | escalate (thread) | Third chase of m01 |
| m16 | none | sales pitch | no reply | Not a customer |
| m17 | SR-40144 | status | draft | Scheduled 12 Dec, 14:00-17:00 ("tomorrow" is correct) |
| m18 | KH-77960 | refund | human | No order or refund data |
| m19 | SR-40118 | status | draft | Scheduled 13 Dec, 10:00-13:00 |
| m20 | SR-40093 | complaint | escalate | Technician asked for cash, rude |
| m21 | SR-40160 | status | human | Ticket not in export |
| m22 | SR-40099 | status | draft | Same ticket as m12; answer once |
| m23 | none | new booking | human | No booking process in the data |
| m24 | SR-40133 | status | draft | `sr 40133` normalised; reply in Hinglish |

### Things to raise with the client

- **Stale export.** Taken at 07:00, before every email arrived. A live system needs a live ticket lookup.
- **Closed is not fixed.** SR-39877 is "closed" while the customer reports a third leak.
- **No sender field.** We cannot check that the person asking owns the ticket.
- **Personal data.** m08 has an Aadhaar number, m03 a phone number. "Send it all to the model" is not safe.
- **Day mismatch.** The brief says "last Thursday", but 11 December 2026 is a Friday. Ask as a small question.

## 3. Tech stack

| Part | Choice | Why |
|---|---|---|
| Language | Python 3.10+ | Quick to write, easy to read |
| Flow | LangGraph | The job is a routing graph with a "send to a person" branch |
| Model access | Google `google-genai` SDK, model `gemini-3.5-flash-lite` (changed: was a LangChain wrapper) | Gemini was the API key available; the SDK gives structured output directly with one less dependency |
| Model output | Pydantic schema (structured output) | The model must return a fixed shape, not free text |
| Safety rules | Plain Python (`re`, `datetime`) | Must be exact and testable; never left to the model |
| Tests | `unittest` with a fake model | Tests run with no key and no cost |
| Keys | `.env` file, listed in `.gitignore`; `.env.example` committed | The brief says no secrets in the repository |

### Where the model is used, and where it is not

| Job | Who does it | Why |
|---|---|---|
| Redact Aadhaar and phone numbers | Code | Must happen before the model sees anything |
| Extract and match the ticket ID | Code | Exact match only; a model would "helpfully" guess |
| Safety, legal, misconduct checks | Code first | A miss here is the worst failure |
| Classify what the email is asking | Model | Free text, mixed English and Hindi; rules are brittle |
| Detect the customer's language | Model | Same reason |
| Look up the ticket and pick the date | Code | The date must come from the data |
| Write the reply wording | Model | Natural tone in English or Hinglish |
| Put the date and slot into the reply | Code | The model writes `{date}` and `{slot}`; code fills them in |
| Final decision: draft or person | Code | The model can only make things more cautious, never less |

### Two rules that keep it safe

1. **The model never writes a date.** It writes wording with placeholders. Code
   fills them from the ticket export. A draft with any other date is rejected
   and replaced by the plain template.
2. **The model cannot unlock an auto-reply.** If the code guard says "person",
   the model is not asked. If the model is unsure, the email goes to a person.

### Runs without a key

`python run.py` uses a small rules classifier and fixed templates, so the
reviewer can clone and run it with no key. `python run.py --llm` switches the
model on (changed: the plan had it switch on by itself when a key was set; an
explicit flag avoids surprise cost). The README says which mode produced the
committed output.

## 4. What to build

### Files

```
run.py                 one command: reads the inbox, writes the output
triage/
  redact.py            remove Aadhaar and phone numbers
  tickets.py           strict ticket ID extraction and lookup
  guards.py            safety, legal, misconduct, identity-document rules
  llm.py               Gemini step, schema, rules fallback
  policy.py            the rules that pick the outcome
  reply.py             templates, placeholder filling, model draft checks
  graph.py             the LangGraph flow for one email
  pipeline.py          runs the whole inbox, groups repeat emails
  report.py            writes results.json and review.md
tests/
  test_triage.py
data/client-inbox.json
output/results.json    machine-readable, all 24 messages
output/review.md       readable review queue for the team
requirements.txt
.env.example
.gitignore
README.md
CLIENT_NOTE.md
```

### The graph

```
redact -> extract_ticket -> guard --(guard fired)--> needs_human -> output
                              |
                              v
                          classify (model)
                              |
                         lookup_ticket
                              |
                            decide --(no date / not found / unsure)--> needs_human or holding_reply
                              |
                         draft_reply (model writes wording)
                              |
                         fill_and_validate (code fills date, checks it)
                              |
                            output
```

After the graph runs for each email, a final step groups messages about the
same ticket into one thread (m01, m07, m15 and m12, m22).

### Commands

```
pip install -r requirements.txt
python run.py
python run.py --llm
python -m unittest
```

## 5. Tests

The part least safe to get wrong: telling a customer a wrong date, or
auto-replying to a safety or legal email. All tests use a fake model.

1. `SR-4011` matches no ticket, and its reply contains no date.
2. m03, m11 and m20 never get an automatic reply, **even when the fake model
   says they are simple status questions**.
3. The Aadhaar number is not in the text passed to the model, and not in any
   output file.
4. A draft where the fake model writes a wrong date is rejected and replaced
   by the template.
5. All 24 messages get exactly one outcome, and a date appears only when the
   ticket status is `scheduled`.

## 6. Client note (under one page)

- **What I built.** A tool that answers "when is my technician coming" emails
  and sorts the rest for the team. Output for all 24 messages attached.
- **Push back: "reply to every email".** Safety, legal and misconduct emails
  need a person. Refunds and cancellations need data and actions we do not have.
- **Push back: "send it all to the model".** The inbox contains an Aadhaar
  number. The model sees redacted text only, and never picks a date.
- **Push back: "live by Monday".** Monday: drafts the team approves with one
  click. Automatic sending only after a week of checked results.
- **Next.** Live ticket lookup, refund data, and tracking how often the team
  edits a draft.
- **Questions.** Who handles safety reports today? Can we read the
  field-service system live? Is there a sender address in the real inbox?

## 7. README contents

- How to run (one command) and how to test.
- What it does, in five lines.
- A summary table of the 24 outcomes.
- Which tool built it, which model and provider it uses, and how the key is kept out of the repository.
- That it also runs with no key, and which mode produced the committed output.
- One thing I would change (see below).
- Where I stopped, if time ran out.

## 8. Stretches (only if time is left)

- **Scale and cost.** Assume about 1,000 input and 250 output tokens per
  email. 1,800 emails a week is about 1.8 million input and 0.45 million
  output tokens. On a small model that is well under a dollar a week; on a top
  model it is roughly 15 to 25 dollars a week. Check current prices before
  writing a number in the note. The real cost is the team's review time.
- **Review and trust.** The team approves or edits each draft; every edit is
  logged; report the edit rate weekly; turn on auto-send per category only when
  the edit rate is near zero. LangGraph's pause-for-approval feature is the
  natural way to build this step later.
- **Screen recording.** A short clip of `python run.py` and the review file.

## 9. One thing I would change

I can only judge the model on 24 emails. Before any automatic sending, I would
collect about 200 real emails labelled by the team and measure how often the
classifier is right, per category.

## 10. Time budget

Adding LangGraph and a model makes 60 minutes tight. If time runs short, cut
the model-written wording first and keep the templates.

| Minutes | Work |
|---|---|
| 0-10 | Read the data, confirm this plan |
| 10-25 | Code parts: redact, ticket match, guards, templates |
| 25-40 | Graph and model step with the no-key fallback |
| 40-50 | Tests |
| 50-60 | Client note, README, push to a public repository |
