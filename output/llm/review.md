# Support inbox review queue

24 emails triaged. Mode: gemini-3.5-flash-lite. Ticket data is a snapshot taken at 07:00 on 11 December 2026.

**Nothing is sent. Every draft waits for a person to approve it.**

| Outcome | Emails | IDs |
|---|---|---|
| Escalations | 4 | m03, m11, m15, m20 |
| Needs a person | 9 | m01, m02, m06, m07, m08, m13, m18, m21, m23 |
| Drafts to approve: visit date found | 7 | m05, m09, m12, m17, m19, m22, m24 |
| Drafts to approve: no date yet | 2 | m04, m10 |
| Drafts to approve: ticket number unclear | 1 | m14 |
| No reply | 1 | m16 |

## Escalations

A person must handle these first. No reply is drafted.

### m03: washing machine leaking AGAIN

- **Priority:** urgent
- **Queue:** customer_care_lead
- **Why:** Customer mentions legal or regulatory action (matched "consumer forum"). Ticket SR-39877 shows as closed in the export.
- **Ticket:** SR-39877 (closed, 2026-12-04 10:00-13:00)
- **Category:** legal_threat, from guard rule, model not asked
- **Redacted:** phone

> This is the third visit. Third. The technician replaced the same pipe twice and it is leaking again. If this is not fixed this week I am going to the consumer forum. SR-39877. Call me on [PHONE REDACTED].

### m11: Burning smell from the microwave

- **Priority:** urgent
- **Queue:** safety
- **Why:** Possible safety hazard (matched "burning").
- **Ticket:** none
- **Category:** safety, from guard rule, model not asked

> The microwave started smelling of burning plastic while heating milk and the display went off. I have unplugged it. Is it safe to use? Do I need a technician? Model KMW-25, bought in October.

### m15: Re: Re: Where is my technician?

- **Priority:** urgent
- **Queue:** customer_care_lead
- **Why:** Classifier flagged a complaint. Customer has written 3 times about SR-40112.
- **Ticket:** SR-40112 (scheduled, 2026-12-11 10:00-13:00)
- **Category:** complaint, from gemini-3.5-flash-lite
- **Same ticket as:** m01, m07

> Third mail. SR-40112. I took the day off for this. Very disappointed.

### m20: Wrong technician behaviour

- **Priority:** high
- **Queue:** customer_care_lead
- **Why:** Complaint about staff behaviour or a request for cash (matched "rude"). Ticket SR-40093 shows as closed in the export.
- **Ticket:** SR-40093 (closed, 2026-12-10 10:00-13:00)
- **Category:** staff_conduct, from guard rule, model not asked

> The technician who came yesterday for SR-40093 was rude to my mother and asked for ₹500 extra in cash 'for parts'. Is this your policy?

## Needs a person

The tool cannot answer these from the data it has. No reply is drafted.

### m01: Where is my technician?

- **Priority:** urgent
- **Queue:** dispatch
- **Why:** Visit for SR-40112 is on the day the customer wrote. A ticket export from 07:00 on 11 December 2026 cannot say where the technician is. Customer has written 3 times about SR-40112. The latest email in this thread (m15) was escalated to customer_care_lead.
- **Ticket:** SR-40112 (scheduled, 2026-12-11 10:00-13:00)
- **Category:** status_query, from gemini-3.5-flash-lite
- **Same ticket as:** m07, m15

> My AC service was booked for today between 10 and 1. Nobody has called. Ticket SR-40112. Please tell me when he will come.

### m07: Re: Where is my technician?

- **Priority:** urgent
- **Queue:** dispatch
- **Why:** Visit for SR-40112 is on the day the customer wrote. A ticket export from 07:00 on 11 December 2026 cannot say where the technician is. Customer has written 3 times about SR-40112. The latest email in this thread (m15) was escalated to customer_care_lead.
- **Ticket:** SR-40112 (scheduled, 2026-12-11 10:00-13:00)
- **Category:** status_query, from gemini-3.5-flash-lite
- **Same ticket as:** m01, m15

> Following up on my earlier mail. Still nobody. SR-40112. It is 9:40 now.

### m02: Refund

- **Priority:** normal
- **Queue:** refunds
- **Why:** Refund question for order KH-77821. The tool has no order or refund data.
- **Ticket:** KH-77821
- **Category:** refund, from gemini-3.5-flash-lite

> I returned the mixer grinder on 2 December, courier picked it up. Still no refund. Order KH-77821.

### m08: Warranty claim documents

