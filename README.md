# Support inbox triage: Kelvin Home Appliances

A take-home for a Forward Deployed Engineer role. All data is invented.

The client asked for AI that replies automatically to every support email, live
by Monday. Their sample does not support that: of 24 emails, 7 can be answered
correctly from the data they sent, and 3 must never get an automatic reply.

So this is the first thing I would put in front of their team: a **triage tool**
that answers "when is my technician coming" from the ticket export, and sends
everything else to the right person with a reason. Nothing is sent
automatically. Every reply is a draft that a person approves.

- The note to the client: [CLIENT_NOTE.md](CLIENT_NOTE.md)
- Output with Gemini: [output/llm/review.md](output/llm/review.md) and [output/llm/results.json](output/llm/results.json)
- Output with no model: run `python run.py`, which writes `output/review.md` and `output/results.json`

## Run it

Needs Python 3.10 or newer.

```
pip install -r requirements.txt
python run.py
python -m unittest
```

`python run.py` needs no API key. It uses keyword rules and fixed reply
templates, so anyone can run it straight after cloning.

To have Gemini read the emails and word the replies, copy `.env.example` to
`.env`, put a Gemini API key in it, then:

```
python run.py --llm
```

The key is read from `.env`, which is in `.gitignore`. No key is in this repository.

## What it does

Each email goes through this flow (built with LangGraph, in [triage/graph.py](triage/graph.py)):

```
redact -> find ticket number -> guards --(guard fired)--> look up ticket -> decide -> (draft)
                                   |                            ^
                                   +----> classify (model) -----+
```

1. **Redact.** Aadhaar and phone numbers are removed first. Nothing after this step, including the model and the output files, sees them.
2. **Find the ticket number.** "SR" plus exactly five digits. `sr 40133` becomes `SR-40133`. `SR-4011` matches nothing.
3. **Guards.** Plain patterns for safety hazards, legal threats, staff misconduct, repeat failures and identity documents. If one fires, the email goes to a person and the model is not asked.
4. **Classify.** What is the email asking, and in which language? Done by Gemini with `--llm`, by keyword rules without.
5. **Look up the ticket.** Exact match in the export, or nothing.
6. **Decide.** Plain code picks one outcome. The classifier can only make the outcome more cautious.
7. **Draft.** The wording is a template with placeholders. Code fills in the date and time window from the export.

Emails about the same ticket are then grouped, so a customer who wrote three times gets one reply and a higher priority.

## Results on the sample

| Outcome | With Gemini | With no model |
|---|---|---|
| Draft with the visit date | 7: m05, m09, m12, m17, m19, m22, m24 | same |
| Draft saying "no date yet", flagged to dispatch | 2: m04, m10 | same |
| Draft asking for the full ticket number | 1: m14 | same |
| Escalated | 4: m03, m11, m15, m20 | 3: m03, m11, m20 |
| Needs a person | 9: m01, m02, m06, m07, m08, m13, m18, m21, m23 | 10: the same, plus m15 |
| No reply (sales pitch) | 1: m16 | same |

m12 and m22 are about the same ticket and share one reply, so there are 9 drafts in total.

The two runs differ on one email. m15 says "Third mail. I took the day off for
this. Very disappointed." The keyword rules read it as a status question.
Gemini read it as a complaint and escalated it. I think Gemini is right, and
it is the kind of email keyword rules miss. Both runs send it to a person.

## Where the model is used, and where it is not

| Job | Done by | Why |
|---|---|---|
| Redact personal data | Code | Must happen before the model sees anything |
| Match the ticket number | Code | A model would helpfully guess; this must be exact |
| Safety, legal and misconduct checks | Code | A miss here is the worst failure |
| Say what the email is asking | Model | Free text in mixed English and Hindi breaks keyword rules |
| Word the reply | Model | Natural tone in the customer's language |
| Put the date into the reply | Code | The date must come from the ticket system |
| Pick the outcome | Code | So every outcome can be explained and tested |

Three rules hold this together:

