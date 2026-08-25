import os
import pandas as pd
from database import get_connection
from import_data import (
    import_payroll,
    import_nominal_roll,
    import_biometric,
    import_state_budget
)


# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DATA_DIR = os.path.join(BASE_DIR, "data", "raw")


# ============================================================
# LOAD DATA INTO MYSQL
# ============================================================

def load_data():

    connection = get_connection()

    if connection is None:
        return

    try:

        cursor = connection.cursor()

        print()
        print("=" * 70)
        print("RELOADING PAYROLL AUDIT DATA")
        print("=" * 70)

        cursor.execute("SET FOREIGN_KEY_CHECKS = 0")

        tables = ["payroll", "nominal_roll", "biometric_enrolment", "state_budget"]
        for table in tables:
            print(f"Clearing table: {table}")
            cursor.execute(f"TRUNCATE TABLE `{table}`")

        cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
        connection.commit()
        cursor.close()

        payroll_df = pd.read_csv(
            os.path.join(RAW_DATA_DIR, "payroll.csv"),
            dtype={"account_number": str}
        )
        import_payroll(connection, payroll_df)

        nominal_df = pd.read_csv(
            os.path.join(RAW_DATA_DIR, "nominal_roll.csv"),
            dtype={"account_number": str}
        )
        import_nominal_roll(connection, nominal_df)

        biometric_df = pd.read_csv(
            os.path.join(RAW_DATA_DIR, "biometric_enrolment.csv")
        )
        import_biometric(connection, biometric_df)

        budget_df = pd.read_csv(
            os.path.join(RAW_DATA_DIR, "state_budget.csv")
        )
        import_state_budget(connection, budget_df)

        print()
        print("=" * 70)
        print("DATA RELOAD COMPLETE")
        print("=" * 70)

    except Exception as e:

        connection.rollback()

        print()
        print("ERROR DURING DATA RELOAD:")
        print(e)

    finally:

        connection.close()

        print("MySQL connection closed.")


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    load_data()
