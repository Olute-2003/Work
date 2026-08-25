import os
import pandas as pd
from database import get_connection


# ============================================================
# COMMON CONFIGURATION
# ============================================================

AUDIT_DATE = pd.Timestamp("2026-07-31")
PAYMENT_MONTH = "2026-07"
RETIREMENT_AGE = 60
MAX_SERVICE_YEARS = 35
MAX_STUDY_LEAVE_YEARS = 2


# ============================================================
# SMALL HELPERS
# ============================================================

def _empty_dataframe(columns):
    """Return an empty DataFrame with the requested columns."""
    return pd.DataFrame(columns=columns)


def _to_bool(series):
    """Convert common database boolean representations to bool/NA."""
    return (
        series.astype(str)
        .str.strip()
        .str.lower()
        .map({
            "true": True,
            "1": True,
            "yes": True,
            "y": True,
            "false": False,
            "0": False,
            "no": False,
            "n": False
        })
    )


# ============================================================
# RULE 001
# INACTIVE EMPLOYEE RECEIVING SALARY
# ============================================================

def check_inactive_but_paid(connection):

    query = """
        SELECT
            n.employee_id,
            n.employee_name,
            n.department,
            n.place_of_assignment,
            n.employment_status,
            p.basic_salary,
            p.allowances,
            p.deductions,
            p.net_salary,
            p.payment_month
        FROM nominal_roll n
        INNER JOIN payroll p
            ON n.employee_id = p.employee_id
        WHERE LOWER(TRIM(n.employment_status)) = 'inactive'
          AND p.payment_month = %s
        ORDER BY n.employee_id
    """

    findings = pd.read_sql(
        query,
        connection,
        params=(PAYMENT_MONTH,)
    )

    findings["risk_level"] = "HIGH"
    findings["finding"] = "Inactive employee receiving salary"

    return findings


# ============================================================
# RULE 002
# MULTIPLE PAYROLL POINTS
# ============================================================

def check_multiple_payroll_points(connection):

    query = """
        SELECT
            employee_id,
            MAX(employee_name) AS employee_name,
            COUNT(*) AS payroll_records,
            COUNT(DISTINCT place_of_assignment) AS assignment_points,
            COUNT(DISTINCT department) AS departments,
            COUNT(DISTINCT account_number) AS bank_accounts,
            SUM(net_salary) AS total_net_salary
        FROM payroll
        WHERE payment_month = %s
        GROUP BY employee_id
        HAVING COUNT(*) > 1
           AND (
                COUNT(DISTINCT place_of_assignment) > 1
                OR COUNT(DISTINCT department) > 1
           )
        ORDER BY employee_id
    """

    findings = pd.read_sql(
        query,
        connection,
        params=(PAYMENT_MONTH,)
    )

    findings["risk_level"] = "HIGH"
    findings["finding"] = (
        "Employee appears at multiple payroll points"
    )

    return findings


# ============================================================
# RULE 003
# DUPLICATE BANK ACCOUNTS
# ============================================================

def check_duplicate_bank_accounts(connection):

    query = """
        SELECT
            bank_name,
            account_number,
            COUNT(DISTINCT employee_id) AS employee_count,

            GROUP_CONCAT(
                DISTINCT employee_id
                ORDER BY employee_id
                SEPARATOR ', '
            ) AS employee_ids,

            GROUP_CONCAT(
                DISTINCT employee_name
                ORDER BY employee_name
                SEPARATOR ', '
            ) AS employee_names,

            SUM(net_salary) AS total_net_salary

        FROM payroll
        WHERE payment_month = %s
        GROUP BY bank_name, account_number
        HAVING COUNT(DISTINCT employee_id) > 1
        ORDER BY employee_count DESC, bank_name, account_number
    """

    findings = pd.read_sql(
        query,
        connection,
        params=(PAYMENT_MONTH,)
    )

    findings["risk_level"] = "HIGH"
    findings["finding"] = (
        "Multiple employees sharing the same bank account"
    )

    return findings


# ============================================================
# RULE 004
# CROSS-DATASET ABSENCE / GHOST-WORKER CANDIDATES
# ============================================================

