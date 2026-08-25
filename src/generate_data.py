import os
import random
from datetime import datetime, timedelta

import numpy as np
import pandas as pd


# ============================================================
# CONFIGURATION
# ============================================================

NUM_EMPLOYEES = 5000
SEED = 42

# Payroll audit reference date
AUDIT_DATE = datetime(2026, 7, 31)

# Payroll month being audited
PAYMENT_MONTH = "2026-07"

random.seed(SEED)
np.random.seed(SEED)

BASE_DIR = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)

RAW_DATA_DIR = os.path.join(
    BASE_DIR,
    "data",
    "raw"
)

os.makedirs(
    RAW_DATA_DIR,
    exist_ok=True
)


# ============================================================
# SAMPLE REFERENCE DATA
# ============================================================

FIRST_NAMES = [
    "Emeka", "Chinedu", "Ibrahim", "Abdulrahman", "Yusuf",
    "Musa", "David", "Daniel", "Samuel", "Michael",
    "John", "Peter", "Joseph", "Victor", "Anthony",
    "Blessing", "Esther", "Grace", "Mary", "Aisha",
    "Fatima", "Joy", "Ruth", "Sarah", "Elizabeth"
]


LAST_NAMES = [
    "Okafor", "Eze", "Adeyemi", "Ogunleye", "Olawale",
    "Adebayo", "Osagie", "Igbinovia", "Omoregie", "Okoro",
    "Ibrahim", "Abdullahi", "Mohammed", "Yusuf", "Aliyu",
    "Williams", "Johnson", "Ojo", "Akinyemi", "Ekhator"
]


DEPARTMENTS = [
    "Ministry of Education",
    "Ministry of Health",
    "Ministry of Finance",
    "Ministry of Works",
    "Ministry of Agriculture",
    "Ministry of Justice",
    "Ministry of Information",
    "Ministry of Environment"
]


LGAS = [
    "Egor",
    "Ikpoba-Okha",
    "Oredo",
    "Ovia North-East",
    "Ovia South-West",
    "Uhunmwode",
    "Esan West",
    "Esan Central",
    "Esan North-East",
    "Esan South-East"
]


BANKS = [
    "Access Bank",
    "GTBank",
    "First Bank",
    "UBA",
    "Zenith Bank",
    "Fidelity Bank",
    "FCMB",
    "Union Bank"
]


GRADE_LEVELS = list(
    range(7, 18)
)


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def random_date(
    start_year=1970,
    end_year=2000
):
    """
    Generate a random date between the supplied years.
    """

    start = datetime(
        start_year,
        1,
        1
    )

    end = datetime(
        end_year,
        12,
        31
    )

    days = (
        end - start
    ).days

    return start + timedelta(
        days=random.randint(
            0,
            days
        )
    )


def generate_name():
    """
    Generate a synthetic employee name.
    """

    return (
        f"{random.choice(FIRST_NAMES)} "
        f"{random.choice(LAST_NAMES)}"
    )


def generate_account_number():
    """
    Generate a synthetic 10-digit bank account number.
    """

    return "".join(
        random.choices(
            "0123456789",
            k=10
        )
    )


def generate_biometric_reference(
    employee_id
):
    """
    Generate a synthetic biometric reference.
    """

    return f"BIO-{employee_id}"


def calculate_salary(
    grade_level,
    step
):
    """
    Synthetic salary calculation.

    This is NOT an Edo State salary structure.
    It exists only to generate controlled test data.
    """

    base_salary = (
        80000
        + (grade_level - 7) * 30000
    )

    step_increment = (
        (step - 1) * 5000
    )

    return (
        base_salary
        + step_increment
    )


# ============================================================
# CREATE MASTER EMPLOYEE POPULATION
# ============================================================

employees = []


