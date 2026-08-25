import pandas as pd
from database import get_connection


# ============================================================
# CROSS-DATASET EMPLOYEE RECONCILIATION
# ============================================================

def load_datasets(connection):

    payroll = pd.read_sql(
        "SELECT * FROM payroll",
        connection
    )

    nominal = pd.read_sql(
        "SELECT * FROM nominal_roll",
        connection
    )

    biometric = pd.read_sql(
        "SELECT * FROM biometric_enrolment",
        connection
    )

    return payroll, nominal, biometric


def create_presence_matrix(payroll, nominal, biometric):

    # Get all employee IDs appearing in any dataset
    all_employee_ids = set(
        payroll["employee_id"]
    ) | set(
        nominal["employee_id"]
    ) | set(
        biometric["employee_id"]
    )

    result = pd.DataFrame({
        "employee_id": sorted(all_employee_ids)
    })

    # Determine presence in each dataset
    result["in_payroll"] = result["employee_id"].isin(
        payroll["employee_id"]
    )

    result["in_nominal_roll"] = result["employee_id"].isin(
        nominal["employee_id"]
    )

    result["in_biometric"] = result["employee_id"].isin(
        biometric["employee_id"]
    )

    return result


def classify_records(result):

    def classify(row):

        payroll = row["in_payroll"]
        nominal = row["in_nominal_roll"]
        biometric = row["in_biometric"]

        if payroll and nominal and biometric:
            return "Complete"

        if payroll and nominal and not biometric:
            return "Missing Biometric"

        if payroll and not nominal and not biometric:
            return "Payroll Only - High Risk"

        if payroll and not nominal and biometric:
            return "Payroll + Biometric - No Nominal"

        if not payroll and nominal and biometric:
            return "Nominal + Biometric - No Payroll"

        if not payroll and nominal and not biometric:
            return "Nominal Only"

        if not payroll and not nominal and biometric:
            return "Biometric Only"

        return "Unclassified"

    result["classification"] = result.apply(
        classify,
        axis=1
    )

    return result


def print_summary(result):

    print()
    print("=" * 70)
    print("CROSS-DATASET RECONCILIATION SUMMARY")
    print("=" * 70)

    print(f"Total unique employee IDs: {len(result)}")

    print()
    print("Classification:")
    print("-" * 70)

    counts = result["classification"].value_counts()

    for classification, count in counts.items():
        print(f"{classification:<40} {count:>6}")

    print()
    print("=" * 70)


def save_results(result):

    output_path = (
        "data/processed/employee_presence_matrix.csv"
    )

    result.to_csv(
        output_path,
        index=False
    )

    print(f"Presence matrix saved to: {output_path}")


def main():

    print("=" * 70)
    print("CROSS-DATASET EMPLOYEE RECONCILIATION")
    print("=" * 70)

    connection = get_connection()

    if connection is None:
        print("Could not connect to MySQL.")
        return

    try:

        payroll, nominal, biometric = load_datasets(
            connection
        )

        print()
        print("Datasets loaded successfully.")

        print(f"Payroll records:       {len(payroll)}")
        print(f"Nominal Roll records:  {len(nominal)}")
        print(f"Biometric records:     {len(biometric)}")

        result = create_presence_matrix(
            payroll,
            nominal,
            biometric
        )

        result = classify_records(result)

        print_summary(result)

        save_results(result)

    finally:

        connection.close()

        print("MySQL connection closed.")


if __name__ == "__main__":
    main()