def check_cross_dataset_absence(connection):

    matrix_file = os.path.join(
        "data",
        "processed",
        "employee_presence_matrix.csv"
    )

    if not os.path.exists(matrix_file):
        raise FileNotFoundError(
            "Employee presence matrix not found. "
            "Run reconciliation.py first."
        )

    matrix = pd.read_csv(matrix_file)

    if "classification" not in matrix.columns:
        raise ValueError(
            "employee_presence_matrix.csv does not contain "
            "the required 'classification' column."
        )

    findings = matrix[
        matrix["classification"].ne("Complete")
    ].copy()

    findings["risk_level"] = findings["classification"].apply(
        lambda value:
            "CRITICAL"
            if str(value).strip() == "Payroll Only - High Risk"
            else "HIGH"
    )

    findings["finding"] = findings["classification"].apply(
        lambda value:
            (
                "Potential ghost worker - payroll record "
                "without corresponding nominal roll record"
            )
            if str(value).strip() == "Payroll Only - High Risk"
            else
            "Employee missing biometric enrolment record"
    )

    return findings


# ============================================================
# RULE 005
# SALARY ANOMALIES
# ============================================================

def check_salary_anomalies(connection):

    query = """
        SELECT
            employee_id,
            employee_name,
            department,
            place_of_assignment,
            grade_level,
            step,
            basic_salary,
            allowances,
            deductions,
            net_salary,
            payment_month
        FROM payroll
        WHERE payment_month = %s
    """

    payroll = pd.read_sql(
        query,
        connection,
        params=(PAYMENT_MONTH,)
    )

    if payroll.empty:
        payroll["expected_basic_salary"] = pd.Series(dtype=float)
        payroll["salary_difference"] = pd.Series(dtype=float)
        payroll["salary_deviation_percent"] = pd.Series(dtype=float)
        payroll["risk_level"] = pd.Series(dtype=str)
        payroll["finding"] = pd.Series(dtype=str)
        return payroll

    payroll["grade_level"] = pd.to_numeric(
        payroll["grade_level"], errors="coerce"
    )
    payroll["step"] = pd.to_numeric(
        payroll["step"], errors="coerce"
    )
    payroll["basic_salary"] = pd.to_numeric(
        payroll["basic_salary"], errors="coerce"
    )

    expected_salary = (
        payroll
        .dropna(subset=["grade_level", "step", "basic_salary"])
        .groupby(["grade_level", "step"])["basic_salary"]
        .median()
        .reset_index()
        .rename(columns={
            "basic_salary": "expected_basic_salary"
        })
    )

    findings = payroll.merge(
        expected_salary,
        on=["grade_level", "step"],
        how="left"
    )

    findings["salary_difference"] = (
        findings["basic_salary"]
        - findings["expected_basic_salary"]
    )

    findings["salary_deviation_percent"] = (
        findings["salary_difference"]
        .div(findings["expected_basic_salary"].replace(0, pd.NA))
        * 100
    )

    findings = findings[
        findings["salary_deviation_percent"].abs().ge(10)
    ].copy()

    findings["risk_level"] = "HIGH"
    findings["finding"] = (
        "Basic salary differs significantly from "
        "expected salary for grade level and step"
    )

    return findings


# ============================================================
# RULE 006
# BUDGET VS PAYROLL RECONCILIATION
# ============================================================

def check_budget_vs_payroll(connection):

    query = """
        SELECT
            b.government_parastatal,
            b.budget_year,
            b.budgeted_amount,

            COALESCE(SUM(p.basic_salary), 0)
                AS monthly_basic_salary,

            COALESCE(SUM(p.allowances), 0)
                AS monthly_allowances,

            COALESCE(SUM(p.net_salary), 0)
                AS monthly_net_salary

        FROM state_budget b

        LEFT JOIN payroll p
            ON b.government_parastatal = p.department
           AND p.payment_month = %s

        WHERE b.budget_year = 2026

        GROUP BY
            b.government_parastatal,
            b.budget_year,
            b.budgeted_amount

        ORDER BY b.government_parastatal
    """

    findings = pd.read_sql(
        query,
        connection,
        params=(PAYMENT_MONTH,)
    )

    if findings.empty:
        return findings

    numeric_columns = [
        "budgeted_amount",
        "monthly_basic_salary",
        "monthly_allowances",
        "monthly_net_salary"
    ]

    for column in numeric_columns:
        findings[column] = pd.to_numeric(
            findings[column],
            errors="coerce"
        ).fillna(0)

    findings["annualized_basic_salary"] = (
        findings["monthly_basic_salary"] * 12
    )

    findings["annualized_allowances"] = (
        findings["monthly_allowances"] * 12
    )

    findings["annualized_net_salary"] = (
        findings["monthly_net_salary"] * 12
    )

    findings["budget_variance"] = (
        findings["budgeted_amount"]
        - findings["annualized_net_salary"]
    )

    findings["status"] = findings["budget_variance"].apply(
        lambda value:
            "OVER BUDGET"
            if value < 0
            else "WITHIN BUDGET"
    )

    findings["risk_level"] = findings["status"].apply(
        lambda value:
            "HIGH"
            if value == "OVER BUDGET"
            else "LOW"
    )

    findings["finding"] = findings["status"].apply(
        lambda value:
            (
                "Annualized payroll expenditure exceeds "
                "approved annual budget"
            )
            if value == "OVER BUDGET"
            else
            (
                "Annualized payroll expenditure is within "
                "approved annual budget"
            )
    )

    return findings


