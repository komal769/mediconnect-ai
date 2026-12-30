-- MediConnect AI - BigQuery schema (Phase 2)
-- Project: salon-assignment-518705 (display name ASSIGNMENT; project ID cannot be renamed)
-- Dataset created 29 Dec 2026 in asia-south1, no billing prompt encountered.
-- Tables created 29 Dec 2026: doctors, appointments (partitioned by appointment_date),
-- support_tickets, conversation_logs. Doctors seeded with 8 doctors; appointments seeded
-- with MED10001 (BOOKED), MED10002 (CANCELLED), MED10003 (BOOKED).

CREATE SCHEMA IF NOT EXISTS `salon-assignment-518705.mediconnect`
OPTIONS(location="asia-south1");

CREATE TABLE IF NOT EXISTS
`salon-assignment-518705.mediconnect.doctors` (
  doctor_name STRING NOT NULL,
  specialization STRING NOT NULL,
  fee_inr INT64 NOT NULL,
  working_days ARRAY<INT64>,
  slots ARRAY<STRING>
);

CREATE TABLE IF NOT EXISTS
`salon-assignment-518705.mediconnect.appointments` (
  booking_id STRING NOT NULL,
  patient_name STRING NOT NULL,
  phone_number STRING NOT NULL,
  doctor_name STRING NOT NULL,
  specialization STRING,
  appointment_date DATE NOT NULL,
  appointment_time STRING NOT NULL,
  fee_inr INT64,
  status STRING NOT NULL,
  cancellation_reason STRING,
  created_at TIMESTAMP NOT NULL,
  updated_at TIMESTAMP NOT NULL
)
PARTITION BY appointment_date;

CREATE TABLE IF NOT EXISTS
`salon-assignment-518705.mediconnect.support_tickets` (
  ticket_id STRING NOT NULL,
  patient_name STRING NOT NULL,
  phone_number STRING NOT NULL,
  booking_id STRING,
  category STRING,
  complaint STRING NOT NULL,
  status STRING NOT NULL,
  created_at TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS
`salon-assignment-518705.mediconnect.conversation_logs` (
  session_id STRING,
  agent_name STRING,
  user_message STRING,
  agent_response STRING,
  tool_called STRING,
  created_at TIMESTAMP NOT NULL
);

-- Seed doctors
INSERT INTO `salon-assignment-518705.mediconnect.doctors`
(doctor_name, specialization, fee_inr, working_days, slots)
VALUES
('Dr. Rahul Sharma', 'ENT', 700, [0,2,4],
 ['10:00 AM','10:30 AM','11:00 AM','11:30 AM','12:00 PM','12:30 PM']),
('Dr. Priya Mehta', 'ENT', 900, [1,3,5],
 ['11:00 AM','11:30 AM','12:00 PM','12:30 PM','1:00 PM','1:30 PM']),
('Dr. Amit Verma', 'Orthopaedics', 800, [0,1,2,3,4,5],
 ['10:00 AM','10:30 AM','11:00 AM','11:30 AM']),
('Dr. Sana Khan', 'Orthopaedics', 750, [0,2,4],
 ['4:00 PM','4:30 PM','5:00 PM','5:30 PM']),
('Dr. Vikram Singh', 'Cardiology', 1000, [1,3],
 ['10:00 AM','10:30 AM','11:00 AM','11:30 AM','12:00 PM','12:30 PM']),
('Dr. Neha Gupta', 'General Medicine', 500, [0,1,2,3,4,5],
 ['9:00 AM','9:30 AM','10:00 AM','10:30 AM','11:00 AM','11:30 AM',
  '12:00 PM','12:30 PM','5:00 PM','5:30 PM','6:00 PM','6:30 PM',
  '7:00 PM','7:30 PM']),
('Dr. Rohit Malhotra', 'Dermatology', 650, [0,2,5],
 ['12:00 PM','12:30 PM','1:00 PM','1:30 PM','2:00 PM','2:30 PM']),
('Dr. Kavita Rao', 'Paediatrics', 600, [0,1,2,3,4,5],
 ['10:00 AM','10:30 AM','11:00 AM','11:30 AM','12:00 PM','12:30 PM',
  '1:00 PM','1:30 PM']);

-- Seed test appointments
INSERT INTO `salon-assignment-518705.mediconnect.appointments`
(booking_id, patient_name, phone_number, doctor_name, specialization,
 appointment_date, appointment_time, fee_inr, status,
 cancellation_reason, created_at, updated_at)
VALUES
('MED10001', 'Aarav Sharma', '9876543210', 'Dr. Rahul Sharma', 'ENT',
 DATE '2027-01-04', '11:00 AM', 700, 'BOOKED',
 NULL, CURRENT_TIMESTAMP(), CURRENT_TIMESTAMP()),
('MED10002', 'Meena Joshi', '9812345678', 'Dr. Neha Gupta', 'General Medicine',
 DATE '2027-01-04', '10:00 AM', 500, 'CANCELLED',
 'Personal work', CURRENT_TIMESTAMP(), CURRENT_TIMESTAMP()),
('MED10003', 'Priya Singh', '9898989898', 'Dr. Priya Mehta', 'ENT',
 DATE '2027-01-05', '12:00 PM', 900, 'BOOKED',
 NULL, CURRENT_TIMESTAMP(), CURRENT_TIMESTAMP());
