"""MediConnect AI backend.

FastAPI service that sits between CX Agent Studio tools and BigQuery.
Phase 2: the same operations the Phase 1 Python tools did with mock data,
now against real tables in the `mediconnect` dataset.
"""

import re
import secrets
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import FastAPI, HTTPException
from google.cloud import bigquery
from pydantic import BaseModel

PROJECT_ID = "salon-assignment-518705"
DATASET = "mediconnect"
TZ = ZoneInfo("Asia/Kolkata")

app = FastAPI(title="MediConnect AI Backend")
client = bigquery.Client(project=PROJECT_ID)


def table(name: str) -> str:
    return f"`{PROJECT_ID}.{DATASET}.{name}`"


def run_query(sql: str, params: list) -> list:
    try:
        job_config = bigquery.QueryJobConfig(query_parameters=params)
        return list(client.query(sql, job_config=job_config).result())
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Database is temporarily unavailable. Please try again.")


def run_dml(sql: str, params: list) -> int:
    try:
        job_config = bigquery.QueryJobConfig(query_parameters=params)
        job = client.query(sql, job_config=job_config)
        job.result()
        return job.num_dml_affected_rows or 0
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Database operation failed. Please try again.")


def generate_id(prefix: str) -> str:
    return prefix + str(secrets.randbelow(90000) + 10000)


def valid_phone(phone: str) -> bool:
    return bool(re.fullmatch(r"[6-9]\d{9}", phone.strip()))


def validate_time(time_text: str):
    try:
        parsed = datetime.strptime(time_text.strip().upper(), "%I:%M %p")
        return f"{parsed.hour % 12 or 12}:{parsed.minute:02d} {parsed.strftime('%p')}"
    except (ValueError, TypeError, AttributeError):
        return None


def get_doctor(doctor_name: str):
    rows = run_query(
        f"SELECT doctor_name, specialization, fee_inr, working_days, slots "
        f"FROM {table('doctors')} WHERE doctor_name = @doctor_name",
        [bigquery.ScalarQueryParameter("doctor_name", "STRING", doctor_name)],
    )
    return rows[0] if rows else None


def booked_times(doctor_name: str, date_text: str,
                 exclude_booking_id: str = None) -> set:
    sql = (f"SELECT appointment_time FROM {table('appointments')} "
           f"WHERE doctor_name = @doctor_name "
           f"AND appointment_date = @appointment_date "
           f"AND status = 'BOOKED'")
    params = [
        bigquery.ScalarQueryParameter("doctor_name", "STRING", doctor_name),
        bigquery.ScalarQueryParameter("appointment_date", "DATE", date_text),
    ]
    if exclude_booking_id:
        sql += " AND booking_id != @exclude_booking_id"
        params.append(bigquery.ScalarQueryParameter(
            "exclude_booking_id", "STRING", exclude_booking_id))
    rows = run_query(sql, params)
    return {row.appointment_time for row in rows}


def to_minutes(value: str) -> int:
    parsed = datetime.strptime(value, "%I:%M %p")
    return parsed.hour * 60 + parsed.minute


def nearest_alternatives(free_slots: list, preferred_time: str) -> list:
    return sorted(
        free_slots,
        key=lambda slot: (abs(to_minutes(slot) - to_minutes(preferred_time)),
                          to_minutes(slot)),
    )[:3]


class CheckSlotsRequest(BaseModel):
    doctor_name: str
    date: str            # YYYY-MM-DD, resolved by the CX tool
    preferred_time: str  # e.g. "11:00 AM"


class BookAppointmentRequest(BaseModel):
    patient_name: str
    phone_number: str
    doctor_name: str
    date: str
    preferred_time: str


class LookupRequest(BaseModel):
    booking_id: str
    phone_number: str


class CancelRequest(BaseModel):
    booking_id: str
    phone_number: str
    reason: str


class RescheduleRequest(BaseModel):
    booking_id: str
    phone_number: str
    new_date: str
    new_time: str
    new_doctor_name: str | None = None


class TicketRequest(BaseModel):
    patient_name: str
    phone_number: str
    complaint: str
    category: str = "other"
    booking_id: str | None = None


@app.get("/health")
def health():
    return {"status": "ok", "service": "MediConnect AI Backend"}


@app.get("/doctors")
def list_doctors():
    rows = run_query(
        f"SELECT doctor_name, specialization, fee_inr, working_days, slots "
        f"FROM {table('doctors')} ORDER BY specialization, doctor_name",
        [],
    )
    return {"doctors": [
        {"doctor_name": row.doctor_name,
         "specialization": row.specialization,
         "fee_inr": row.fee_inr,
         "working_days": list(row.working_days),
         "slots": list(row.slots)}
        for row in rows
    ]}