# ============================================================
# RULE 007
# CONSOLIDATED FINANCIAL EXPOSURE
# ============================================================

def calculate_financial_exposure(
    inactive_findings,
    multiple_findings,
    duplicate_findings,
    salary_findings
):

    financial_employees = {}

    def ensure_employee(employee_id, employee_name=""):

        employee_id = str(employee_id)

        if employee_id not in financial_employees:
            financial_employees[employee_id] = {
                "employee_id": employee_id,
                "employee_name": employee_name,
                "financial_exposure": 0.0,
                "rules": []
            }

        elif (
            not financial_employees[employee_id]["employee_name"]
            and employee_name
        ):
            financial_employees[employee_id]["employee_name"] = (
                employee_name
            )

    # RULE 001
    for _, row in inactive_findings.iterrows():

        employee_id = row["employee_id"]
        ensure_employee(
            employee_id,
            row.get("employee_name", "")
        )

        financial_employees[employee_id]["financial_exposure"] += (
            float(row.get("net_salary", 0) or 0)
        )

        financial_employees[employee_id]["rules"].append(
            "RULE 001 - Inactive but paid"
        )

    # RULE 002
    for _, row in multiple_findings.iterrows():

        employee_id = row["employee_id"]
        ensure_employee(
            employee_id,
            row.get("employee_name", "")
        )

        financial_employees[employee_id]["financial_exposure"] += (
            float(row.get("total_net_salary", 0) or 0)
        )

        financial_employees[employee_id]["rules"].append(
            "RULE 002 - Multiple payroll points"
        )

    # RULE 003
    # Shared accounts are an investigation indicator, not
    # automatic financial loss.
    for _, row in duplicate_findings.iterrows():

        employee_ids = [
            item.strip()
            for item in str(row.get("employee_ids", "")).split(",")
            if item.strip()
        ]

        employee_names = [
            item.strip()
            for item in str(row.get("employee_names", "")).split(",")
            if item.strip()
        ]

        for index, employee_id in enumerate(employee_ids):

            employee_name = (
                employee_names[index]
                if index < len(employee_names)
                else ""
            )

            ensure_employee(
                employee_id,
                employee_name
            )

            financial_employees[employee_id]["rules"].append(
                "RULE 003 - Duplicate bank account"
            )

    # RULE 005
    for _, row in salary_findings.iterrows():

        employee_id = row["employee_id"]
        ensure_employee(
            employee_id,
            row.get("employee_name", "")
        )

        difference = float(
            row.get("salary_difference", 0) or 0
        )

        # Only positive excess salary is financial exposure.
        # A legitimate downward deviation is not treated as loss.
        financial_employees[employee_id]["financial_exposure"] += max(
            difference,
            0.0
        )

        financial_employees[employee_id]["rules"].append(
            "RULE 005 - Salary anomaly"
        )

    findings = pd.DataFrame(
        financial_employees.values()
    )

    if findings.empty:
        return pd.DataFrame(columns=[
            "employee_id",
            "employee_name",
            "financial_exposure",
            "rules_triggered",
            "risk_level",
            "finding"
        ])

    findings["rules_triggered"] = findings["rules"].apply(
        lambda values: "; ".join(sorted(set(values)))
    )

    findings.drop(columns=["rules"], inplace=True)

    findings["risk_level"] = findings["financial_exposure"].apply(
        lambda value:
            "HIGH"
            if value > 0
            else "MEDIUM"
    )

    findings["finding"] = (
        "Employee associated with one or more "
        "financial audit exceptions"
    )

    return findings.sort_values(
        "financial_exposure",
        ascending=False
    ).reset_index(drop=True)