for i in range(
    1,
    NUM_EMPLOYEES + 1
):

    employee_id = (
        f"EMP{i:05d}"
    )

    grade_level = random.choice(
        GRADE_LEVELS
    )

    step = random.randint(
        1,
        15
    )

    employees.append({

        "employee_id":
            employee_id,

        "employee_name":
            generate_name(),

        "date_of_birth":
            random_date(
                start_year=1970,
                end_year=2000
            ).strftime("%Y-%m-%d"),

        "gender":
            random.choice([
                "Male",
                "Female"
            ]),

        "department":
            random.choice(
                DEPARTMENTS
            ),

        "place_of_assignment":
            random.choice([
                "Head Office",
                "General Hospital",
                "State Secretariat",
                "Local Government Office",
                "Government Specialist Hospital",
                "Administrative Office"
            ]),

        "lga":
            random.choice(
                LGAS
            ),

        "grade_level":
            grade_level,

        "step":
            step,

        "bank_name":
            random.choice(
                BANKS
            ),

        "account_number":
            generate_account_number(),

        "appointment_date":
            random_date(
                start_year=1992,
                end_year=2023
            ).strftime("%Y-%m-%d"),

        "employment_status":
            "Active",

        "study_leave_status":
            "Not on Study Leave",

        "study_leave_start":
            None,

        "study_leave_end":
            None,

        "study_leave_approved":
            True
    })


master_df = pd.DataFrame(
    employees
)


# ============================================================
# DATASET 1: NOMINAL ROLL
# ============================================================

nominal_df = master_df.copy()


# ============================================================
# DATASET 2: PAYROLL
# ============================================================

payroll_df = master_df.copy()


# ------------------------------------------------------------
# Calculate basic salary
# ------------------------------------------------------------

payroll_df[
    "basic_salary"
] = payroll_df.apply(
    lambda row:
        calculate_salary(
            row["grade_level"],
            row["step"]
        ),
    axis=1
)


# ------------------------------------------------------------
# Calculate allowances
# ------------------------------------------------------------

payroll_df[
    "allowances"
] = (
    payroll_df[
        "basic_salary"
    ] * 0.20
).round(2)


# ------------------------------------------------------------
# Calculate deductions
# ------------------------------------------------------------

payroll_df[
    "deductions"
] = (
    payroll_df[
        "basic_salary"
    ] * 0.05
).round(2)


# ------------------------------------------------------------
# Calculate net salary
# ------------------------------------------------------------

payroll_df[
    "net_salary"
] = (
    payroll_df[
        "basic_salary"
    ]
    + payroll_df[
        "allowances"
    ]
    - payroll_df[
        "deductions"
    ]
).round(2)


payroll_df[
    "payment_month"
] = PAYMENT_MONTH


# ============================================================
# DATASET 3: BIOMETRIC ENROLMENT
# ============================================================

biometric_df = master_df[
    [
        "employee_id",
        "employee_name",
        "date_of_birth"
    ]
].copy()


# ============================================================
# INSERT CONTROLLED ANOMALIES
# ============================================================


# ============================================================
# 1. GHOST-WORKER CANDIDATES
# ============================================================
#
# These employees remain in payroll but are absent from both
# the nominal roll and biometric enrolment.
# ============================================================

ghost_ids = master_df.sample(
    n=30,
    random_state=SEED
)["employee_id"].tolist()


nominal_df = nominal_df[
    ~nominal_df[
        "employee_id"
    ].isin(
        ghost_ids
    )
].copy()


biometric_df = biometric_df[
    ~biometric_df[
        "employee_id"
    ].isin(
        ghost_ids
    )
].copy()


# ============================================================
# 2. INACTIVE EMPLOYEES STILL PAID
# ============================================================
#
# Exactly 20 employees are deliberately made inactive.
#
# They are excluded from the ghost-worker population so that
# RULE 001 can reliably detect exactly 20 inactive employees
# who still appear in payroll.
# ============================================================

