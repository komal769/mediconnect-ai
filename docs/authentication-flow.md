# Authentication Flow

Current phase: booking ID + registered phone number verification for
lookup, cancellation and rescheduling. Details are never revealed
when the pair does not match.

Phone numbers are format-validated (10-digit Indian mobile).
Ownership is not proven in this phase; OTP verification with a real
SMS service is the planned next step. The agent never asks for OTP,
card, password or banking credentials.
