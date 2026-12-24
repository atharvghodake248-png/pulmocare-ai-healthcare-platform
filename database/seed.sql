-- =============================================================================
-- AI Healthcare Platform - Fictional Development Seed Data
-- All users, doctors, patients, appointments, and reviews below are FICTIONAL.
-- Default development password for all seeded accounts: DemoPass@123
-- (bcrypt hash of "DemoPass@123")
-- =============================================================================

USE healthcare_platform;

-- Password hash generated with bcrypt for "DemoPass@123"
SET @demo_hash = '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYf5L8x6K2e';

-- 1. Fictional Admin, Doctors, and Patients
INSERT IGNORE INTO users (id, email, password_hash, role, full_name, phone, is_active) VALUES
  (1, 'admin@pulmocare.local', @demo_hash, 'admin', 'System Administrator (Demo)', '+91-9000000001', TRUE),
  (2, 'dr.mehta@pulmocare.local', @demo_hash, 'doctor', 'Dr. Aarav Mehta (Fictional)', '+91-9000000101', TRUE),
  (3, 'dr.sharma@pulmocare.local', @demo_hash, 'doctor', 'Dr. Priya Sharma (Fictional)', '+91-9000000102', TRUE),
  (4, 'dr.pending@pulmocare.local', @demo_hash, 'doctor', 'Dr. Rohan Verma (Pending Verification)', '+91-9000000103', FALSE),
  (5, 'patient.alex@pulmocare.local', @demo_hash, 'patient', 'Alex Rivera (Fictional)', '+91-9000000201', TRUE),
  (6, 'patient.maya@pulmocare.local', @demo_hash, 'patient', 'Maya Patel (Fictional)', '+91-9000000202', TRUE);

-- 2. Patient Profiles
INSERT IGNORE INTO patient_profiles (id, user_id, date_of_birth, gender, blood_group, address, city, emergency_contact_name, emergency_contact_phone, medical_history_notes, allergies) VALUES
  (1, 5, '1992-05-14', 'male', 'O+', '101 Demo Street', 'Bengaluru', 'Jordan Rivera', '+91-9000000901', 'Mild seasonal asthma (fictional sample)', 'None reported'),
  (2, 6, '1988-11-22', 'female', 'A+', '202 Sample Avenue', 'Mumbai', 'Kiran Patel', '+91-9000000902', 'No chronic conditions (fictional sample)', 'Penicillin');

-- 3. Doctor Profiles
INSERT IGNORE INTO doctor_profiles (id, user_id, qualifications, university, graduation_year, experience_years, specialization, conditions_treated, location, consultation_fee, bio, verification_status, verified_by, verified_at, average_rating, total_reviews) VALUES
  (1, 2, 'MBBS, MD (Pulmonary Medicine)', 'All India Institute of Medical Sciences (Demo)', 2013, 11, 'Pulmonology', 'Asthma, Pneumonia, COPD, Pleural Effusion, Chest X-ray Evaluation', 'Bengaluru', 800.00, 'Fictional Pulmonologist specializing in respiratory diagnostics and thoracic care.', 'verified', 1, NOW(), 4.80, 1),
  (2, 3, 'MBBS, DNB (Internal Medicine)', 'Christian Medical College (Demo)', 2016, 8, 'Internal Medicine', 'Fever, Respiratory Infections, Hypertension, Preventive Care', 'Mumbai', 600.00, 'Fictional Internal Medicine specialist focused on holistic primary and respiratory care.', 'verified', 1, NOW(), 5.00, 1),
  (3, 4, 'MBBS, MS (Cardiothoracic)', 'King George Medical University (Demo)', 2019, 5, 'Thoracic Care', 'Pneumothorax, Chest Trauma, Thoracic Consultations', 'Delhi', 950.00, 'Fictional applicant awaiting admin credential verification.', 'pending', NULL, NULL, 0.00, 0);

-- 4. Doctor Availability (Mon-Fri 09:00-17:00)
INSERT IGNORE INTO doctor_availability (id, doctor_id, day_of_week, start_time, end_time, slot_duration_minutes, is_available) VALUES
  (1, 1, 0, '09:00:00', '13:00:00', 30, TRUE),
  (2, 1, 1, '09:00:00', '13:00:00', 30, TRUE),
  (3, 1, 2, '14:00:00', '18:00:00', 30, TRUE),
  (4, 1, 3, '09:00:00', '13:00:00', 30, TRUE),
  (5, 1, 4, '09:00:00', '13:00:00', 30, TRUE),
  (6, 2, 0, '10:00:00', '16:00:00', 30, TRUE),
  (7, 2, 2, '10:00:00', '16:00:00', 30, TRUE),
  (8, 2, 4, '10:00:00', '16:00:00', 30, TRUE);

-- 5. Sample Appointments (Fictional)
INSERT IGNORE INTO appointments (id, patient_id, doctor_id, scheduled_start, scheduled_end, consultation_type, status, fee_amount, reason) VALUES
  (1, 1, 1, DATE_SUB(NOW(), INTERVAL 3 DAY), DATE_ADD(DATE_SUB(NOW(), INTERVAL 3 DAY), INTERVAL 30 MINUTE), 'online', 'completed', 800.00, 'Follow-up on persistent cough (fictional)'),
  (2, 2, 2, DATE_SUB(NOW(), INTERVAL 2 DAY), DATE_ADD(DATE_SUB(NOW(), INTERVAL 2 DAY), INTERVAL 30 MINUTE), 'offline', 'completed', 600.00, 'Annual respiratory checkup (fictional)'),
  (3, 1, 1, DATE_ADD(CURDATE(), INTERVAL 1 DAY) + INTERVAL 10 HOUR, DATE_ADD(CURDATE(), INTERVAL 1 DAY) + INTERVAL 10 HOUR + INTERVAL 30 MINUTE, 'online', 'confirmed', 800.00, 'Discuss preliminary chest X-ray findings (fictional)');

-- 6. Sample Reviews (Fictional, tied to completed appointments)
INSERT IGNORE INTO doctor_reviews (id, patient_id, doctor_id, appointment_id, rating, review_text) VALUES
  (1, 1, 1, 1, 5, 'Very thorough explanation and clear guidance (fictional review).'),
  (2, 2, 2, 2, 5, 'Prompt and attentive consultation (fictional review).');