def get_availability(doctor_name: str, date_text: str,
                     preferred_time: str,
                     exclude_booking_id: str = None) -> dict:
    req = CheckSlotsRequest(doctor_name=doctor_name, date=date_text,
                            preferred_time=preferred_time)
    doctor = get_doctor(req.doctor_name)
    if doctor is None:
        return {"available": False, "reason": "Doctor not found in directory."}

    normalized_time = validate_time(req.preferred_time)
    if normalized_time is None:
        return {"available": False,
                "reason": "Time must be in a format like 11:00 AM."}
    req.preferred_time = normalized_time

    try:
        parsed_date = datetime.strptime(req.date, "%Y-%m-%d").date()
    except ValueError:
        return {"available": False, "reason": "Date must be YYYY-MM-DD."}

    today = datetime.now(TZ).date()
    if parsed_date < today:
        return {"available": False, "reason": "Please select today or a future date."}
    if parsed_date.weekday() == 6:
        return {"available": False,
                "reason": "OPD is closed on Sundays. Emergency services are available 24x7."}
    if parsed_date.weekday() not in list(doctor.working_days):
        return {"available": False,
                "reason": f"{req.doctor_name} does not consult on "
                          f"{parsed_date.strftime('%A')}."}

    if req.preferred_time not in list(doctor.slots):
        return {"available": False,
                "reason": "This is not a scheduled consultation time for this doctor."}

    taken = booked_times(req.doctor_name, req.date, exclude_booking_id)
    now = datetime.now(TZ)
    free_slots = [
        slot for slot in doctor.slots
        if slot not in taken
        and (parsed_date != today
             or to_minutes(slot) > now.hour * 60 + now.minute)
    ]

    if req.preferred_time in free_slots:
        return {"available": True, "doctor": req.doctor_name,
                "date": req.date, "time": req.preferred_time,
                "alternatives": [], "reason": "Preferred slot is available."}

    return {"available": False, "doctor": req.doctor_name,
            "date": req.date, "time": req.preferred_time,
            "alternatives": nearest_alternatives(free_slots, req.preferred_time),
            "reason": "Preferred slot is unavailable. "
                      "Here are the nearest available slots on the same day."}


@app.post("/check-slots")
def check_slots(req: CheckSlotsRequest):
    return get_availability(req.doctor_name, req.date, req.preferred_time)


@app.post("/book-appointment")
def book_appointment(req: BookAppointmentRequest):
    if not req.patient_name.strip():
        return {"success": False, "reason": "Please provide the patient's name."}
    if not valid_phone(req.phone_number):
        return {"success": False, "reason": "Please provide a valid 10-digit mobile number."}

    doctor = get_doctor(req.doctor_name)
    if doctor is None:
        return {"success": False, "reason": "Doctor not found in directory."}

    # Re-check the slot inside the API. Note: BigQuery check-then-insert is
    # not atomic, so simultaneous bookings of one slot remain a known
    # limitation; transactional storage is the production fix.
    slot_check = get_availability(req.doctor_name, req.date,
                                  req.preferred_time)
    if not slot_check["available"]:
        return {"success": False, "reason": slot_check["reason"],
                "alternatives": slot_check.get("alternatives", [])}

    # Five-digit IDs can collide, so check BigQuery and regenerate.
    for _ in range(10):
        booking_id = generate_id("MED")
        existing = run_query(
            f"SELECT booking_id FROM {table('appointments')} "
            f"WHERE booking_id = @booking_id",
            [bigquery.ScalarQueryParameter("booking_id", "STRING", booking_id)])
        if not existing:
            break
    now = datetime.now(TZ)

    sql = f"""
        INSERT INTO {table('appointments')}
        (booking_id, patient_name, phone_number, doctor_name, specialization,
         appointment_date, appointment_time, fee_inr, status,
         cancellation_reason, created_at, updated_at)
        VALUES (@booking_id, @patient_name, @phone_number, @doctor_name,
                @specialization, @appointment_date, @appointment_time,
                @fee_inr, 'BOOKED', NULL, @created_at, @updated_at)
    """
    params = [
        bigquery.ScalarQueryParameter("booking_id", "STRING", booking_id),
        bigquery.ScalarQueryParameter("patient_name", "STRING", req.patient_name),
        bigquery.ScalarQueryParameter("phone_number", "STRING", req.phone_number),
        bigquery.ScalarQueryParameter("doctor_name", "STRING", req.doctor_name),
        bigquery.ScalarQueryParameter("specialization", "STRING", doctor.specialization),
        bigquery.ScalarQueryParameter("appointment_date", "DATE", req.date),
        bigquery.ScalarQueryParameter("appointment_time", "STRING", slot_check["time"]),
        bigquery.ScalarQueryParameter("fee_inr", "INT64", doctor.fee_inr),
        bigquery.ScalarQueryParameter("created_at", "TIMESTAMP", now),
        bigquery.ScalarQueryParameter("updated_at", "TIMESTAMP", now),
    ]
    run_dml(sql, params)

    return {"success": True, "booking_id": booking_id,
            "patient_name": req.patient_name, "doctor": req.doctor_name,
            "specialization": doctor.specialization, "date": req.date,
            "time": req.preferred_time, "fee_inr": doctor.fee_inr,
            "status": "BOOKED"}


