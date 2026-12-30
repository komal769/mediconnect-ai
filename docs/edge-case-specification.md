# Edge Cases

- Occupied preferred slot: nearest alternatives, same day first
- Doctor not consulting that weekday: say so, offer working days
- Sunday: OPD closed, emergency 24x7
- Past date or past slot today: rejected with alternatives
- Invalid phone: rejected, valid 10-digit number requested
- Already-cancelled appointment: cannot cancel or reschedule again
- Wrong phone on lookup: no details revealed
- Reschedule to occupied slot: alternatives offered, original kept
- Backend cold start: honest retry message, no false success
- Rapid Preview messages: 429 quota, wait and retry
