import os
import pandas as pd
from database import get_connection


# ============================================================
# PATH CONFIGURATION
# ============================================================

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DATA_DIR = os.path.join(BASE_DIR, "data", "raw")


# ============================================================
# DATASET CONFIGURATION
# ============================================================

DATASETS = {
    "payroll": "payroll.csv",
    "nominal_roll": "nominal_roll.csv",
    "biometric_enrolment": "biometric_enrolment.csv",
    "state_budget": "state_budget.csv"
}


# ============================================================
# IMPORT FUNCTIONS
# ============================================================

def import_payroll(connection, dataframe):
    """
    Import Payroll records into MySQL.
    """

    cursor = connection.cursor()

    query = """
        INSERT INTO payroll (
            employee_id,
            employee_name,
            date_of_birth,
            gender,
            department,
            place_of_assignment,
            lga,
            grade_level,
            step,
            bank_name,
            account_number,
            appointment_date,
            employment_status,
            basic_salary,
            allowances,
            deductions,
            net_salary,
            payment_month
        )
        VALUES (
            %s, %s, %s, %s, %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s, %s, %s, %s, %s
        )
    """

    records = []

    for _, row in dataframe.iterrows():

        records.append((
            row["employee_id"],
            row["employee_name"],
            row["date_of_birth"],
            row["gender"],
            row["department"],
            row["place_of_assignment"],
            row["lga"],
            int(row["grade_level"]),
            int(row["step"]),
            row["bank_name"],
            str(row["account_number"]),
            row["appointment_date"],
            row["employment_status"],
            float(row["basic_salary"]),
            float(row["allowances"]),
            float(row["deductions"]),
            float(row["net_salary"]),
            row["payment_month"]
        ))

    cursor.executemany(query, records)
    connection.commit()

    cursor.close()

    print(f"Payroll imported: {len(records)} records")


def import_nominal_roll(connection, dataframe):
    """
    Import Nominal Roll records into MySQL.
    """

    cursor = connection.cursor()

    query = """
        INSERT INTO nominal_roll (
            employee_id,
            employee_name,
            date_of_birth,
            gender,
            department,
            place_of_assignment,
            lga,
            grade_level,
            step,
            bank_name,
            account_number,
            appointment_date,
            employment_status,
            study_leave_status,
            study_leave_start,
            study_leave_end,
            study_leave_approved
        )
        VALUES (
            %s, %s, %s, %s, %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s, %s, %s, %s
        )
    """

    records = []

    for _, row in dataframe.iterrows():

        study_start = row.get("study_leave_start")
        if pd.isna(study_start):
            study_start = None

        study_end = row.get("study_leave_end")
        if pd.isna(study_end):
            study_end = None

        study_approved = row.get("study_leave_approved")
        if pd.isna(study_approved):
            study_approved = None
        else:
            study_approved = str(study_approved)

        records.append((
            row["employee_id"],
            row["employee_name"],
            row["date_of_birth"],
            row["gender"],
            row["department"],
            row["place_of_assignment"],
            row["lga"],
            int(row["grade_level"]),
            int(row["step"]),
            row["bank_name"],
            str(row["account_number"]),
            row["appointment_date"],
            row["employment_status"],
            row.get("study_leave_status"),
            study_start,
            study_end,
            study_approved
        ))

    cursor.executemany(query, records)
    connection.commit()

    cursor.close()

    print(f"Nominal Roll imported: {len(records)} records")


def import_biometric(connection, dataframe):
    """
    Import Biometric Enrolment records into MySQL.
    """

    cursor = connection.cursor()

    query = """
        INSERT INTO biometric_enrolment (
            employee_id,
            employee_name,
            date_of_birth,
            verification_status,
            verification_date,
            biometric_reference
        )
        VALUES (%s, %s, %s, %s, %s, %s)
    """

    records = []

    for _, row in dataframe.iterrows():

        records.append((
            row["employee_id"],
            row["employee_name"],
            row["date_of_birth"],
            row["verification_status"],
            row["verification_date"],
            row["biometric_reference"]
        ))

    cursor.executemany(query, records)
    connection.commit()

    cursor.close()

    print(f"Biometric records imported: {len(records)}")


def import_state_budget(connection, dataframe):
    """
    Import State Budget records into MySQL.
    """

    cursor = connection.cursor()

    query = """
        INSERT INTO state_budget (
            budget_id,
            government_parastatal,
            budgeted_amount,
            budget_year
        )
        VALUES (%s, %s, %s, %s)
    """

    records = []

    for _, row in dataframe.iterrows():

        records.append((
            row["budget_id"],
            row["government_parastatal"],
            float(row["budgeted_amount"]),
            int(row["budget_year"])
        ))

    cursor.executemany(query, records)
    connection.commit()

    cursor.close()

    print(f"State Budget imported: {len(records)}")


# ============================================================
# MAIN IMPORT PROCESS
# ============================================================

def main():

    print("=" * 60)
    print("PAYROLL AUDIT DATA IMPORT")
    print("=" * 60)

    connection = get_connection()

    if connection is None:
        print("Could not connect to MySQL.")
        return

    try:

        # ----------------------------------------------------
        # PAYROLL
        # ----------------------------------------------------

        payroll_path = os.path.join(
            RAW_DATA_DIR,
            DATASETS["payroll"]
        )

        payroll_df = pd.read_csv(
            payroll_path,
            dtype={"account_number": str}
        )

        import_payroll(connection, payroll_df)


        # ----------------------------------------------------
        # NOMINAL ROLL
        # ----------------------------------------------------

        nominal_path = os.path.join(
            RAW_DATA_DIR,
            DATASETS["nominal_roll"]
        )

        nominal_df = pd.read_csv(
            nominal_path,
            dtype={"account_number": str}
        )

        import_nominal_roll(connection, nominal_df)


        # ----------------------------------------------------
        # BIOMETRIC
        # ----------------------------------------------------

        biometric_path = os.path.join(
            RAW_DATA_DIR,
            DATASETS["biometric_enrolment"]
        )

        biometric_df = pd.read_csv(
            biometric_path
        )

        import_biometric(connection, biometric_df)


        # ----------------------------------------------------
        # STATE BUDGET
        # ----------------------------------------------------

        budget_path = os.path.join(
            RAW_DATA_DIR,
            DATASETS["state_budget"]
        )

        budget_df = pd.read_csv(
            budget_path
        )

        import_state_budget(connection, budget_df)


        print()
        print("=" * 60)
        print("DATA IMPORT COMPLETED SUCCESSFULLY")
        print("=" * 60)

    except Exception as e:

        connection.rollback()

        print()
        print("ERROR DURING IMPORT")
        print(e)

    finally:

        connection.close()

        print("MySQL connection closed.")


# ============================================================
# PROGRAM ENTRY POINT
# ============================================================

if __name__ == "__main__":
    main()
