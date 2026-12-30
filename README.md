# MediConnect AI — Hospital Appointment & Patient Support Agent

A production-style conversational AI solution for hospital appointment
booking, cancellation, rescheduling, FAQs and patient support, built
with CX Agent Studio, a FastAPI backend on Cloud Run, and BigQuery.

## Supported patient journeys
- Book an appointment by doctor, specialization, or symptom
  (symptom suggests a department only, never a diagnosis)
- Natural dates in Hindi/Hinglish/English: "aane wala Monday", "kal"
- Occupied slot: nearest available alternatives offered
- Cancel by booking ID + registered phone; timing reason offers
  reschedule first instead of cancelling
- Reschedule keeping the same booking ID; original stays active
  until the new slot confirms
- FAQs answered only from the hospital knowledge base
- Complaints create a support ticket with summary confirmation
- Emergency symptoms go straight to emergency guidance

## Solution architecture
Root agent routes to Booking, Cancellation, Reschedule, FAQ and
Support sub-agents. Python tools resolve natural dates, then call the
FastAPI backend (Cloud Run, asia-south1), which reads and writes
BigQuery tables: doctors, appointments, support_tickets,
conversation_logs.

## Tools & APIs
| Endpoint | Purpose |
|----------|---------|
| GET /health | Service health check |
| GET /doctors | Doctor directory from BigQuery |
| POST /check-slots | Slot availability with nearest alternatives |
| POST /book-appointment | Create booking, returns MEDxxxxx ID |
| POST /lookup-appointment | Verify booking ID + phone |
| POST /cancel-appointment | Cancel with reason, slot released |
| POST /reschedule-appointment | Move appointment, same booking ID |
| POST /create-ticket | Support ticket, returns TKTxxxxx ID |

## Testing
See validation/test-cases.md. Functional, guardrail, tool/API and
end-to-end cases, with pass/pending status recorded honestly.

## Known limitations
- BigQuery is not transactional; simultaneous booking of the same
  slot is possible. Production fix: Firestore or Cloud SQL for
  appointments, BigQuery for reporting and analytics.
- Phone format validation only; OTP ownership verification planned.
- Cloud Run cold start can delay the first request after idle time.

## Technologies
CX Agent Studio, Python, FastAPI, Cloud Run, BigQuery, Mermaid, GitHub