# ============================================================
# RULE 008
# MULTIPLE AGENCIES / MDAs
# ============================================================

def check_multiple_agencies(connection):

    query = """
        SELECT
            employee_id,
            MAX(employee_name) AS employee_name,

            COUNT(DISTINCT department) AS mda_count,

            GROUP_CONCAT(
                DISTINCT department
                ORDER BY department
                SEPARATOR ', '
            ) AS mdas,

            COUNT(DISTINCT place_of_assignment)
                AS assignment_count,

            GROUP_CONCAT(
                DISTINCT place_of_assignment
                ORDER BY place_of_assignment
                SEPARATOR ', '
            ) AS assignments,

            COUNT(*) AS payroll_records,

            SUM(net_salary) AS total_net_salary

        FROM payroll
        WHERE payment_month = %s

        GROUP BY employee_id

        HAVING COUNT(DISTINCT department) > 1

        ORDER BY employee_id
    """

    findings = pd.read_sql(
        query,
        connection,
        params=(PAYMENT_MONTH,)
    )

    findings["risk_level"] = "HIGH"
    findings["finding"] = (
        "Employee appears under multiple government "
        "MDAs/departments"
    )

    return findings


# ============================================================
# RULE 009
# OVERSTAY OF SERVICE
# ============================================================

def check_overstay_of_service(connection):

    query = """
        SELECT
            employee_id,
            employee_name,
            date_of_birth,
            appointment_date,
            employment_status,
            department,
            place_of_assignment
        FROM nominal_roll
    """

    findings = pd.read_sql(
        query,
        connection
    )

    if findings.empty:
        return findings

    findings["date_of_birth"] = pd.to_datetime(
        findings["date_of_birth"],
        errors="coerce"
    )

    findings["appointment_date"] = pd.to_datetime(
        findings["appointment_date"],
        errors="coerce"
    )

    findings = findings.dropna(
        subset=["date_of_birth", "appointment_date"]
    ).copy()

    def completed_years(date_series):
        years = AUDIT_DATE.year - date_series.dt.year

        before_anniversary = (
            (date_series.dt.month > AUDIT_DATE.month)
            |
            (
                (date_series.dt.month == AUDIT_DATE.month)
                &
                (date_series.dt.day > AUDIT_DATE.day)
            )
        )

        return years - before_anniversary.astype(int)

    findings["age"] = completed_years(
        findings["date_of_birth"]
    )

    findings["years_of_service"] = completed_years(
        findings["appointment_date"]
    )

    def completed_months(date_value):
        months = (
            (AUDIT_DATE.year - date_value.year) * 12
            + (AUDIT_DATE.month - date_value.month)
        )

        if AUDIT_DATE.day < date_value.day:
            months -= 1

        return max(months, 0) % 12

    findings["months_of_service"] = findings[
        "appointment_date"
    ].apply(completed_months)

    findings["service_duration"] = findings.apply(
        lambda row:
            f"{row['years_of_service']} years "
            f"{row['months_of_service']} months",
        axis=1
    )

    findings["age_threshold_exceeded"] = (
        findings["age"] >= RETIREMENT_AGE
    )

    findings["service_threshold_exceeded"] = (
        findings["years_of_service"] >= MAX_SERVICE_YEARS
    )

    findings["overstay_reason"] = findings.apply(
        lambda row:
            (
                "Age is 60 years or above and service "
                "is 35 years or above"
            )
            if (
                row["age_threshold_exceeded"]
                and row["service_threshold_exceeded"]
            )
            else
            (
                "Age is 60 years or above"
            )
            if row["age_threshold_exceeded"]
            else
            (
                "Years of service is 35 years or above"
            )
            if row["service_threshold_exceeded"]
            else "",
        axis=1
    )

    findings = findings[
        findings["age_threshold_exceeded"]
        | findings["service_threshold_exceeded"]
    ].copy()

    findings["risk_level"] = "HIGH"
    findings["finding"] = (
        "Employee may have exceeded the approved "
        "retirement/service threshold"
    )

    return findings


# ============================================================
# RULE 010
# STUDY LEAVE ABUSE
# ============================================================

