import os
import pandas as pd
from database import get_connection


# ============================================================
# CONFIGURATION
# ============================================================

RAW_DATA_DIR = os.path.join(
    "data",
    "raw"
)


# ============================================================
# DATASET CONFIGURATION
# ============================================================

DATASETS = {
    "nominal_roll": "nominal_roll.csv",
    "payroll": "payroll.csv",
    "biometric_enrolment": "biometric_enrolment.csv",
    "state_budget": "state_budget.csv"
}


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

        # ----------------------------------------------------
        # Disable foreign-key checks temporarily
        # ----------------------------------------------------

        cursor.execute(
            "SET FOREIGN_KEY_CHECKS = 0"
        )

        # ----------------------------------------------------
        # Clear existing data
        # ----------------------------------------------------

        for table in DATASETS:

            print(
                f"Clearing table: {table}"
            )

            cursor.execute(
                f"TRUNCATE TABLE `{table}`"
            )

        # ----------------------------------------------------
        # Load each CSV
        # ----------------------------------------------------

        for table, filename in DATASETS.items():

            filepath = os.path.join(
                RAW_DATA_DIR,
                filename
            )

            print()
            print(
                f"Loading {filename}..."
            )

            if not os.path.exists(filepath):

                print(
                    f"WARNING: File not found: {filepath}"
                )

                continue

            df = pd.read_csv(filepath)

            columns = list(df.columns)

            column_names = ", ".join(
                f"`{column}`"
                for column in columns
            )

            placeholders = ", ".join(
                ["%s"] * len(columns)
            )

            query = f"""
                INSERT INTO `{table}`
                ({column_names})
                VALUES ({placeholders})
            """

            records = []

            for _, row in df.iterrows():

                record = tuple(
                    None if pd.isna(value)
                    else value
                    for value in row
                )

                records.append(record)

            cursor.executemany(
                query,
                records
            )

            print(
                f"Inserted {len(records)} records."
            )

        # ----------------------------------------------------
        # Restore foreign-key checks
        # ----------------------------------------------------

        cursor.execute(
            "SET FOREIGN_KEY_CHECKS = 1"
        )

        connection.commit()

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

        cursor.close()
        connection.close()

        print("MySQL connection closed.")


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    load_data()