# PulmoCare AI Healthcare Platform — REST API Documentation

Base URL (local development): `http://127.0.0.1:8000`
Interactive OpenAPI / Swagger UI: `http://127.0.0.1:8000/docs`

All protected routes require `Authorization: Bearer <access_token>`.

## 1. Authentication & Profile (`/api/auth`)
- `POST /api/auth/register` — Public **Patient-only** registration. Ignores any role field.
- `POST /api/auth/login` — Authenticate and receive JWT access token.
- `POST /api/auth/logout` — Revoke current token JTI.
- `GET /api/auth/me` — Get current signed-in user identity.
- `GET /api/auth/patient-profile` — Patient: fetch profile.
- `PUT /api/auth/patient-profile` — Patient: update profile.

## 2. Admin (`/api/admin`) — Role: `admin`
- `GET /api/admin/dashboard` — Totals, today's appointments, appointment status counts, payment summaries.
- `GET /api/admin/doctors` — Paginated, searchable, filterable list of doctors.
- `POST /api/admin/doctors` — Onboard new doctor profile (optionally verify immediately).
- `PUT /api/admin/doctors/{doctor_id}` — Edit, verify/reject, or activate/deactivate doctor.
- `GET /api/admin/patients` — Paginated, searchable patient list.
- `PATCH /api/admin/users/{user_id}/status` — Activate/deactivate user account.
- `GET /api/admin/appointments`, `/payments`, `/prescriptions`, `/reviews`, `/audit-logs`.

## 3. Doctor (`/api/doctor`) — Role: `doctor`
- `GET /api/doctor/dashboard` — Doctor summary metrics.
- `GET /api/doctor/availability` & `PUT /api/doctor/availability` — Manage weekly working hours.
- `PUT /api/doctor/profile-settings` — Update consultation fee, bio, and conditions treated.
- `GET /api/doctor/appointments` — View appointment requests and schedule.
- `POST /api/doctor/appointments/{id}/action` — `confirm`, `reject`, `complete`, or `reschedule` (overlap-checked).
- `GET /api/doctor/schedule-suggestions` — AI-assisted open slot suggestions (requires doctor confirmation).
- `GET /api/doctor/patients` — Assigned patients list.
- `GET /api/doctor/patients/{patient_id}/xrays` — Authorized patient X-ray analyses only.
- `GET /api/doctor/reviews` — Doctor's own ratings and reviews.

## 4. Patient (`/api/patient`) — Role: `patient`
- `GET /api/patient/dashboard` — Patient summary counts.
- `GET /api/patient/doctors` — Search/filter verified doctors by specialization, condition, location, max_fee, min_rating, available_day.
- `POST /api/patient/appointments` — Book appointment (overlap-checked against confirmed slots).
- `GET /api/patient/appointments` — Appointment history with payment & review status.
- `POST /api/patient/appointments/{id}/cancel` & `/reschedule`.
- `POST /api/patient/reviews` — Submit rating/review (only after `completed` appointment).

## 5. Chest X-Ray AI Analysis (`/api/xray`)
- `GET /api/xray/model-status` — Check ConvNeXtV2-Tiny `.pth` configuration status.
- `POST /api/xray/analyze` — Patient: upload JPG/JPEG/PNG chest X-ray for preliminary 15-label analysis.
- `GET /api/xray/my-analyses` — Patient: list previous uploads and results.
- `GET /api/xray/{analysis_id}/image` — Private X-ray image retrieval (owner or authorized doctor).
- `GET /api/xray/{analysis_id}/report` — Downloadable HTML preliminary report.

## 6. AI Health Chatbot (`/api/chatbot`) — Role: `patient`
- `GET /api/chatbot/conversations` — List patient's private chatbot threads.
- `GET /api/chatbot/conversations/{id}/messages` — Get thread messages.
- `POST /api/chatbot/message` — Send message to Groq-backed assistant (with urgent symptom detection).

## 7. Direct Doctor-Patient Chat (`/api/chat`) — Roles: `patient`, `doctor`
- `GET /api/chat/conversations` — List authorized conversations.
- `GET /api/chat/messages/{peer_user_id}` — Read messages & mark as read (enforces relationship).
- `POST /api/chat/send` — Send direct message (enforces relationship).

## 8. Payments & Receipts (`/api/payments`)
- `POST /api/payments/online/initiate` — Patient: create pending online payment intent.
- `POST /api/payments/online/sandbox-verify` — Verify HMAC signature before confirming payment & issuing receipt.
- `POST /api/payments/offline/record` — Admin/assigned Doctor: record and confirm offline payment.
- `GET /api/payments/my-payments` — Patient payment history.
- `GET /api/payments/{payment_id}/receipt` — Download receipt (confirmed payments only).

## 9. Prescriptions (`/api/prescriptions`)
- `POST /api/prescriptions` — Authorized Doctor: issue prescription & generate printable document.
- `GET /api/prescriptions/my` — Patient or Doctor: list prescriptions.
- `GET /api/prescriptions/{id}/download` — Download printable prescription.