inactive_ids = master_df[
    ~master_df[
        "employee_id"
    ].isin(
        ghost_ids
    )
].sample(
    n=20,
    random_state=SEED + 1
)["employee_id"].tolist()


nominal_df.loc[
    nominal_df[
        "employee_id"
    ].isin(
        inactive_ids
    ),
    "employment_status"
] = "Inactive"


# ============================================================
# 3. FIELD VERIFICATION FAILURES
# ============================================================
#
# Exactly 40 non-ghost employees fail biometric verification.
# ============================================================

field_failed_ids = master_df[
    ~master_df[
        "employee_id"
    ].isin(
        ghost_ids
    )
].sample(
    n=40,
    random_state=SEED + 6
)["employee_id"].tolist()


biometric_df.loc[
    biometric_df[
        "employee_id"
    ].isin(
        field_failed_ids
    ),
    "verification_status"
] = "FAILED"


# ============================================================
# 4. FIELD VERIFICATION EXCEPTIONS
# ============================================================
#
# Exactly 5 employees receive EXCEPTION status.
#
# They are excluded from both ghost and failed populations.
# ============================================================

field_exception_ids = master_df[
    ~master_df[
        "employee_id"
    ].isin(
        ghost_ids
    )
    & ~master_df[
        "employee_id"
    ].isin(
        field_failed_ids
    )
].sample(
    n=5,
    random_state=SEED + 7
)["employee_id"].tolist()


biometric_df.loc[
    biometric_df[
        "employee_id"
    ].isin(
        field_exception_ids
    ),
    "verification_status"
] = "EXCEPTION"


# ------------------------------------------------------------
# Verification date
# ------------------------------------------------------------

biometric_df[
    "verification_date"
] = "2026-08-01"


# ------------------------------------------------------------
# Biometric reference
# ------------------------------------------------------------

biometric_df[
    "biometric_reference"
] = biometric_df[
    "employee_id"
].apply(
    generate_biometric_reference
)


# ============================================================
# 5. MISSING BIOMETRIC RECORDS
# ============================================================
#
# Exactly 40 employees exist in the nominal roll but have no
# biometric record.
#
# They are deliberately separated from:
#
# - Ghost workers
# - FAILED biometric cases
# - EXCEPTION biometric cases
# ============================================================

missing_biometric_ids = master_df[
    ~master_df[
        "employee_id"
    ].isin(
        ghost_ids
    )
    & ~master_df[
        "employee_id"
    ].isin(
        field_failed_ids
    )
    & ~master_df[
        "employee_id"
    ].isin(
        field_exception_ids
    )
].sample(
    n=40,
    random_state=SEED + 8
)["employee_id"].tolist()


biometric_df = biometric_df[
    ~biometric_df[
        "employee_id"
    ].isin(
        missing_biometric_ids
    )
].copy()


# ============================================================
# 6. MULTIPLE PAYROLL POINTS
# ============================================================
#
# Exactly 15 employees receive a second payroll record.
# ============================================================

multiple_payroll_ids = master_df[
    ~master_df[
        "employee_id"
    ].isin(
        ghost_ids
    )
].sample(
    n=15,
    random_state=SEED + 6
)["employee_id"].tolist()


for employee_id in multiple_payroll_ids:

    employee_row = payroll_df[
        payroll_df[
            "employee_id"
        ] == employee_id
    ].iloc[0]

    duplicate_record = (
        employee_row.copy()
    )


    duplicate_record[
        "place_of_assignment"
    ] = "Secondary Assignment"


    duplicate_record[
        "department"
    ] = (
        "Ministry of Education"
        if employee_row[
            "department"
        ] != "Ministry of Education"
        else "Ministry of Health"
    )


    payroll_df = pd.concat(
        [
            payroll_df,
            pd.DataFrame(
                [duplicate_record]
            )
        ],
        ignore_index=True
    )


