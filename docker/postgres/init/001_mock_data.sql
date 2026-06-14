-- Demo dataset for the DataQuality AI MVP.
-- These tables live in public schema alongside app metadata tables and are prefixed with demo_.
-- A few records intentionally contain data quality issues for validation demos.

CREATE TABLE IF NOT EXISTS demo_customers (
    id SERIAL PRIMARY KEY,
    email TEXT,
    full_name TEXT,
    phone TEXT,
    status TEXT,
    country TEXT,
    signup_date TIMESTAMPTZ,
    lifetime_value NUMERIC(12, 2)
);

CREATE TABLE IF NOT EXISTS demo_orders (
    id SERIAL PRIMARY KEY,
    customer_id INTEGER REFERENCES demo_customers(id),
    order_number TEXT,
    order_status TEXT,
    total_amount NUMERIC(12, 2),
    currency TEXT,
    placed_at TIMESTAMPTZ,
    shipped_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS demo_employees (
    id SERIAL PRIMARY KEY,
    employee_code TEXT,
    work_email TEXT,
    department TEXT,
    job_level TEXT,
    salary NUMERIC(12, 2),
    start_date DATE,
    active BOOLEAN
);

CREATE TABLE IF NOT EXISTS demo_events (
    id SERIAL PRIMARY KEY,
    user_id INTEGER,
    event_name TEXT,
    session_id TEXT,
    page_url TEXT,
    device_type TEXT,
    occurred_at TIMESTAMPTZ
);

TRUNCATE TABLE demo_events, demo_orders, demo_employees, demo_customers RESTART IDENTITY CASCADE;

INSERT INTO demo_customers (email, full_name, phone, status, country, signup_date, lifetime_value) VALUES
('ava.chen@example.com', 'Ava Chen', '+1-415-555-0101', 'active', 'US', now() - interval '120 days', 1240.50),
('liam.smith@example.com', 'Liam Smith', '+1-212-555-0102', 'active', 'US', now() - interval '95 days', 820.00),
('noah.garcia@example.com', 'Noah Garcia', '+34 600 123 456', 'trial', 'ES', now() - interval '30 days', 120.00),
('mia.johnson@example.com', 'Mia Johnson', '+44 7700 900123', 'active', 'GB', now() - interval '200 days', 5320.75),
('olivia.brown@example.com', 'Olivia Brown', '+1-646-555-0105', 'inactive', 'US', now() - interval '400 days', 75.00),
('bad-email', 'Test Bad Email', '+1-555-000-0000', 'active', 'US', now() - interval '10 days', 50.00),
(NULL, 'Missing Email User', '+1-555-000-0001', 'trial', 'CA', now() - interval '5 days', 0.00),
('duplicate@example.com', 'Duplicate One', '+1-555-000-0002', 'active', 'US', now() - interval '60 days', 310.00),
('duplicate@example.com', 'Duplicate Two', '+1-555-000-0003', 'active', 'US', now() - interval '59 days', 315.00),
('sophia.wilson@example.com', NULL, '+61 400 000 100', 'paused', 'AU', now() - interval '15 days', -20.00),
('ethan.lee@example.com', 'Ethan Lee', 'not-a-phone', 'active', 'US', now() - interval '22 days', 640.00),
('isabella.martin@example.com', 'Isabella Martin', '+33 6 12 34 56 78', 'archived', 'FR', now() - interval '800 days', 1440.25);

INSERT INTO demo_orders (customer_id, order_number, order_status, total_amount, currency, placed_at, shipped_at) VALUES
(1, 'ORD-10001', 'paid', 129.99, 'USD', now() - interval '90 days', now() - interval '88 days'),
(1, 'ORD-10002', 'paid', 240.00, 'USD', now() - interval '70 days', now() - interval '68 days'),
(2, 'ORD-10003', 'refunded', 89.50, 'USD', now() - interval '60 days', now() - interval '58 days'),
(3, 'ORD-10004', 'pending', 45.00, 'EUR', now() - interval '20 days', NULL),
(4, 'ORD-10005', 'paid', 1999.00, 'GBP', now() - interval '160 days', now() - interval '157 days'),
(5, 'ORD-10006', 'cancelled', 0.00, 'USD', now() - interval '250 days', NULL),
(6, 'ORD-10007', 'paid', 35.00, 'USD', now() - interval '8 days', now() - interval '7 days'),
(7, 'ORD-10008', 'pending', 25.00, 'CAD', now() - interval '4 days', NULL),
(8, 'ORD-10009', 'paid', 310.00, 'USD', now() - interval '50 days', now() - interval '49 days'),
(9, 'ORD-10009', 'paid', 315.00, 'USD', now() - interval '49 days', now() - interval '48 days'),
(10, NULL, 'paid', -12.00, 'AUD', now() - interval '13 days', now() - interval '12 days'),
(11, 'ORD-10012', 'unknown_status', 88.00, 'USD', now() - interval '2 days', now() - interval '3 days'),
(12, 'ORD-10013', 'paid', 1440.25, 'JPY', now() - interval '700 days', now() - interval '698 days');

INSERT INTO demo_employees (employee_code, work_email, department, job_level, salary, start_date, active) VALUES
('EMP-001', 'nora.ops@example.com', 'Operations', 'L3', 92000.00, current_date - 900, true),
('EMP-002', 'marco.eng@example.com', 'Engineering', 'L4', 145000.00, current_date - 650, true),
('EMP-003', 'zoe.data@example.com', 'Data', 'L4', 138000.00, current_date - 500, true),
('EMP-004', 'kai.sales@example.com', 'Sales', 'L2', 78000.00, current_date - 300, true),
('EMP-005', 'lina.support@example.com', 'Support', 'L2', 68000.00, current_date - 240, true),
('EMP-006', 'not-an-email', 'Finance', 'L3', 105000.00, current_date - 200, true),
('EMP-007', 'sam.hr@example.com', 'People', 'L1', -100.00, current_date - 100, true),
('EMP-008', 'taylor.marketing@example.com', 'Marketing', 'L2', 72000.00, current_date + 30, true),
('EMP-009', NULL, 'Engineering', 'L5', 185000.00, current_date - 1000, false),
('EMP-009', 'duplicate.employee@example.com', 'Engineering', 'L5', 185000.00, current_date - 999, true);

INSERT INTO demo_events (user_id, event_name, session_id, page_url, device_type, occurred_at) VALUES
(1, 'page_view', 'sess_001', 'https://app.example.com/dashboard', 'desktop', now() - interval '1 hour'),
(1, 'rule_generated', 'sess_001', 'https://app.example.com/rules', 'desktop', now() - interval '55 minutes'),
(2, 'page_view', 'sess_002', 'https://app.example.com/dashboard', 'mobile', now() - interval '2 hours'),
(3, 'connection_tested', 'sess_003', 'https://app.example.com/sources', 'desktop', now() - interval '3 hours'),
(4, 'validation_run', 'sess_004', 'https://app.example.com/validations', 'tablet', now() - interval '4 hours'),
(5, 'page_view', 'sess_005', 'not-a-url', 'desktop', now() - interval '5 hours'),
(NULL, 'page_view', 'sess_006', 'https://app.example.com/dashboard', 'mobile', now() - interval '6 hours'),
(6, 'unknown_event', 'sess_007', 'https://app.example.com/settings', 'watch', now() - interval '7 hours'),
(7, 'page_view', NULL, 'https://app.example.com/rules', 'desktop', now() - interval '8 hours'),
(8, 'validation_run', 'sess_009', 'https://app.example.com/validations', 'desktop', now() - interval '400 days');