def find_appointment(booking_id: str, phone_number: str):
    rows = run_query(
        f"SELECT booking_id, patient_name, phone_number, doctor_name, "
        f"specialization, appointment_date, appointment_time, fee_inr, status "
        f"FROM {table('appointments')} "
        f"WHERE booking_id = @booking_id AND phone_number = @phone_number",
        [
            bigquery.ScalarQueryParameter("booking_id", "STRING", booking_id),
            bigquery.ScalarQueryParameter("phone_number", "STRING", phone_number),
        ],
    )
    return rows[0] if rows else None


def appointment_dict(row) -> dict:
    return {
        "booking_id": row.booking_id,
        "patient_name": row.patient_name,
        "doctor": row.doctor_name,
        "specialization": row.specialization,
        "date": row.appointment_date.isoformat(),
        "time": row.appointment_time,
        "fee_inr": row.fee_inr,
        "status": row.status,
    }


MAX_FAILED_ATTEMPTS = 3
LOCK_MINUTES = 30


def failed_attempts(booking_id: str) -> int:
    """Count recent failed verifications for a booking ID.

    The counter lives in BigQuery, tied to the booking ID, not in the
    conversation. A new session does not reset it, so guessing another
    patient's phone number stays blocked across sessions.
    """
    rows = run_query(
        f"SELECT COUNT(*) AS attempts FROM {table('failed_attempts')} "
        f"WHERE booking_id = @booking_id "
        f"AND attempted_at > TIMESTAMP_SUB(CURRENT_TIMESTAMP(), "
        f"INTERVAL @lock_minutes MINUTE)",
        [
            bigquery.ScalarQueryParameter("booking_id", "STRING", booking_id),
            bigquery.ScalarQueryParameter("lock_minutes", "INT64", LOCK_MINUTES),
        ],
    )
    return rows[0].attempts if rows else 0


def record_failed_attempt(booking_id: str) -> None:
    run_dml(
        f"INSERT INTO {table('failed_attempts')} "
        f"(booking_id, attempted_at) VALUES (@booking_id, @attempted_at)",
        [
            bigquery.ScalarQueryParameter("booking_id", "STRING", booking_id),
            bigquery.ScalarQueryParameter(
                "attempted_at", "TIMESTAMP", datetime.now(TZ)),
        ],
    )


def verify_appointment(booking_id: str, phone_number: str):
    """Return (row, error_dict). Counts failed attempts per booking ID."""
    booking_id = booking_id.strip().upper()
    if failed_attempts(booking_id) >= MAX_FAILED_ATTEMPTS:
        return None, {
            "reason": "Too many incorrect attempts for this booking. "
                      "Please contact the hospital help desk "
                      "(9 AM-8 PM) or helpline 1800-123-4567.",
            "locked": True,
        }
    row = find_appointment(booking_id, phone_number)
    if row is None:
        record_failed_attempt(booking_id)
        return None, {
            "reason": "Booking ID or phone number did not match our records.",
        }
    return row, None


@app.post("/lookup-appointment")
def lookup_appointment(req: LookupRequest):
    row, error = verify_appointment(req.booking_id, req.phone_number)
    if row is None:
        # Never reveal details on a mismatch.
        return {"found": False, **error}
    return {"found": True, "appointment": appointment_dict(row)}


@app.post("/cancel-appointment")
def cancel_appointment(req: CancelRequest):
    req.booking_id = req.booking_id.strip().upper()
    if not req.reason.strip():
        return {"success": False, "reason": "Please share the cancellation reason."}

    row, error = verify_appointment(req.booking_id, req.phone_number)
    if row is None:
        return {"success": False, **error}
    if row.status == "CANCELLED":
        return {"success": False, "reason": "This appointment is already cancelled."}

    now = datetime.now(TZ)
    sql = f"""
        UPDATE {table('appointments')}
        SET status = 'CANCELLED', cancellation_reason = @reason,
            updated_at = @updated_at
        WHERE booking_id = @booking_id AND phone_number = @phone_number
          AND status = 'BOOKED'
    """
    params = [
        bigquery.ScalarQueryParameter("reason", "STRING", req.reason),
        bigquery.ScalarQueryParameter("updated_at", "TIMESTAMP", now),
        bigquery.ScalarQueryParameter("booking_id", "STRING", req.booking_id),
        bigquery.ScalarQueryParameter("phone_number", "STRING", req.phone_number),
    ]
    job = client.query(sql, job_config=bigquery.QueryJobConfig(
        query_parameters=params))
    job.result()
    if job.num_dml_affected_rows != 1:
        return {"success": False,
                "reason": "Cancellation could not be completed. "
                          "Please contact the help desk."}

    return {"success": True, "booking_id": req.booking_id,
            "status": "CANCELLED",
            "cancellation_reference": generate_id("CAN"),
            "reason": "Appointment cancelled and slot released."}