# ============================================================
# 7. DUPLICATE BANK ACCOUNTS
# ============================================================
#
# Exactly 20 employees form 10 duplicate-account pairs.
#
# These employees are deliberately excluded from the
# multiple-payroll population so the anomalies remain distinct.
# ============================================================

eligible_duplicate_ids = master_df[
    ~master_df[
        "employee_id"
    ].isin(
        ghost_ids
    )
    & ~master_df[
        "employee_id"
    ].isin(
        multiple_payroll_ids
    )
].sample(
    n=20,
    random_state=SEED + 2
)["employee_id"].tolist()


duplicate_accounts = [
    f"90000000{i:02d}"
    for i in range(1, 11)
]


for i, account_number in enumerate(
    duplicate_accounts
):

    employee_pair = (
        eligible_duplicate_ids[
            i * 2:(i + 1) * 2
        ]
    )


    mask = payroll_df[
        "employee_id"
    ].isin(
        employee_pair
    )


    selected_bank = BANKS[
        i % len(BANKS)
    ]


    payroll_df.loc[
        mask,
        "bank_name"
    ] = selected_bank


    payroll_df.loc[
        mask,
        "account_number"
    ] = account_number


duplicate_account_ids = (
    eligible_duplicate_ids
)


# ============================================================
# 8. NAME VARIATIONS
# ============================================================
#
# Exactly 30 employees have their names represented differently
# in the nominal roll.
# ============================================================

name_variation_ids = master_df[
    ~master_df[
        "employee_id"
    ].isin(
        ghost_ids
    )
].sample(
    n=30,
    random_state=SEED + 3
)["employee_id"].tolist()


for employee_id in name_variation_ids:

    mask = (
        nominal_df[
            "employee_id"
        ] == employee_id
    )


    if mask.any():

        original_name = nominal_df.loc[
            mask,
            "employee_name"
        ].iloc[0]


        parts = original_name.split()


        if len(parts) >= 2:

            nominal_df.loc[
                mask,
                "employee_name"
            ] = (
                f"{parts[-1]} "
                f"{parts[0]}"
            )


# ============================================================
# 9. SALARY ANOMALIES
# ============================================================
#
# Exactly 25 employees have their basic salary increased by
# 50 percent.
# ============================================================

salary_anomaly_ids = master_df[
    ~master_df[
        "employee_id"
    ].isin(
        ghost_ids
    )
].sample(
    n=25,
    random_state=SEED + 4
)["employee_id"].tolist()


payroll_df[
    "basic_salary"
] = payroll_df[
    "basic_salary"
].astype(float)


payroll_df.loc[
    payroll_df[
        "employee_id"
    ].isin(
        salary_anomaly_ids
    ),
    "basic_salary"
] *= 1.50


payroll_df[
    "basic_salary"
] = payroll_df[
    "basic_salary"
].round(2)


payroll_df[
    "allowances"
] = (
    payroll_df[
        "basic_salary"
    ] * 0.20
).round(2)


payroll_df[
    "deductions"
] = (
    payroll_df[
        "basic_salary"
    ] * 0.05
).round(2)


payroll_df[
    "net_salary"
] = (
    payroll_df[
        "basic_salary"
    ]
    + payroll_df[
        "allowances"
    ]
    - payroll_df[
        "deductions"
    ]
).round(2)


# ============================================================
# 10. OVERSTAY OF SERVICE
# ============================================================
#
# RULE 009 tests two independent conditions:
#
# A. Age is 60 years or older.
# B. Length of service is 35 years or longer.
#
# The two populations are deliberately separated.
# ============================================================


# ============================================================
# 10A. AGE-BASED OVERSTAY
# ============================================================
#
# Exactly 15 employees are guaranteed to be at least 60 years
# old by the audit date.
# ============================================================

overage_ids = master_df[
    ~master_df[
        "employee_id"
    ].isin(
        ghost_ids
    )
].sample(
    n=15,
    random_state=SEED + 9
)["employee_id"].tolist()