- **The model never writes a date.** It writes `{date}` and `{slot}`. A draft containing any digit, weekday, month or word like "tomorrow" is discarded and the fixed template is used.
- **The model cannot unlock a reply.** Guards run first, and an unsure model sends the email to a person.
- **A model outage does not stop the tool.** A failed call falls back to the rules. After three failures in a row the model is switched off for the rest of the run.

Model: `gemini-3.5-flash-lite` through Google's `google-genai` SDK, with
structured output so the answer always has the same shape. Set `TRIAGE_MODEL`
to use another Gemini model.

## Tests

`python -m unittest` runs 17 tests with no API key. A fake model stands in for
Gemini, and the fake is deliberately wrong, to prove the code around the model
holds. The tests cover the things I would least want to get wrong:

- `SR-4011` matches no ticket, and its reply contains no date and no guessed ticket.
- The burning-smell, consumer-forum and cash-demand emails never get a reply, even when the model calls them simple status questions.
- The Aadhaar and phone numbers never reach the model or the output files.
- A model draft with a wrong date is thrown away and replaced by the template.
- When every model call times out, all 24 emails still get the right outcome.
- All 24 emails get the expected outcome, and a date appears only for an exact match on a scheduled ticket.

## What I checked, and what I did not

Checked:

- Both modes run end to end on all 24 emails.
- The no-model outcome for each email matches what I worked out by hand before building.
- The Gemini run made 29 calls with no failures. I read all eight replies it wrote. All passed the checks, and the six that give a visit date give the correct date and time window.
- An earlier Gemini run hit a rate limit on one call. That email fell back to the rules and still went to a person.
- No Aadhaar or phone number appears in either output.

Not checked, or known to be weak:

- **The model's wording is only checked for dates and numbers.** In one draft (m04) Gemini wrote that the scheduling team will confirm a date "soon" (`jald hi`). We were never told that. This is why every draft needs a person for now.
- **Model results can change between runs.** The committed output is one run.
- **The first default model I chose timed out.** `gemini-3.8-flash` did not answer within 60 seconds on my key, so I switched to a model that did and added a 30-second timeout. I have not compared models for quality.
- The keyword rules were written while looking at these 24 emails. They will be less accurate on new ones.

## What I noticed in the data

- The ticket export was taken at 07:00, before every email arrived. It cannot answer "where is my technician right now".
- SR-39877 is marked closed, while the customer reports a third leak.
- The sample has no sender address, so the tool cannot check that the person asking owns the ticket.
- The brief says "last Thursday's inbox", but 11 December 2026 is a Friday.

## Running this on 1,800 emails a week

Not built; this is the plan.

- **Ticket data.** Replace the morning export with a live lookup in the field-service system. This matters more than anything about the model.
- **Volume.** 1,800 a week is about 260 a day. One process handling emails as they arrive is enough. A free-tier key is too rate-limited for this; it needs a paid plan.
- **Cost.** Measured on the sample: 29 model calls for 24 emails, using 12,798 input and 1,571 output tokens. That is about 530 input and 65 output tokens per email, so about 0.96 million input and 0.12 million output tokens a week. For a small model that is a small bill; multiply by Google's current prices, which I have not checked. The real cost is the team's review time.
- **Customer data.** Real customer email should go through a paid plan with data terms the client has agreed to, not a free-tier key.
- **Review and trust.** The team approves or edits each draft. Log every edit. Report the edit rate per category each week. Turn on automatic sending one category at a time, starting with visit-date replies, only when drafts are going out unedited.

## One thing I would change

I can only judge this on 24 emails, and I wrote the rules while looking at
them. Before any automatic sending I would collect about 200 real emails,
have the team label them, and measure how often the classifier is right in
each category. Without that, "it works" only means "it works on the sample".

## How this was built

Built with Claude Code, from a written plan ([plan.md](plan.md)). The plan
changed as I went: from "no model" to "model for classification and wording
only", then to Gemini as the model, because that was the API key I had.