- **Priority:** normal
- **Queue:** warranty
- **Why:** Identity document details in the email (redacted here); handle in the secure channel (matched "aadhaar").
- **Ticket:** SR-40141 (awaiting_documents)
- **Category:** sensitive_documents, from guard rule, model not asked
- **Redacted:** aadhaar

> Attaching my Aadhaar for the warranty claim as your technician asked. Aadhaar no [AADHAAR REDACTED]. Ticket SR-40141. Invoice also attached.

### m13: Cancel my service request

- **Priority:** normal
- **Queue:** dispatch
- **Why:** Asks to cancel SR-40126. That needs a change in the field-service system, not a reply.
- **Ticket:** SR-40126 (scheduled, 2026-12-12 14:00-17:00)
- **Category:** cancellation, from gemini-3.5-flash-lite

> Please cancel SR-40126, I got it fixed locally.

### m18: Refund status KH-77960

- **Priority:** normal
- **Queue:** refunds
- **Why:** Refund question for order KH-77960. The tool has no order or refund data.
- **Ticket:** KH-77960
- **Category:** refund, from gemini-3.5-flash-lite

> Returned the air fryer last week. When will I get my money back?

### m21: Service date?

- **Priority:** normal
- **Queue:** dispatch
- **Why:** SR-40160 is not in the ticket export (07:00 on 11 December 2026). It may be newer than the export.
- **Ticket:** SR-40160 (not in export)
- **Category:** status_query, from gemini-3.5-flash-lite

> Ticket SR-40160, when is the visit?

### m23: Geyser installation

- **Priority:** normal
- **Queue:** bookings
- **Why:** Wants to book a new service. The tool has no booking process to quote.
- **Ticket:** none
- **Category:** new_booking, from gemini-3.5-flash-lite

> I want to book installation for a new geyser I bought from Amazon. How do I do that?

### m06: Invoice 2291 – payment reminder

- **Priority:** low
- **Queue:** accounts
- **Why:** From a supplier, not a customer. Forward to accounts; no customer reply.
- **Ticket:** none
- **Category:** supplier_or_vendor, from gemini-3.5-flash-lite

> Dear team, this is a reminder that invoice 2291 for compressor spares (Lot 14) is overdue by 21 days. Kindly arrange payment. Regards, Accounts, Sharma Cooling Components Pvt Ltd.

## Drafts to approve: visit date found

Answered from an exact ticket match. Check and send.

### m12: Service request status

- **Priority:** high
- **Queue:** support
- **Why:** Exact match on SR-40099; visit is scheduled on a later date. Customer has written 2 times about SR-40099.
- **Ticket:** SR-40099 (scheduled, 2026-12-12 10:00-13:00)
- **Category:** status_query, from gemini-3.5-flash-lite
- **Same ticket as:** m22

> Can you tell me when SR-40099 is scheduled? I need to take leave from work.

One reply covers this thread; see the draft on m22.

### m22: Status please

- **Priority:** high
- **Queue:** support
- **Why:** Exact match on SR-40099; visit is scheduled on a later date. Customer has written 2 times about SR-40099.
- **Ticket:** SR-40099 (scheduled, 2026-12-12 10:00-13:00)
- **Category:** status_query, from gemini-3.5-flash-lite
- **Same ticket as:** m12

> SR-40099 again. Is it tomorrow or not?

Draft reply (model wording, dates filled by code):

```text
Hello,

According to our latest schedule, your visit for ticket SR-40099 regarding your Refrigerator is scheduled on Saturday, 12 December 2026, during the time slot 10:00 am to 1:00 pm.

Kelvin Home Appliances Support
```

### m05: Status of my service request

- **Priority:** normal
- **Queue:** support
- **Why:** Exact match on SR-40087; visit is scheduled on a later date.
- **Ticket:** SR-40087 (scheduled, 2026-12-12 14:00-17:00)
- **Category:** status_query, from gemini-3.5-flash-lite

> Hi, could you share the status of SR-40087? Thanks.

Draft reply (model wording, dates filled by code):

```text
Hello,

According to our latest schedule, the visit for your Split AC under ticket SR-40087 is scheduled on Saturday, 12 December 2026, from 2:00 pm to 5:00 pm.

Kelvin Home Appliances Support
```

### m09: When will my service happen

- **Priority:** normal
- **Queue:** support
- **Why:** Exact match on SR-40155; visit is scheduled on a later date.
- **Ticket:** SR-40155 (scheduled, 2026-12-15 10:00-13:00)
- **Category:** status_query, from gemini-3.5-flash-lite

> Ticket SR-40155. Please confirm the date.

Draft reply (model wording, dates filled by code):