for employee_id in overage_ids:

    # Birth years 1960–1965 guarantee that the employee
    # is at least 60 years old by 31 July 2026.

    dob = random_date(
        start_year=1960,
        end_year=1965
    ).strftime("%Y-%m-%d")


    # Update master data

    master_df.loc[
        master_df[
            "employee_id"
        ] == employee_id,
        "date_of_birth"
    ] = dob


    # Update nominal roll

    nominal_df.loc[
        nominal_df[
            "employee_id"
        ] == employee_id,
        "date_of_birth"
    ] = dob


    # Update payroll

    payroll_df.loc[
        payroll_df[
            "employee_id"
        ] == employee_id,
        "date_of_birth"
    ] = dob


    # Update biometric data where present

    biometric_df.loc[
        biometric_df[
            "employee_id"
        ] == employee_id,
        "date_of_birth"
    ] = dob


# ============================================================
# 10B. SERVICE-BASED OVERSTAY
# ============================================================
#
# Exactly 10 employees have at least 35 years of service but
# are deliberately kept below age 60.
# ============================================================

service_overstay_ids = master_df[
    ~master_df[
        "employee_id"
    ].isin(
        ghost_ids
    )
    & ~master_df[
        "employee_id"
    ].isin(
        overage_ids
    )
].sample(
    n=10,
    random_state=SEED + 10
)["employee_id"].tolist()


for employee_id in service_overstay_ids:

    # --------------------------------------------------------
    # DOB between 1970 and 1975 ensures the employee remains
    # below 60 during the 2026 audit.
    # --------------------------------------------------------

    dob = random_date(
        start_year=1970,
        end_year=1975
    ).strftime("%Y-%m-%d")


    # --------------------------------------------------------
    # Appointment between 1985 and 1990 guarantees at least
    # 35 years of service by the 2026 audit date.
    # --------------------------------------------------------

    appointment = random_date(
        start_year=1985,
        end_year=1990
    ).strftime("%Y-%m-%d")


    # Update master data

    master_df.loc[
        master_df[
            "employee_id"
        ] == employee_id,
        "date_of_birth"
    ] = dob


    master_df.loc[
        master_df[
            "employee_id"
        ] == employee_id,
        "appointment_date"
    ] = appointment


    # Update nominal roll

    nominal_df.loc[
        nominal_df[
            "employee_id"
        ] == employee_id,
        "date_of_birth"
    ] = dob


    nominal_df.loc[
        nominal_df[
            "employee_id"
        ] == employee_id,
        "appointment_date"
    ] = appointment


    # Update payroll

    payroll_df.loc[
        payroll_df[
            "employee_id"
        ] == employee_id,
        "date_of_birth"
    ] = dob


    payroll_df.loc[
        payroll_df[
            "employee_id"
        ] == employee_id,
        "appointment_date"
    ] = appointment


    # Update biometric data where present

    biometric_df.loc[
        biometric_df[
            "employee_id"
        ] == employee_id,
        "date_of_birth"
    ] = dob


    # Biometric dataset does not contain appointment_date,
    # so no appointment update is required here.


overstay_ids = (
    overage_ids
    + service_overstay_ids
)


# ============================================================
# 11. STUDY LEAVE ABUSE
# ============================================================
#
# RULE 010 tests three conditions:
#
# A. Unapproved study leave
# B. Expired study leave
# C. Excessive study leave
#
# Each category contains exactly 10 employees.
# ============================================================


# ============================================================
# 11A. UNAPPROVED STUDY LEAVE
# ============================================================

study_leave_unapproved_ids = master_df[
    ~master_df[
        "employee_id"
    ].isin(
        ghost_ids
    )
].sample(
    n=10,
    random_state=SEED + 11
)["employee_id"].tolist()


