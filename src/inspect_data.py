import os
import pandas as pd


# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

RAW_DATA_DIR = os.path.join(
    BASE_DIR,
    "data",
    "raw"
)


DATASETS = {
    "Payroll": "payroll.csv",
    "Nominal Roll": "nominal_roll.csv",
    "Biometric Enrolment": "biometric_enrolment.csv",
    "State Budget": "state_budget.csv"
}


# ============================================================
# INSPECTION FUNCTION
# ============================================================

def inspect_dataset(dataset_name, filename):

    filepath = os.path.join(
        RAW_DATA_DIR,
        filename
    )

    print("\n")
    print("=" * 80)
    print(f"{dataset_name.upper()}")
    print("=" * 80)

    if not os.path.exists(filepath):
        print(f"ERROR: File not found: {filepath}")
        return

    df = pd.read_csv(filepath,
        dtype={"account_number": "string"}
    )

    # --------------------------------------------------------
    # BASIC INFORMATION
    # --------------------------------------------------------

    print("\n[1] BASIC INFORMATION")

    print(f"File: {filename}")
    print(f"Rows: {len(df):,}")
    print(f"Columns: {len(df.columns)}")

    # --------------------------------------------------------
    # COLUMN NAMES
    # --------------------------------------------------------

    print("\n[2] COLUMNS")

    for column in df.columns:
        print(f"  - {column}")

    # --------------------------------------------------------
    # DATA TYPES
    # --------------------------------------------------------

    print("\n[3] DATA TYPES")

    print(df.dtypes.to_string())

    # --------------------------------------------------------
    # MISSING VALUES
    # --------------------------------------------------------

    print("\n[4] MISSING VALUES")

    missing = df.isnull().sum()

    missing = missing[missing > 0]

    if len(missing) == 0:
        print("  No missing values detected.")
    else:
        for column, count in missing.items():

            percentage = (count / len(df)) * 100

            print(
                f"  {column}: "
                f"{count:,} "
                f"({percentage:.2f}%)"
            )

    # --------------------------------------------------------
    # DUPLICATES
    # --------------------------------------------------------

    print("\n[5] DUPLICATE RECORDS")

    duplicates = df.duplicated().sum()

    print(f"  Duplicate rows: {duplicates:,}")

    # --------------------------------------------------------
    # UNIQUE VALUES
    # --------------------------------------------------------

    print("\n[6] UNIQUE VALUES")

    for column in df.columns:

        unique_count = df[column].nunique()

        print(
            f"  {column}: "
            f"{unique_count:,} unique values"
        )

    # --------------------------------------------------------
    # SAMPLE DATA
    # --------------------------------------------------------

    print("\n[7] SAMPLE RECORDS")

    print(
        df.head(5).to_string(index=False)
    )


# ============================================================
# RUN INSPECTION
# ============================================================

print("=" * 80)
print("PAYROLL AUDIT DATASET INSPECTION")
print("=" * 80)

print(f"\nData directory:")
print(RAW_DATA_DIR)

for dataset_name, filename in DATASETS.items():

    inspect_dataset(
        dataset_name,
        filename
    )

print("\n")
print("=" * 80)
print("DATASET INSPECTION COMPLETE")
print("=" * 80)