```text
Hello,

According to our latest schedule for ticket SR-40155, your visit for your Dishwasher is scheduled on Tuesday, 15 December 2026, from 10:00 am to 1:00 pm.

Kelvin Home Appliances Support
```

### m17: Technician visit

- **Priority:** normal
- **Queue:** support
- **Why:** Exact match on SR-40144; visit is scheduled on a later date.
- **Ticket:** SR-40144 (scheduled, 2026-12-12 14:00-17:00)
- **Category:** status_query, from gemini-3.5-flash-lite

> My service SR-40144 - is it confirmed for tomorrow?

Draft reply (model wording, dates filled by code):

```text
Hello,

According to our latest schedule, your visit for Split AC under ticket SR-40144 is scheduled on Saturday, 12 December 2026, from 2:00 pm to 5:00 pm.

Kelvin Home Appliances Support
```

### m19: Status

- **Priority:** normal
- **Queue:** support
- **Why:** Exact match on SR-40118; visit is scheduled on a later date.
- **Ticket:** SR-40118 (scheduled, 2026-12-13 10:00-13:00)
- **Category:** status_query, from gemini-3.5-flash-lite

> Hi, SR-40118, any update?

Draft reply (model wording, dates filled by code):

```text
Hello,

According to our latest schedule for ticket SR-40118 regarding your Water purifier, the visit is scheduled on Sunday, 13 December 2026, from 10:00 am to 1:00 pm.

Kelvin Home Appliances Support
```

### m24: service request

- **Priority:** normal
- **Queue:** support
- **Why:** Exact match on SR-40133; visit is scheduled on a later date.
- **Ticket:** SR-40133 (scheduled, 2026-12-14 14:00-17:00)
- **Category:** status_query, from gemini-3.5-flash-lite

> sr 40133 kab hoga please batao

Draft reply (model wording, dates filled by code):

```text
Namaste,

Aapke service request SR-40133 ke liye Microwave ki visit ke baare mein jaankari yeh hai ki hamari latest schedule ke anusaar, yeh Monday, 14 December 2026 ko 2:00 pm to 5:00 pm ke beech tay ki gayi hai.

Kelvin Home Appliances Support
```

## Drafts to approve: no date yet

Honest holding reply. Dispatch also needs to set a date.

### m04: technician kab aayega

- **Priority:** high
- **Queue:** dispatch
- **Why:** SR-40130 has no technician assigned; no visit date to give.
- **Ticket:** SR-40130 (unassigned)
- **Category:** status_query, from gemini-3.5-flash-lite

> Bhaiya mera fridge repair ka ticket SR-40130 hai, technician kab aayega? Kal se wait kar rahe hain.

Draft reply (model wording, dates filled by code):

```text
Namaste,

Aapka service request SR-40130 register ho gaya hai aur Refrigerator ke liye abhi koi technician assign nahi hua hai. Humne aapka message scheduling team ko bhej diya hai taaki ve jald hi date confirm kar sakein.

Kelvin Home Appliances Support
```

### m10: Status

- **Priority:** normal
- **Queue:** dispatch
- **Why:** SR-40102 is waiting for a part; no visit date to give.
- **Ticket:** SR-40102 (awaiting_part)
- **Category:** status_query, from gemini-3.5-flash-lite

> SR-40102 status please

Draft reply (model wording, dates filled by code):

```text
Dear Customer,

Your service request SR-40102 for your Chimney is currently waiting for a spare part. We have passed your message to our scheduling team so they can confirm a date.

Kelvin Home Appliances Support
```

## Drafts to approve: ticket number unclear

Asks the customer for the full number instead of guessing.

### m14: Status update needed

- **Priority:** normal
- **Queue:** support
- **Why:** "SR-4011" is not a full service request number (five digits needed). Not guessing which ticket it is.
- **Ticket:** SR-4011 (malformed, not matched)
- **Category:** status_query, from gemini-3.5-flash-lite

> SR-4011 status please, booked on Monday.

Draft reply (template):

```text
Hello,

Thank you for contacting Kelvin Home Appliances. We could not find a service request matching the number in your email (SR-4011). Service request numbers have the letters SR followed by five digits.

Could you please check your booking confirmation and reply with the full number? We will then share the status.

Regards,
Kelvin Home Appliances Support
```

## No reply

Nothing to send.

### m16: Partnership

- **Priority:** low
- **Queue:** none
- **Why:** Unsolicited sales email.
- **Ticket:** none
- **Category:** sales_pitch, from gemini-3.5-flash-lite

> Hi, we run an AI customer support platform used by 200+ brands. Would love 15 minutes to show you how we can cut your ticket volume by 60%.