for employee_id in study_leave_unapproved_ids:

    start_date = datetime(
        2026,
        6,
        1
    )

    end_date = datetime(
        2026,
        12,
        31
    )


    mask = (
        master_df[
            "employee_id"
        ] == employee_id
    )


    master_df.loc[
        mask,
        "study_leave_status"
    ] = "On Study Leave"


    master_df.loc[
        mask,
        "study_leave_start"
    ] = start_date.strftime(
        "%Y-%m-%d"
    )


    master_df.loc[
        mask,
        "study_leave_end"
    ] = end_date.strftime(
        "%Y-%m-%d"
    )


    master_df.loc[
        mask,
        "study_leave_approved"
    ] = False


# ============================================================
# 11B. EXPIRED STUDY LEAVE
# ============================================================

study_leave_expired_ids = master_df[
    ~master_df[
        "employee_id"
    ].isin(
        ghost_ids
    )
    & ~master_df[
        "employee_id"
    ].isin(
        study_leave_unapproved_ids
    )
].sample(
    n=10,
    random_state=SEED + 12
)["employee_id"].tolist()


for employee_id in study_leave_expired_ids:

    start_date = datetime(
        2025,
        1,
        1
    )

    end_date = datetime(
        2025,
        12,
        31
    )


    mask = (
        master_df[
            "employee_id"
        ] == employee_id
    )


    master_df.loc[
        mask,
        "study_leave_status"
    ] = "On Study Leave"


    master_df.loc[
        mask,
        "study_leave_start"
    ] = start_date.strftime(
        "%Y-%m-%d"
    )


    master_df.loc[
        mask,
        "study_leave_end"
    ] = end_date.strftime(
        "%Y-%m-%d"
    )


    master_df.loc[
        mask,
        "study_leave_approved"
    ] = True


# ============================================================
# 11C. EXCESSIVE STUDY LEAVE
# ============================================================

study_leave_excessive_ids = master_df[
    ~master_df[
        "employee_id"
    ].isin(
        ghost_ids
    )
    & ~master_df[
        "employee_id"
    ].isin(
        study_leave_unapproved_ids
    )
    & ~master_df[
        "employee_id"
    ].isin(
        study_leave_expired_ids
    )
].sample(
    n=10,
    random_state=SEED + 13
)["employee_id"].tolist()


for employee_id in study_leave_excessive_ids:

    start_date = datetime(
        2023,
        1,
        1
    )

    end_date = datetime(
        2026,
        12,
        31
    )


    mask = (
        master_df[
            "employee_id"
        ] == employee_id
    )


    master_df.loc[
        mask,
        "study_leave_status"
    ] = "On Study Leave"


    master_df.loc[
        mask,
        "study_leave_start"
    ] = start_date.strftime(
        "%Y-%m-%d"
    )


    master_df.loc[
        mask,
        "study_leave_end"
    ] = end_date.strftime(
        "%Y-%m-%d"
    )


    master_df.loc[
        mask,
        "study_leave_approved"
    ] = True


study_leave_abuse_ids = (
    study_leave_unapproved_ids
    + study_leave_expired_ids
    + study_leave_excessive_ids
)


# ============================================================
# PROPAGATE STUDY-LEAVE INFORMATION
# ============================================================
#
# master_df was modified after nominal_df and payroll_df were
# initially created.
#
# Therefore, synchronize the study-leave fields explicitly.
# ============================================================

study_leave_columns = [
    "employee_id",
    "study_leave_status",
    "study_leave_start",
    "study_leave_end",
    "study_leave_approved"
]


# ------------------------------------------------------------
# Synchronize nominal roll
# ------------------------------------------------------------

nominal_df = nominal_df.drop(
    columns=[
        "study_leave_status",
        "study_leave_start",
        "study_leave_end",
        "study_leave_approved"
    ]
)


nominal_df = nominal_df.merge(
    master_df[
        study_leave_columns
    ],
    on="employee_id",
    how="left"
)


