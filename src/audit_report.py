import os
import pandas as pd
from database import get_connection


# ============================================================
# FINAL PAYROLL AUDIT REPORT
# ============================================================

def load_csv(filename):
    path = os.path.join(
        "data",
        "processed",
        filename
    )

    if not os.path.exists(path):
        return pd.DataFrame()

    return pd.read_csv(path)


def main():

    print("=" * 70)
    print("FINAL PAYROLL AUDIT REPORT")
    print("=" * 70)

    connection = get_connection()

    if connection is None:
        print("Could not connect to MySQL.")
        return

    try:

        # ====================================================
        # BASIC DATASET COUNTS
        # ====================================================

        nominal = pd.read_sql(
            "SELECT * FROM nominal_roll",
            connection
        )

        payroll = pd.read_sql(
            "SELECT * FROM payroll",
            connection
        )

        biometric = pd.read_sql(
            "SELECT * FROM biometric_enrolment",
            connection
        )

        budget = pd.read_sql(
            "SELECT * FROM state_budget",
            connection
        )

        # ====================================================
        # LOAD AUDIT FINDINGS
        # ====================================================

        inactive = load_csv(
            "inactive_but_paid.csv"
        )

        multiple = load_csv(
            "multiple_payroll_points.csv"
        )

        duplicate = load_csv(
            "duplicate_bank_accounts.csv"
        )

        cross_dataset = load_csv(
            "cross_dataset_absence.csv"
        )

        salary = load_csv(
            "salary_anomalies.csv"
        )

        financial = load_csv(
            "financial_exposure.csv"
        )

        # ====================================================
        # FINANCIAL CALCULATIONS
        # ====================================================

        total_budget = budget[
            "budgeted_amount"
        ].sum()

        monthly_payroll = payroll[
            "net_salary"
        ].sum()

        annualized_payroll = monthly_payroll * 12

        total_salary_excess = (
            salary["salary_difference"].sum()
            if len(salary) > 0
            else 0
        )

        inactive_exposure = (
            inactive["net_salary"].sum()
            if len(inactive) > 0
            else 0
        )

        # ====================================================
        # CROSS-DATASET COUNTS
        # ====================================================

        ghost_workers = 0
        missing_biometric = 0

        if len(cross_dataset) > 0:

            ghost_workers = len(
                cross_dataset[
                    cross_dataset["classification"]
                    == "Payroll Only - High Risk"
                ]
            )

            missing_biometric = len(
                cross_dataset[
                    cross_dataset["classification"]
                    == "Missing Biometric"
                ]
            )

        # ====================================================
        # REPORT
        # ====================================================

        print()
        print("=" * 70)
        print("1. DATASET OVERVIEW")
        print("=" * 70)

        print(
            f"Nominal Roll records:       {len(nominal):,}"
        )

        print(
            f"Payroll records:            {len(payroll):,}"
        )

        print(
            f"Biometric records:          {len(biometric):,}"
        )

        print(
            f"State Budget records:       {len(budget):,}"
        )

        print()
        print("=" * 70)
        print("2. FINANCIAL OVERVIEW")
        print("=" * 70)

        print(
            f"Total state budget:         "
            f"₦{total_budget:,.2f}"
        )

        print(
            f"Monthly net payroll:        "
            f"₦{monthly_payroll:,.2f}"
        )

        print(
            f"Annualized net payroll:     "
            f"₦{annualized_payroll:,.2f}"
        )

        print(
            f"Budget remaining:           "
            f"₦{total_budget - annualized_payroll:,.2f}"
        )

        payroll_percentage = (
            annualized_payroll / total_budget * 100
            if total_budget > 0
            else 0
        )

        print(
            f"Annualized Payroll % Budget: "
            f"{payroll_percentage:.2f}%"
        )

        print()
        print("=" * 70)
        print("3. AUDIT EXCEPTIONS")
        print("=" * 70)

        print(
            f"Inactive employees paid:    "
            f"{len(inactive):,}"
        )

        print(
            f"Multiple payroll points:    "
            f"{len(multiple):,}"
        )

        print(
            f"Duplicate bank accounts:    "
            f"{len(duplicate):,}"
        )

        print(
            f"Missing biometric records:  "
            f"{missing_biometric:,}"
        )

        print(
            f"Ghost-worker candidates:    "
            f"{ghost_workers:,}"
        )

        print(
            f"Salary anomalies:           "
            f"{len(salary):,}"
        )

        print()
        print("=" * 70)
        print("4. FINANCIAL EXCEPTIONS")
        print("=" * 70)

        print(
            f"Inactive employees' payroll:"
            f" ₦{inactive_exposure:,.2f}"
        )

        print(
            f"Salary excess detected:      "
            f"₦{total_salary_excess:,.2f}"
        )

        if len(financial) > 0:

            print(
                f"Employees with financial "
                f"exceptions:                "
                f"{len(financial):,}"
            )

            print(
                f"Potential financial exposure:"
                f" ₦{financial['financial_exposure'].sum():,.2f}"
            )

        print()
        print("=" * 70)
        print("5. BUDGET STATUS")
        print("=" * 70)

        budget_status = pd.read_sql(
            """
            SELECT
                b.government_parastatal,
                b.budgeted_amount,
                COALESCE(
                    SUM(p.net_salary),
                    0
                ) AS monthly_payroll,

                COALESCE(
                    SUM(p.net_salary),
                    0
                ) * 12 AS annualized_payroll,

                b.budgeted_amount -
                (COALESCE(
                    SUM(p.net_salary),
                    0
                ) * 12) AS variance

            FROM state_budget b

            LEFT JOIN payroll p
                ON b.government_parastatal =
                   p.department

            GROUP BY
                b.government_parastatal,
                b.budgeted_amount

            ORDER BY
                b.government_parastatal
            """,
            connection
        )

        budget_status["status"] = (
            budget_status["variance"]
            .apply(
                lambda x:
                    "OVER BUDGET"
                    if x < 0
                    else "WITHIN BUDGET"
            )
        )

        print(
            budget_status.to_string(
                index=False
            )
        )

        print()
        print("=" * 70)
        print("AUDIT REPORT COMPLETE")
        print("=" * 70)

        # ====================================================
        # SAVE FINAL SUMMARY
        # ====================================================

        summary = pd.DataFrame({
            "metric": [
                "Nominal Roll Records",
                "Payroll Records",
                "Biometric Records",
                "State Budget Records",
                "Total State Budget",
                "Monthly Net Payroll",
                "Annualized Net Payroll",
                "Budget Remaining",
                "Annualized Payroll Percentage of Budget",
                "Inactive Employees Paid",
                "Multiple Payroll Points",
                "Duplicate Bank Accounts",
                "Missing Biometric Records",
                "Ghost Worker Candidates",
                "Salary Anomalies",
                "Salary Excess Detected",
                "Employees With Financial Exceptions"
            ],

            "value": [
                len(nominal),
                len(payroll),
                len(biometric),
                len(budget),
                total_budget,
                monthly_payroll,
                annualized_payroll,
                total_budget - annualized_payroll,
                payroll_percentage,
                len(inactive),
                len(multiple),
                len(duplicate),
                missing_biometric,
                ghost_workers,
                len(salary),
                total_salary_excess,
                len(financial)
            ]
        })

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
            "final_audit_summary.csv"
        )

        summary.to_csv(
            output_file,
            index=False
        )

        print()
        print(
            f"Final summary saved to: "
            f"{output_file}"
        )

    except Exception as e:

        print()
        print("ERROR:")
        print(e)

    finally:

        connection.close()

        print(
            "MySQL connection closed."
        )


if __name__ == "__main__":
    main()