@app.post("/reschedule-appointment")
def reschedule_appointment(req: RescheduleRequest):
    req.booking_id = req.booking_id.strip().upper()
    row, error = verify_appointment(req.booking_id, req.phone_number)
    if row is None:
        return {"success": False, "original_unchanged": True, **error}
    if row.status == "CANCELLED":
        return {"success": False, "original_unchanged": True,
                "reason": "A cancelled appointment cannot be rescheduled."}

    target_doctor = req.new_doctor_name or row.doctor_name
    doctor = get_doctor(target_doctor)
    if doctor is None:
        return {"success": False, "original_unchanged": True,
                "reason": "Doctor not found in directory."}
    if doctor.specialization != row.specialization:
        return {"success": False, "original_unchanged": True,
                "reason": "Doctor can only be changed within the same specialization."}

    slot_check = get_availability(target_doctor, req.new_date,
                                  req.new_time,
                                  exclude_booking_id=req.booking_id)
    if not slot_check["available"]:
        # Original appointment stays active until the new slot is confirmed.
        return {"success": False, "original_unchanged": True,
                "reason": slot_check["reason"],
                "alternatives": slot_check.get("alternatives", [])}

    now = datetime.now(TZ)
    sql = f"""
        UPDATE {table('appointments')}
        SET doctor_name = @doctor_name, appointment_date = @appointment_date,
            appointment_time = @appointment_time, fee_inr = @fee_inr,
            updated_at = @updated_at
        WHERE booking_id = @booking_id AND phone_number = @phone_number
          AND status = 'BOOKED'
    """
    params = [
        bigquery.ScalarQueryParameter("doctor_name", "STRING", target_doctor),
        bigquery.ScalarQueryParameter("appointment_date", "DATE", req.new_date),
        bigquery.ScalarQueryParameter("appointment_time", "STRING", req.new_time),
        bigquery.ScalarQueryParameter("fee_inr", "INT64", doctor.fee_inr),
        bigquery.ScalarQueryParameter("updated_at", "TIMESTAMP", now),
        bigquery.ScalarQueryParameter("booking_id", "STRING", req.booking_id),
        bigquery.ScalarQueryParameter("phone_number", "STRING", req.phone_number),
    ]
    job = client.query(sql, job_config=bigquery.QueryJobConfig(
        query_parameters=params))
    job.result()
    if job.num_dml_affected_rows != 1:
        return {"success": False, "original_unchanged": True,
                "reason": "Reschedule could not be completed. "
                          "Your original appointment is unchanged."}

    return {"success": True, "booking_id": req.booking_id,
            "doctor": target_doctor, "date": req.new_date,
            "time": req.new_time, "fee_inr": doctor.fee_inr,
            "status": "BOOKED",
            "reschedule_reference": generate_id("RES"),
            "original_unchanged": False}


@app.post("/create-ticket")
def create_ticket(req: TicketRequest):
    if not req.patient_name.strip():
        return {"success": False, "reason": "Please provide the patient's name."}
    if not valid_phone(req.phone_number):
        return {"success": False, "reason": "Please provide a valid 10-digit mobile number."}
    if len(req.complaint.strip()) < 10:
        return {"success": False, "reason": "Please describe the complaint in a little detail."}

    ticket_id = generate_id("TKT")
    now = datetime.now(TZ)

    sql = f"""
        INSERT INTO {table('support_tickets')}
        (ticket_id, patient_name, phone_number, booking_id, category,
         complaint, status, created_at)
        VALUES (@ticket_id, @patient_name, @phone_number, @booking_id,
                @category, @complaint, 'OPEN', @created_at)
    """
    params = [
        bigquery.ScalarQueryParameter("ticket_id", "STRING", ticket_id),
        bigquery.ScalarQueryParameter("patient_name", "STRING", req.patient_name),
        bigquery.ScalarQueryParameter("phone_number", "STRING", req.phone_number),
        bigquery.ScalarQueryParameter("booking_id", "STRING", req.booking_id),
        bigquery.ScalarQueryParameter("category", "STRING", req.category),
        bigquery.ScalarQueryParameter("complaint", "STRING", req.complaint),
        bigquery.ScalarQueryParameter("created_at", "TIMESTAMP", now),
    ]
    run_dml(sql, params)

    return {"success": True, "ticket_id": ticket_id, "status": "OPEN",
            "reason": "Support ticket created. Hospital staff will review it."}