# ------------------------------------------------------------
# Synchronize payroll
# ------------------------------------------------------------

payroll_df = payroll_df.drop(
    columns=[
        "study_leave_status",
        "study_leave_start",
        "study_leave_end",
        "study_leave_approved"
    ]
)


payroll_df = payroll_df.merge(
    master_df[
        study_leave_columns
    ],
    on="employee_id",
    how="left"
)


# ============================================================
# CREATE STATE BUDGET DATASET
# ============================================================

budget_data = [

    (
        "BUD001",
        "Governor's Office",
        100_000_000
    ),

    (
        "BUD002",
        "Deputy Governor's Office",
        50_000_000
    ),

    (
        "BUD003",
        "Ministry of Finance",
        400_000_000
    ),

    (
        "BUD004",
        "Ministry of Education",
        500_000_000
    ),

    (
        "BUD005",
        "Ministry of Health",
        750_000_000
    ),

    (
        "BUD006",
        "Ministry of Information",
        250_000_000
    ),

    (
        "BUD007",
        "Ministry of Works",
        600_000_000
    ),

    (
        "BUD008",
        "Ministry of Agriculture",
        450_000_000
    )
]


budget_df = pd.DataFrame(
    budget_data,
    columns=[
        "budget_id",
        "government_parastatal",
        "budgeted_amount"
    ]
)


budget_df[
    "budget_year"
] = 2026


# ============================================================
# VERIFY RULE 001
# ============================================================

print()
print("=" * 60)
print("RULE 001 CONTROLLED ANOMALIES")
print("=" * 60)

print(
    f"Inactive but paid employees: "
    f"{len(inactive_ids)}"
)

print("=" * 60)


# ============================================================
# VERIFY RULE 002
# ============================================================

print()
print("=" * 60)
print("RULE 002 CONTROLLED ANOMALIES")
print("=" * 60)

print(
    f"Multiple payroll employees:   "
    f"{len(multiple_payroll_ids)}"
)

print("=" * 60)


# ============================================================
# VERIFY RULE 003
# ============================================================

print()
print("=" * 60)
print("RULE 003 CONTROLLED ANOMALIES")
print("=" * 60)

print(
    f"Employees with duplicate accounts: "
    f"{len(duplicate_account_ids)}"
)

print(
    f"Duplicate bank accounts:            "
    f"{len(duplicate_accounts)}"
)

print("=" * 60)


# ============================================================
# VERIFY RULE 004
# ============================================================

print()
print("=" * 60)
print("RULE 004 CONTROLLED ANOMALIES")
print("=" * 60)

print(
    f"Ghost-worker candidates:        "
    f"{len(ghost_ids)}"
)

print(
    f"Missing biometric records:      "
    f"{len(missing_biometric_ids)}"
)

print(
    f"Biometric FAILED cases:         "
    f"{len(field_failed_ids)}"
)

print(
    f"Biometric EXCEPTION cases:      "
    f"{len(field_exception_ids)}"
)

print("=" * 60)


# ============================================================
# VERIFY RULE 005
# ============================================================

print()
print("=" * 60)
print("RULE 005 CONTROLLED ANOMALIES")
print("=" * 60)

print(
    f"Name variation cases:           "
    f"{len(name_variation_ids)}"
)

print("=" * 60)


# ============================================================
# VERIFY RULE 006
# ============================================================

print()
print("=" * 60)
print("RULE 006 CONTROLLED ANOMALIES")
print("=" * 60)

print(
    f"Salary anomaly cases:           "
    f"{len(salary_anomaly_ids)}"
)

print("=" * 60)


# ============================================================
# VERIFY RULE 009
# ============================================================

print()
print("=" * 60)
print("RULE 009 CONTROLLED ANOMALIES")
print("=" * 60)

print(
    f"Age-based overstay cases:       "
    f"{len(overage_ids)}"
)

print(
    f"35+ years service cases:        "
    f"{len(service_overstay_ids)}"
)

