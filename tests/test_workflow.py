import os
import sys
import unittest
from pathlib import Path

# Setup Path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Ensure that the tests package is importable
TESTS_DIR = PROJECT_ROOT / "tests"
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from tests.test_cases import TestInvoiceReconciliationE2E, IS_MOCK, ensure_test_data

def run_standalone_demo():
    print("\n" + "="*80)
    print("RUNNING STANDALONE WORKFLOW DEMO")
    print("="*80)
    
    # Ensure test data exists
    ensure_test_data()
    
    # We will use either Mock or Prod workflow depending on environment
    if IS_MOCK:
        from tests.mock_workflow import run_workflow_mock, MockERP
        erp = MockERP()
        workflow_fn = run_workflow_mock
        mode_str = "MOCK MODE"
    else:
        try:
            from src.workflow import run_workflow
            from src.erp_server import MockERP as ProdERP
            erp = ProdERP()
            workflow_fn = run_workflow
            mode_str = "STANDARD MODE (PRODUCTION)"
        except ImportError:
            print("[INFO] Production workflow/agents not importable.")
            print("Cannot run standard standalone demo because production is not implemented yet.")
            print("To run the demo in Mock Mode, set environment variable MOCK_WORKFLOW=true.")
            print("="*80 + "\n")
            return False
            
    print(f"Active Mode: {mode_str}")
    
    # Happy Path Run
    happy_path = PROJECT_ROOT / "data" / "happy_path_invoice.txt"
    print(f"\n1. Executing Happy Path: Processing {happy_path.name}")
    try:
        happy_report = workflow_fn(happy_path, erp)
        print("   Result Status:", happy_report.get("status"))
        print("   RUC Extracted:", happy_report.get("extracted_data", {}).get("provider_ruc"))
        print("   PO Reference :", happy_report.get("extracted_data", {}).get("po_reference"))
        print("   Invoice Amt  :", happy_report.get("extracted_data", {}).get("invoice_amount"))
        print("   Matched      :", happy_report.get("validation_result", {}).get("matched"))
        print("   Approved     :", happy_report.get("approval_decision", {}).get("approved"))
        print("   Decision Act :", happy_report.get("approval_decision", {}).get("action"))
    except Exception as e:
        print(f"   [ERROR] Happy path execution failed: {e}")
        
    # Discrepancy Path Run
    disc_path = PROJECT_ROOT / "data" / "amount_discrepancy_invoice.txt"
    print(f"\n2. Executing Discrepancy Path: Processing {disc_path.name}")
    try:
        disc_report = workflow_fn(disc_path, erp)
        print("   Result Status:", disc_report.get("status"))
        print("   RUC Extracted:", disc_report.get("extracted_data", {}).get("provider_ruc"))
        print("   PO Reference :", disc_report.get("extracted_data", {}).get("po_reference"))
        print("   Invoice Amt  :", disc_report.get("extracted_data", {}).get("invoice_amount"))
        print("   Matched      :", disc_report.get("validation_result", {}).get("matched"))
        print("   Approved     :", disc_report.get("approval_decision", {}).get("approved"))
        print("   Decision Act :", disc_report.get("approval_decision", {}).get("action"))
        if disc_report.get("approval_decision", {}).get("email_draft"):
            print("   Email Draft Generated (first lines):")
            draft_lines = disc_report["approval_decision"]["email_draft"].split("\n")
            for line in draft_lines[:5]:
                print(f"     | {line}")
    except Exception as e:
        print(f"   [ERROR] Discrepancy path execution failed: {e}")
        
    print("="*80 + "\n")
    return True

def run_test_suite():
    print("="*80)
    print("RUNNING 49 E2E TEST CASES")
    print(f"Active Mode: {'MOCK MODE' if IS_MOCK else 'STANDARD MODE (PRODUCTION)'}")
    print("="*80)
    
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestInvoiceReconciliationE2E)
    
    runner = unittest.TextTestRunner(verbosity=1)
    result = runner.run(suite)
    
    print("\n" + "="*80)
    print("E2E TEST RUN REPORT SUMMARY")
    print("="*80)
    total_run = result.testsRun
    failures_count = len(result.failures)
    errors_count = len(result.errors)
    skipped_count = len(result.skipped)
    passed_count = total_run - failures_count - errors_count - skipped_count
    
    print(f"Total Tests Run: {total_run}")
    print(f"Passed:          {passed_count}")
    print(f"Failed:          {failures_count}")
    print(f"Errors:          {errors_count}")
    print(f"Skipped:         {skipped_count}")
    print("-"*80)
    
    if failures_count > 0 or errors_count > 0:
        print("[RESULT] TEST SUITE FAILED")
        for failure in result.failures:
            print(f"  - FAILURE in {failure[0].id()}:")
            tb_lines = failure[1].strip().split('\n')
            print(f"    {tb_lines[-1]}")
        for error in result.errors:
            print(f"  - ERROR in {error[0].id()}:")
            tb_lines = error[1].strip().split('\n')
            print(f"    {tb_lines[-1]}")
        print("="*80)
        sys.exit(1)
    else:
        print("[RESULT] TEST SUITE PASSED")
        print("="*80)
        sys.exit(0)

if __name__ == '__main__':
    # Run the demo first
    run_standalone_demo()
    # Run the test suite
    run_test_suite()
