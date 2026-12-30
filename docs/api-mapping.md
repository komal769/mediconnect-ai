# API Mapping

| Agent tool | Backend endpoint | Notes |
|------------|------------------|-------|
| check_slots | POST /check-slots | Date resolved in tool first |
| book_appointment | POST /book-appointment | Only after summary confirmation |
| lookup_appointment | POST /lookup-appointment | No details on mismatch |
| cancel_appointment | POST /cancel-appointment | Reason required |
| reschedule_appointment | POST /reschedule-appointment | Own booking excluded from slot check |
| create_support_ticket | POST /create-ticket | Only after summary confirmation |
| search_hospital_knowledge | local Python tool | Knowledge base in tool, emergency priority |