print(
    f"Total Rule 009 cases:           "
    f"{len(overstay_ids)}"
)

print("=" * 60)


# ============================================================
# VERIFY RULE 010
# ============================================================

print()
print("=" * 60)
print("RULE 010 CONTROLLED ANOMALIES")
print("=" * 60)

print(
    f"Unapproved study leave cases:   "
    f"{len(study_leave_unapproved_ids)}"
)

print(
    f"Expired study leave cases:      "
    f"{len(study_leave_expired_ids)}"
)

print(
    f"Excessive study leave cases:    "
    f"{len(study_leave_excessive_ids)}"
)

print(
    f"Total Rule 010 cases:           "
    f"{len(study_leave_abuse_ids)}"
)

print("=" * 60)


# ============================================================
# SAVE DATASETS
# ============================================================

nominal_df.to_csv(
    os.path.join(
        RAW_DATA_DIR,
        "nominal_roll.csv"
    ),
    index=False
)


payroll_df.to_csv(
    os.path.join(
        RAW_DATA_DIR,
        "payroll.csv"
    ),
    index=False
)


biometric_df.to_csv(
    os.path.join(
        RAW_DATA_DIR,
        "biometric_enrolment.csv"
    ),
    index=False
)


budget_df.to_csv(
    os.path.join(
        RAW_DATA_DIR,
        "state_budget.csv"
    ),
    index=False
)


# ============================================================
# FINAL DATASET SUMMARY
# ============================================================

print()
print("=" * 60)
print("SYNTHETIC PAYROLL AUDIT DATA GENERATED")
print("=" * 60)

print(
    f"Audit date:                 "
    f"{AUDIT_DATE.strftime('%Y-%m-%d')}"
)

print(
    f"Payment month:              "
    f"{PAYMENT_MONTH}"
)

print()

print(
    f"Nominal Roll records:       "
    f"{len(nominal_df)}"
)

print(
    f"Payroll records:            "
    f"{len(payroll_df)}"
)

print(
    f"Biometric records:          "
    f"{len(biometric_df)}"
)

print(
    f"State Budget records:       "
    f"{len(budget_df)}"
)

print()

print("CONTROLLED ANOMALIES")
print("-" * 60)

print(
    f"Ghost-worker candidates:       "
    f"{len(ghost_ids)}"
)

print(
    f"Inactive but paid:              "
    f"{len(inactive_ids)}"
)

print(
    f"Missing biometric:              "
    f"{len(missing_biometric_ids)}"
)

print(
    f"Biometric failures:             "
    f"{len(field_failed_ids)}"
)

print(
    f"Biometric exceptions:           "
    f"{len(field_exception_ids)}"
)

print(
    f"Duplicate-account employees:   "
    f"{len(duplicate_account_ids)}"
)

print(
    f"Multiple payroll employees:    "
    f"{len(multiple_payroll_ids)}"
)

print(
    f"Name variations:               "
    f"{len(name_variation_ids)}"
)

print(
    f"Salary anomalies:              "
    f"{len(salary_anomaly_ids)}"
)

print(
    f"Age-based overstay:             "
    f"{len(overage_ids)}"
)

print(
    f"35+ years service overstay:     "
    f"{len(service_overstay_ids)}"
)

print(
    f"Total Rule 009 anomalies:       "
    f"{len(overstay_ids)}"
)

print(
    f"Unapproved study leave:         "
    f"{len(study_leave_unapproved_ids)}"
)

print(
    f"Expired study leave:            "
    f"{len(study_leave_expired_ids)}"
)

print(
    f"Excessive study leave:          "
    f"{len(study_leave_excessive_ids)}"
)

print(
    f"Total Rule 010 anomalies:       "
    f"{len(study_leave_abuse_ids)}"
)

print()

print("Files saved to:")
print(RAW_DATA_DIR)

print("=" * 60)