create database if not exists payroll_audit;
use payroll_audit;
SELECT DATABASE();

-- 1. PAYROLL

DROP TABLE IF EXISTS payroll;

CREATE TABLE payroll (
    employee_id VARCHAR(20) NOT NULL,
    employee_name VARCHAR(150) NOT NULL,
    date_of_birth DATE,
    gender VARCHAR(20),
    department VARCHAR(150),
    place_of_assignment VARCHAR(150),
    lga VARCHAR(100),
    grade_level INT,
    step INT,
    bank_name VARCHAR(100),
    account_number VARCHAR(20),
    appointment_date DATE,
    employment_status VARCHAR(50),
    basic_salary DECIMAL(15,2),
    allowances DECIMAL(15,2),
    deductions DECIMAL(15,2),
    net_salary DECIMAL(15,2),
    payment_month VARCHAR(7),

    INDEX idx_payroll_employee_id (employee_id),
    INDEX idx_payroll_account (account_number),
    INDEX idx_payroll_name (employee_name),
    INDEX idx_payroll_assignment (place_of_assignment)
);

-- 2. NOMINAL ROLL

DROP TABLE IF EXISTS nominal_roll;

CREATE TABLE nominal_roll (
    employee_id VARCHAR(20) NOT NULL,
    employee_name VARCHAR(150) NOT NULL,
    date_of_birth DATE,
    gender VARCHAR(20),
    department VARCHAR(150),
    place_of_assignment VARCHAR(150),
    lga VARCHAR(100),
    grade_level INT,
    step INT,
    bank_name VARCHAR(100),
    account_number VARCHAR(20),
    appointment_date DATE,
    employment_status VARCHAR(50),
    study_leave_status VARCHAR(50),
    study_leave_start DATE,
    study_leave_end DATE,
    study_leave_approved VARCHAR(10),

    INDEX idx_nominal_employee_id (employee_id),
    INDEX idx_nominal_account (account_number),
    INDEX idx_nominal_name (employee_name),
    INDEX idx_nominal_assignment (place_of_assignment)
);

-- 3. BIOMETRIC ENROLMENT

DROP TABLE IF EXISTS biometric_enrolment;

CREATE TABLE biometric_enrolment (
    employee_id VARCHAR(20) NOT NULL,
    employee_name VARCHAR(150) NOT NULL,
    date_of_birth DATE,
    verification_status VARCHAR(50),
    verification_date DATE,
    biometric_reference VARCHAR(100),

    INDEX idx_biometric_employee_id (employee_id),
    INDEX idx_biometric_name (employee_name)
);


-- 4. STATE BUDGET

DROP TABLE IF EXISTS state_budget;

CREATE TABLE state_budget (
    budget_id VARCHAR(20) NOT NULL,
    government_parastatal VARCHAR(200) NOT NULL,
    budgeted_amount DECIMAL(18,2) NOT NULL,
    budget_year INT NOT NULL,

    PRIMARY KEY (budget_id),
    INDEX idx_budget_parastatal (government_parastatal),
    INDEX idx_budget_year (budget_year)
);

SET SQL_SAFE_UPDATES = 1;
