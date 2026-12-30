# Conversational Architecture

Root agent greets, understands the need, keeps context, and routes:
- Booking agent: doctor/specialization/symptom, preferred date and
  time first, slot check, summary, explicit confirmation, booking ID
- Cancellation agent: booking ID + phone verification, reason,
  timing reason offers reschedule, final confirmation
- Reschedule agent: current appointment shown, preferred new
  date/time, slot check, original kept until new slot confirms
- FAQ agent: answers only from hospital knowledge base
- Support agent: empathy first, complaint summary, ticket creation

Language mirrors the patient: Hindi, Hinglish or English.
Feminine voice is kept consistent in Hindi/Hinglish replies.