def check_study_leave_abuse(connection):

    query = """
        SELECT
            employee_id,
            employee_name,
            department,
            place_of_assignment,
            employment_status,
            study_leave_status,
            study_leave_start,
            study_leave_end,
            study_leave_approved
        FROM nominal_roll
    """

    findings = pd.read_sql(
        query,
        connection
    )

    if findings.empty:
        return findings

    findings["study_leave_start"] = pd.to_datetime(
        findings["study_leave_start"],
        errors="coerce"
    )

    findings["study_leave_end"] = pd.to_datetime(
        findings["study_leave_end"],
        errors="coerce"
    )

    findings["study_leave_approved"] = _to_bool(
        findings["study_leave_approved"]
    )

    findings["on_study_leave"] = (
        findings["study_leave_status"]
        .fillna("")
        .astype(str)
        .str.strip()
        .str.lower()
        .eq("on study leave")
    )

    findings = findings[
        findings["on_study_leave"]
    ].copy()

    if findings.empty:
        return findings

    findings["study_leave_days"] = (
        findings["study_leave_end"]
        - findings["study_leave_start"]
    ).dt.days

    findings["study_leave_years"] = (
        findings["study_leave_days"] / 365.25
    )

    findings["unapproved_leave"] = (
        findings["study_leave_approved"].eq(False)
    )

    findings["expired_leave"] = (
        findings["study_leave_end"].notna()
        & findings["study_leave_end"].lt(AUDIT_DATE)
    )

    findings["excessive_duration"] = (
        findings["study_leave_days"].gt(
            MAX_STUDY_LEAVE_YEARS * 365.25
        )
    )

    def determine_study_leave_reason(row):

        reasons = []

        if row["unapproved_leave"]:
            reasons.append("Unapproved study leave")

        if row["expired_leave"]:
            reasons.append("Study leave has expired")

        if row["excessive_duration"]:
            reasons.append("Study leave exceeds two years")

        return "; ".join(reasons)

    findings["abuse_reason"] = findings.apply(
        determine_study_leave_reason,
        axis=1
    )

    findings = findings[
        findings["unapproved_leave"]
        | findings["expired_leave"]
        | findings["excessive_duration"]
    ].copy()

    findings["risk_level"] = "HIGH"
    findings["finding"] = (
        "Employee has a study-leave exception "
        "requiring audit review"
    )

    return findings


# ============================================================
# RULE 011
# BIOMETRIC VERIFICATION EXCEPTIONS
# ============================================================

