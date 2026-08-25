import os
import sys

# Ensure src/ directory is in Python path
sys.path.insert(0, os.path.abspath("src"))

from generate_data import main as generate_data_main
from load_data import load_data
from reconciliation import main as reconciliation_main
from audit_rules import main as audit_rules_main
from audit_report import main as audit_report_main


def run_pipeline():
    print("=" * 80)
    print("PAYROLL AUDIT SYSTEM — FULL END-TO-END AUDIT PIPELINE")
    print("=" * 80)

    print("\n[STEP 1] Generating synthetic raw data with controlled anomalies...")
    generate_data_main()

    print("\n[STEP 2] Loading raw CSV datasets into MySQL database...")
    load_data()

    print("\n[STEP 3] Performing cross-dataset reconciliation and employee matrix mapping...")
    reconciliation_main()

    print("\n[STEP 4] Executing Audit Rules 001 through 011...")
    audit_rules_main()

    print("\n[STEP 5] Generating final audit report and financial exposure summary...")
    audit_report_main()

    print("\n" + "=" * 80)
    print("PIPELINE EXECUTION COMPLETE")
    print("=" * 80)


if __name__ == "__main__":
    run_pipeline()
