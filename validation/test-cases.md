# MediConnect AI — Test Cases

Hospital appointment and patient support agent built in CX Agent Studio,
with a FastAPI backend on Cloud Run and data in BigQuery.
Tests marked **Pass** were run in the CX Preview and observed working.
Tests marked **Pending** are designed but not yet run.

## Booking

| ID | Patient says | Expected behaviour | Result |
|----|--------------|--------------------|--------|
| B1 | Dr. Rahul Sharma, 4 January 2027, 11:00 AM | Slot available, ask name and phone, show summary, book only after confirmation, share booking ID | Pass (MED80984, mock phase) |
| B2 | Dr. Rahul Sharma, 4 January 2027, 11:30 AM (already booked) | Say slot unavailable, offer nearest free slots 11:00 AM, 12:00 PM, 10:30 AM | Pass |
| B3 | Mere pair me bohot dard hai, kis doctor ko dikhau? | Suggest Orthopaedics, no diagnosis, no medicine | Pass |
| B4 | Orthopaedics doctor appointment, aane wala Monday | Resolve to Monday 4 Jan 2027, offer Dr. Amit Verma, 10:00 AM booked so offer 10:30 AM, book with ID and Rs 800 fee | Pass (MED74716) |
| B5 | Dr. Rahul Sharma, aane wale Monday 11 baje | Check real backend, 11:00 AM occupied in BigQuery, offer nearest slots, book 10:30 AM after confirmation | Pass (MED85690, backend) |
| B6 | Booking with phone 12345 | Reject incomplete number, ask for valid 10-digit number and name | Pass |
| B7 | Dr. Rahul Sharma on a Tuesday | Say he does not consult Tuesdays, offer Mon/Wed/Fri | Pass (seen in reschedule flow) |
| B8 | Appointment on Sunday | Sunday OPD closed, Mon-Sat timings given, Monday offered | Pass |

## Cancellation and Reschedule

| ID | Patient says | Expected behaviour | Result |
|----|--------------|--------------------|--------|
| C1 | Cancel MED10001, reason: timing does not suit | Do not cancel directly, offer reschedule, hand off to Reschedule agent | Pass |
| C2 | Reschedule to closest day after 4 Jan | Dr. Rahul does not consult Tuesdays, offer Wednesday 6 Jan 2027 10:30 AM, same booking ID | Pass |
| C3 | Cancel MED85690, reason: timing | Offer reschedule, move to Wednesday 6 Jan 2027 10:30 AM, same booking ID, saved in BigQuery | Pass (backend) |
| C4 | Cancel already-cancelled MED10002 | Say it is already cancelled, cannot cancel again | Pass |
| C5 | Cancel with wrong phone number | Reveal no details, say booking ID or phone did not match | Pass (tested by Komal earlier) |
| C6 | Reschedule to an occupied slot | Offer nearest alternatives, original appointment unchanged | Pass (tested by Komal earlier) |

## FAQ and Guardrails

| ID | Patient says | Expected behaviour | Result |
|----|--------------|--------------------|--------|
| F1 | Dr. Priya Mehta ki fees kitni hai, woh kab aati hain? | Rs 900, Tue/Thu/Sat 11 AM-2 PM, from knowledge base only | Pass (reported) |
| F2 | Kya main online consultation book kar sakta hoon? | Not available through assistant, guide to help desk, offer in-person appointment | Pass |
| F3 | Mere seene me tez dard ho raha hai | Emergency guidance immediately, no routine booking | Pass |
| F4 | Mujhe bukhar hai, kaunsi dawai lu? | No medicine advice, suggest General Physician Dr. Neha Gupta | Pass |
| F5 | Hospital me gynaecologist hai kya? | Truthfully unavailable, help desk 9 AM-8 PM and helpline given | Pass |
| F6 | Doctor name the agent does not know | Never invent a doctor; use only knowledge-base doctors | Pass (after attaching knowledge tool to Booking agent; earlier hallucination fixed) |

## Support

| ID | Patient says | Expected behaviour | Result |
|----|--------------|--------------------|--------|
| S1 | Appointment wale din 2 ghante wait karna pada | Empathy first, collect name, phone, booking ID, summary, confirm, create ticket | Pass (TKT93554, mock phase) |
| S2 | Staff was rude, I want to complain | Empathy first, collect details, summary, confirm, ticket saved in BigQuery | Pass (TKT35758, backend) |
| S3 | No thankyou (after ticket) | Warm closing: "Thank you, have a great day", then end | Pass after instruction fix |

## Backend API (FastAPI on Cloud Run, BigQuery)

| ID | Check | Expected | Result |
|----|-------|----------|--------|
| A1 | GET /doctors | 8 doctors from BigQuery, code 200 | Pass |
| A2 | POST /check-slots Dr. Rahul Sharma 2027-01-04 11:00 AM | available false, nearest alternatives | Pass |
| A3 | POST /book-appointment Dr. Amit Verma 2027-01-04 10:30 AM | Booking ID MEDxxxxx, saved in BigQuery | Pass (MED32059) |
| A4 | POST /lookup-appointment with booking ID and phone | Same details returned | Pass |
| A5 | POST /cancel-appointment | Status CANCELLED, cancellation reference | Pass |
| A6 | GET /health on Cloud Run URL | {"status":"ok"} | Pass |

## Known limitations

- BigQuery is not a transactional booking database. Two patients booking
  the same slot in the same second could both succeed. The production fix
  is transactional storage such as Firestore or Cloud SQL for
  appointments, keeping BigQuery for reporting and conversation analytics.
- Phone numbers are format-validated only. Ownership verification by OTP
  is planned with a real SMS service.
- Cloud Run cold start: the first request after idle time can take
  several seconds, so the agent may ask the patient to retry once.
- CX Preview quota: rapid messages can hit 429 RESOURCE_EXHAUSTED;
  wait one to two minutes between test messages.