def check_biometric_verification_exceptions(connection):

    query = """
        SELECT
            employee_id,
            employee_name,
            date_of_birth,
            verification_status,
            verification_date,
            biometric_reference
        FROM biometric_enrolment
        WHERE UPPER(TRIM(COALESCE(verification_status, '')))
              IN ('FAILED', 'EXCEPTION')
        ORDER BY employee_id
    """

    findings = pd.read_sql(
        query,
        connection
    )

    if findings.empty:
        findings["risk_level"] = pd.Series(dtype=str)
        findings["finding"] = pd.Series(dtype=str)
        return findings

    findings["verification_status"] = (
        findings["verification_status"]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    findings["risk_level"] = findings[
        "verification_status"
    ].map({
        "FAILED": "HIGH",
        "EXCEPTION": "MEDIUM"
    }).fillna("HIGH")

    findings["finding"] = findings[
        "verification_status"
    ].map({
        "FAILED":
            "Biometric verification failed",
        "EXCEPTION":
            "Biometric verification exception requires review"
    }).fillna(
        "Biometric verification status requires review"
    )

    return findings


# ============================================================
# SAVE FINDINGS
# ============================================================

def save_findings(findings, filename):

    output_dir = os.path.join(
        "data",
        "processed"
    )

    os.makedirs(
        output_dir,
        exist_ok=True
    )

    output_file = os.path.join(
        output_dir,
        filename
    )

    findings.to_csv(
        output_file,
        index=False
    )

    return output_file


# ============================================================
# PRINT RULE 001 SUMMARY
# ============================================================

def print_inactive_summary(findings):

    print()
    print("=" * 70)
    print("RULE 001 — INACTIVE EMPLOYEE RECEIVING SALARY")
    print("=" * 70)

    print(f"Affected payroll records: {len(findings)}")

    if not findings.empty:
        print(
            f"Total basic salary: "
            f"₦{findings['basic_salary'].sum():,.2f}"
        )
        print(
            f"Total allowances: "
            f"₦{findings['allowances'].sum():,.2f}"
        )
        print(
            f"Total deductions: "
            f"₦{findings['deductions'].sum():,.2f}"
        )
        print(
            f"Total net salary: "
            f"₦{findings['net_salary'].sum():,.2f}"
        )

    print("=" * 70)


# ============================================================
# PRINT RULE 002 SUMMARY
# ============================================================

def print_multiple_payroll_summary(findings):

    print()
    print("=" * 70)
    print("RULE 002 — MULTIPLE PAYROLL POINTS")
    print("=" * 70)

    print(f"Affected employees: {len(findings)}")

    if not findings.empty:
        print(
            f"Payroll records involved: "
            f"{findings['payroll_records'].sum()}"
        )
        print(
            f"Total net salary involved: "
            f"₦{findings['total_net_salary'].sum():,.2f}"
        )

    print("=" * 70)


# ============================================================
# PRINT RULE 003 SUMMARY
# ============================================================

def print_duplicate_account_summary(findings):

    print()
    print("=" * 70)
    print("RULE 003 — DUPLICATE BANK ACCOUNTS")
    print("=" * 70)

    print(
        f"Shared accounts detected: "
        f"{len(findings)}"
    )

    if not findings.empty:
        print(
            f"Affected employees: "
            f"{findings['employee_count'].sum()}"
        )
        print(
            f"Total net salary involved: "
            f"₦{findings['total_net_salary'].sum():,.2f}"
        )

    print("=" * 70)


# ============================================================
# PRINT RULE 004 SUMMARY
# ============================================================

def print_cross_dataset_summary(findings):

    print()
    print("=" * 70)
    print("RULE 004 — CROSS-DATASET ABSENCE")
    print("=" * 70)

    if findings.empty:
        print("No cross-dataset inconsistencies detected.")
    else:
        print(f"Total exceptions: {len(findings)}")
        print()
        print(
            findings["classification"]
            .value_counts()
            .to_string()
        )

    print("=" * 70)


# ============================================================
# PRINT RULE 005 SUMMARY
# ============================================================

def print_salary_anomaly_summary(findings):

    print()
    print("=" * 70)
    print("RULE 005 — SALARY ANOMALIES")
    print("=" * 70)

    print(
        f"Affected payroll records: {len(findings)}"
    )

    if not findings.empty:
        print(
            f"Expected basic salary: "
            f"₦{findings['expected_basic_salary'].sum():,.2f}"
        )
        print(
            f"Actual basic salary: "
            f"₦{findings['basic_salary'].sum():,.2f}"
        )
        print(
            f"Excess salary: "
            f"₦{findings['salary_difference'].clip(lower=0).sum():,.2f}"
        )

    print("=" * 70)


# ============================================================
# PRINT RULE 006 SUMMARY
# ============================================================

def print_budget_summary(findings):

    print()
    print("=" * 70)
    print("RULE 006 — BUDGET VS PAYROLL RECONCILIATION")
    print("=" * 70)

    if findings.empty:
        print("No budget records available.")
        print("=" * 70)
        return

    display_columns = [
        "government_parastatal",
        "budgeted_amount",
        "annualized_net_salary",
        "budget_variance",
        "status"
    ]

    print(
        findings[display_columns].to_string(index=False)
    )

    print()
    print(
        f"Total budget: "
        f"₦{findings['budgeted_amount'].sum():,.2f}"
    )
    print(
        f"Annualized net payroll: "
        f"₦{findings['annualized_net_salary'].sum():,.2f}"
    )
    print(
        f"Total variance: "
        f"₦{findings['budget_variance'].sum():,.2f}"
    )
    print(
        f"Parastatals over budget: "
        f"{len(findings[findings['status'] == 'OVER BUDGET'])}"
    )

    print("=" * 70)


# ============================================================
# PRINT RULE 007 SUMMARY
# ============================================================

def print_financial_exposure_summary(findings):

    print()
    print("=" * 70)
    print("RULE 007 — CONSOLIDATED FINANCIAL EXPOSURE")
    print("=" * 70)

    print(f"Affected employees: {len(findings)}")

    if not findings.empty:
        print(
            f"Potential financial exposure: "
            f"₦{findings['financial_exposure'].sum():,.2f}"
        )

        print()
        print("Top financial exceptions:")
        print("-" * 70)

        display_columns = [
            "employee_id",
            "employee_name",
            "financial_exposure",
            "risk_level"
        ]

        print(
            findings[display_columns]
            .head(20)
            .to_string(index=False)
        )

    print("=" * 70)


# ============================================================
# PRINT RULE 008 SUMMARY
# ============================================================

def print_multiple_agencies_summary(findings):

    print()
    print("=" * 70)
    print("RULE 008 — MULTIPLE AGENCIES / MDAs")
    print("=" * 70)

    print(f"Affected employees: {len(findings)}")

    if not findings.empty:
        print(
            f"Total net salary involved: "
            f"₦{findings['total_net_salary'].sum():,.2f}"
        )

        print()
        print("Employees appearing under multiple MDAs:")
        print("-" * 70)

        print(
            findings[
                [
                    "employee_id",
                    "employee_name",
                    "mda_count",
                    "mdas",
                    "total_net_salary"
                ]
            ].to_string(index=False)
        )

    print("=" * 70)


# ============================================================
# PRINT RULE 009 SUMMARY
# ============================================================

def print_overstay_summary(findings):

    print()
    print("=" * 70)
    print("RULE 009 — OVERSTAY OF SERVICE")
    print("=" * 70)

    print(f"Affected employees: {len(findings)}")

    if not findings.empty:
        age_exceptions = len(
            findings[findings["age"] >= RETIREMENT_AGE]
        )

        service_exceptions = len(
            findings[
                findings["years_of_service"]
                >= MAX_SERVICE_YEARS
            ]
        )

        print(
            f"Employees aged 60 years or above: "
            f"{age_exceptions}"
        )

        print(
            f"Employees with 35+ years of service: "
            f"{service_exceptions}"
        )

        print()
        print("Overstay exceptions:")
        print("-" * 70)

        display_columns = [
            "employee_id",
            "employee_name",
            "date_of_birth",
            "appointment_date",
            "age",
            "service_duration",
            "overstay_reason"
        ]

        print(
            findings[display_columns].to_string(index=False)
        )

    print("=" * 70)


# ============================================================
# PRINT RULE 010 SUMMARY
# ============================================================

def print_study_leave_summary(findings):

    print()
    print("=" * 70)
    print("RULE 010 — STUDY LEAVE ABUSE")
    print("=" * 70)

    print(f"Affected employees: {len(findings)}")

    if not findings.empty:
        unapproved = int(
            findings["unapproved_leave"].sum()
        )

        expired = int(
            findings["expired_leave"].sum()
        )

        excessive = int(
            findings["excessive_duration"].sum()
        )

        print(
            f"Unapproved study leave: {unapproved}"
        )
        print(
            f"Expired study leave: {expired}"
        )
        print(
            f"Excessive study leave: {excessive}"
        )

        print()
        print("Study leave exceptions:")
        print("-" * 70)

        display_columns = [
            "employee_id",
            "employee_name",
            "department",
            "study_leave_status",
            "study_leave_start",
            "study_leave_end",
            "study_leave_approved",
            "study_leave_years",
            "abuse_reason"
        ]

        print(
            findings[display_columns].to_string(index=False)
        )

    print("=" * 70)


# ============================================================
# PRINT RULE 011 SUMMARY
# ============================================================

def print_biometric_verification_summary(findings):

    print()
    print("=" * 70)
    print("RULE 011 — BIOMETRIC VERIFICATION EXCEPTIONS")
    print("=" * 70)

    print(
        f"Affected biometric records: {len(findings)}"
    )

    if not findings.empty:
        failed = int(
            findings["verification_status"]
            .eq("FAILED")
            .sum()
        )

        exceptions = int(
            findings["verification_status"]
            .eq("EXCEPTION")
            .sum()
        )

        print(
            f"Biometric verification failures: {failed}"
        )
        print(
            f"Biometric verification exceptions: {exceptions}"
        )

        print()
        print("Biometric verification exceptions:")
        print("-" * 70)

        display_columns = [
            "employee_id",
            "employee_name",
            "verification_status",
            "verification_date",
            "biometric_reference",
            "risk_level"
        ]

        print(
            findings[display_columns].to_string(index=False)
        )

    print("=" * 70)


# ============================================================
# MAIN
# ============================================================

def main():

    print("=" * 70)
    print("PAYROLL AUDIT — AUDIT RULES 001–011")
    print("=" * 70)

    connection = get_connection()

    if connection is None:
        print("Could not connect to MySQL.")
        return

    try:

        # RULE 001
        inactive_findings = check_inactive_but_paid(connection)
        print_inactive_summary(inactive_findings)
        inactive_file = save_findings(
            inactive_findings,
            "inactive_but_paid.csv"
        )
        print(f"Findings saved to: {inactive_file}")

        # RULE 002
        multiple_findings = check_multiple_payroll_points(connection)
        print_multiple_payroll_summary(multiple_findings)
        multiple_file = save_findings(
            multiple_findings,
            "multiple_payroll_points.csv"
        )
        print(f"Findings saved to: {multiple_file}")

        # RULE 003
        duplicate_findings = check_duplicate_bank_accounts(connection)
        print_duplicate_account_summary(duplicate_findings)
        duplicate_file = save_findings(
            duplicate_findings,
            "duplicate_bank_accounts.csv"
        )
        print(f"Findings saved to: {duplicate_file}")

        # RULE 004
        cross_dataset_findings = check_cross_dataset_absence(connection)
        print_cross_dataset_summary(cross_dataset_findings)
        cross_dataset_file = save_findings(
            cross_dataset_findings,
            "cross_dataset_absence.csv"
        )
        print(f"Findings saved to: {cross_dataset_file}")

        # RULE 005
        salary_findings = check_salary_anomalies(connection)
        print_salary_anomaly_summary(salary_findings)
        salary_file = save_findings(
            salary_findings,
            "salary_anomalies.csv"
        )
        print(f"Findings saved to: {salary_file}")

        # RULE 006
        budget_findings = check_budget_vs_payroll(connection)
        print_budget_summary(budget_findings)
        budget_file = save_findings(
            budget_findings,
            "budget_vs_payroll.csv"
        )
        print(f"Findings saved to: {budget_file}")

        # RULE 007
        financial_findings = calculate_financial_exposure(
            inactive_findings,
            multiple_findings,
            duplicate_findings,
            salary_findings
        )
        print_financial_exposure_summary(financial_findings)
        financial_file = save_findings(
            financial_findings,
            "financial_exposure.csv"
        )
        print(f"Findings saved to: {financial_file}")

        # RULE 008
        multiple_agency_findings = check_multiple_agencies(connection)
        print_multiple_agencies_summary(multiple_agency_findings)
        multiple_agency_file = save_findings(
            multiple_agency_findings,
            "multiple_agencies.csv"
        )
        print(f"Findings saved to: {multiple_agency_file}")

        # RULE 009
        overstay_findings = check_overstay_of_service(connection)
        print_overstay_summary(overstay_findings)
        overstay_file = save_findings(
            overstay_findings,
            "overstay_of_service.csv"
        )
        print(f"Findings saved to: {overstay_file}")

        # RULE 010
        study_leave_findings = check_study_leave_abuse(connection)
        print_study_leave_summary(study_leave_findings)
        study_leave_file = save_findings(
            study_leave_findings,
            "study_leave_abuse.csv"
        )
        print(f"Findings saved to: {study_leave_file}")

        # RULE 011
        biometric_findings = (
            check_biometric_verification_exceptions(
                connection
            )
        )
        print_biometric_verification_summary(
            biometric_findings
        )
        biometric_file = save_findings(
            biometric_findings,
            "biometric_verification_exceptions.csv"
        )
        print(f"Findings saved to: {biometric_file}")

        # FINAL SUMMARY
        print()
        print("=" * 70)
        print("AUDIT RULE EXECUTION COMPLETED")
        print("=" * 70)

        print(f"RULE 001: {len(inactive_findings)} findings")
        print(f"RULE 002: {len(multiple_findings)} findings")
        print(f"RULE 003: {len(duplicate_findings)} shared accounts")
        print(f"RULE 004: {len(cross_dataset_findings)} exceptions")
        print(f"RULE 005: {len(salary_findings)} salary anomalies")
        print(f"RULE 006: {len(budget_findings)} budget records reviewed")
        print(
            f"RULE 007: {len(financial_findings)} employees with "
            f"financial exposure"
        )
        print(
            f"RULE 008: {len(multiple_agency_findings)} "
            f"multiple-MDA cases"
        )
        print(
            f"RULE 009: {len(overstay_findings)} overstay cases"
        )
        print(
            f"RULE 010: {len(study_leave_findings)} "
            f"study-leave cases"
        )
        print(
            f"RULE 011: {len(biometric_findings)} "
            f"biometric verification exceptions"
        )

        print("=" * 70)

    except Exception as error:

        print()
        print("=" * 70)
        print("ERROR DURING AUDIT EXECUTION")
        print("=" * 70)
        print(f"{type(error).__name__}: {error}")
        print("=" * 70)

    finally:

        connection.close()
        print("MySQL connection closed.")


# ============================================================
# PROGRAM ENTRY POINT
# ============================================================

if __name__ == "__main__":
    main()
