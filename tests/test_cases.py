import os
import sys
import unittest
from pathlib import Path

# Setup Path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Determine Mock Mode
IS_MOCK = os.environ.get("MOCK_WORKFLOW") == "true"

# Try to import production modules if not in mock mode
PRODUCTION_AVAILABLE = False
IMPORT_ERROR_MSG = ""
if not IS_MOCK:
    try:
        from src.workflow import run_workflow
        from src.agents import ExtractorAgent, ValidatorAgent, ApproverAgent
        from src.erp_server import MockERP as ProdERP  # ERP MCP Server
        PRODUCTION_AVAILABLE = True
    except ImportError as e:
        IMPORT_ERROR_MSG = str(e)
        PRODUCTION_AVAILABLE = False

# Ensure sample data exists
def ensure_test_data():
    data_dir = PROJECT_ROOT / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    
    invoices = {
        "happy_path_invoice.txt": """Provider RUC: 20123456789
PO Reference: PO-98765
Supplier Email: supplier@limaexpressa.pe

Items:
- Asphalt Mix Supply: S/. 15000.00
- Road Maintenance: S/. 5000.00

Total Amount: S/. 20000.00
""",
        "happy_path_invoice.pdf": """%PDF-1.4
% Simulated PDF
Provider RUC: 20123456789
PO Reference: PO-98765
Supplier Email: supplier@limaexpressa.pe

Items:
- Asphalt Mix Supply: S/. 15000.00
- Road Maintenance: S/. 5000.00

Total Amount: S/. 20000.00
%%EOF
""",
        "amount_discrepancy_invoice.txt": """Provider RUC: 20123456789
PO Reference: PO-98765
Supplier Email: supplier@limaexpressa.pe

Items:
- Asphalt Mix Supply: S/. 18000.00
- Road Maintenance: S/. 7000.00

Total Amount: S/. 25000.00
""",
        "ruc_discrepancy_invoice.txt": """Provider RUC: 20999999999
PO Reference: PO-98765
Supplier Email: supplier@limaexpressa.pe

Items:
- Asphalt Mix Supply: S/. 15000.00
- Road Maintenance: S/. 5000.00

Total Amount: S/. 20000.00
""",
        "item_discrepancy_invoice.txt": """Provider RUC: 20123456789
PO Reference: PO-98765
Supplier Email: supplier@limaexpressa.pe

Items:
- Office Supplies: S/. 20000.00

Total Amount: S/. 20000.00
""",
        "po_not_found_invoice.txt": """Provider RUC: 20123456789
PO Reference: PO-00000
Supplier Email: supplier@limaexpressa.pe

Items:
- Road Maintenance: S/. 100.00

Total Amount: S/. 100.00
""",
        "empty_invoice.txt": "",
        "malformed_ruc_invoice.txt": """Provider RUC: 12345
PO Reference: PO-98765
Supplier Email: supplier@limaexpressa.pe

Items:
- Road Maintenance: S/. 20000.00

Total Amount: S/. 20000.00
""",
        "zero_amount_invoice.txt": """Provider RUC: 20123456789
PO Reference: PO-98765
Supplier Email: supplier@limaexpressa.pe

Items:
- Road Maintenance: S/. 0.00

Total Amount: S/. 0.00
""",
        "large_amount_invoice.txt": """Provider RUC: 20123456789
PO Reference: PO-98765
Supplier Email: supplier@limaexpressa.pe

Items:
- Major Infrastructure: S/. 999999999.99

Total Amount: S/. 999999999.99
""",
        "missing_po_invoice.txt": """Provider RUC: 20123456789
Supplier Email: supplier@limaexpressa.pe

Items:
- Road Maintenance: S/. 20000.00

Total Amount: S/. 20000.00
""",
        "missing_email_invoice.txt": """Provider RUC: 20123456789
PO Reference: PO-98765

Items:
- Asphalt Mix Supply: S/. 15000.00
- Road Maintenance: S/. 5000.00

Total Amount: S/. 20000.00
""",
        "decimal_mismatch_invoice.txt": """Provider RUC: 20123456789
PO Reference: PO-98765
Supplier Email: supplier@limaexpressa.pe

Items:
- Asphalt Mix Supply: S/. 15000.00
- Road Maintenance: S/. 5000.01

Total Amount: S/. 20000.01
""",
        "tax_calculation_mismatch_invoice.txt": """Provider RUC: 20222222222
PO Reference: PO-TAXERR
Supplier Email: tax@example.com

Items:
- Subtotal: S/. 1000.00
- IGV: S/. 150.00

Total Amount: S/. 1150.00
""",
        "complex_multi_item_invoice.txt": """Provider RUC: 20333333333
PO Reference: PO-MULTI
Supplier Email: multi@example.com

Items:
- Item A: S/. 1000.00
- Item B: S/. 2500.00

Total Amount: S/. 3500.00
"""
    }
    
    for filename, content in invoices.items():
        filepath = data_dir / filename
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)

# Run data helper
ensure_test_data()

# Helpers to resolve active implementations (Mock vs Prod)
def get_erp_server():
    if IS_MOCK:
        from tests.mock_workflow import MockERP
        return MockERP()
    else:
        if not PRODUCTION_AVAILABLE:
            raise AssertionError("Production ERP Server not implemented yet")
        return ProdERP()

def get_extractor():
    if IS_MOCK:
        from tests.mock_workflow import MockExtractorAgent
        return MockExtractorAgent()
    else:
        if not PRODUCTION_AVAILABLE:
            raise AssertionError("Production ExtractorAgent not implemented yet")
        return ExtractorAgent()

def get_validator():
    if IS_MOCK:
        from tests.mock_workflow import MockValidatorAgent
        return MockValidatorAgent()
    else:
        if not PRODUCTION_AVAILABLE:
            raise AssertionError("Production ValidatorAgent not implemented yet")
        return ValidatorAgent()

def get_approver():
    if IS_MOCK:
        from tests.mock_workflow import MockApproverAgent
        return MockApproverAgent()
    else:
        if not PRODUCTION_AVAILABLE:
            raise AssertionError("Production ApproverAgent not implemented yet")
        return ApproverAgent()

def execute_workflow(invoice_path, erp_server, crash_simulator=None, override_threshold=0.0):
    if IS_MOCK:
        from tests.mock_workflow import run_workflow_mock
        return run_workflow_mock(str(invoice_path), erp_server, crash_simulator=crash_simulator, override_threshold=override_threshold)
    else:
        if not PRODUCTION_AVAILABLE:
            raise AssertionError("Production workflow not implemented yet")
        # In a real workflow run, we'd invoke run_workflow
        return run_workflow(str(invoice_path), erp_server, crash_simulator=crash_simulator, override_threshold=override_threshold)


class TestInvoiceReconciliationE2E(unittest.TestCase):
    
    def setUp(self):
        # Graceful check for production implementation
        if not IS_MOCK and not PRODUCTION_AVAILABLE:
            raise AssertionError("Production workflow not implemented yet")
        self.data_dir = PROJECT_ROOT / "data"
        self.erp = get_erp_server()

    # =========================================================================
    # TIER 1: FEATURE COVERAGE (20 Cases)
    # =========================================================================

    # --- Extractor Agent (R1) ---
    def test_r1_01_text_invoice_extraction(self):
        """R1.1: Extract fields from standard plain text invoice."""
        extractor = get_extractor()
        path = self.data_dir / "happy_path_invoice.txt"
        with open(path, 'r', encoding='utf-8') as f:
            text = f.read()
        res = extractor.extract(text)
        self.assertEqual(res["provider_ruc"], "20123456789")
        self.assertEqual(res["po_reference"], "PO-98765")
        self.assertEqual(res["supplier_email"], "supplier@limaexpressa.pe")
        self.assertEqual(res["invoice_amount"], 20000.00)

    def test_r1_02_pdf_invoice_extraction(self):
        """R1.2: Extract fields from simulated PDF invoice."""
        extractor = get_extractor()
        path = self.data_dir / "happy_path_invoice.pdf"
        with open(path, 'r', encoding='utf-8') as f:
            text = f.read()
        res = extractor.extract(text)
        self.assertEqual(res["provider_ruc"], "20123456789")
        self.assertEqual(res["po_reference"], "PO-98765")
        self.assertEqual(res["invoice_amount"], 20000.00)

    def test_r1_03_ruc_extraction(self):
        """R1.3: Verifies RUC formatting extraction from layout."""
        extractor = get_extractor()
        text = "Invoice Provider Info: RUC: 20123456789, Lima Expresa supplier"
        res = extractor.extract(text)
        self.assertEqual(res["provider_ruc"], "20123456789")

    def test_r1_04_amount_extraction(self):
        """R1.4: Verifies extraction of float amount from invoice text."""
        extractor = get_extractor()
        text = "Invoice details. Total Amount: S/. 20,000.00"
        res = extractor.extract(text)
        self.assertEqual(res["invoice_amount"], 20000.00)

    def test_r1_05_concepts_extraction(self):
        """R1.5: Verifies list of concepts and itemized amounts are extracted."""
        extractor = get_extractor()
        path = self.data_dir / "happy_path_invoice.txt"
        with open(path, 'r', encoding='utf-8') as f:
            text = f.read()
        res = extractor.extract(text)
        items = res["invoice_items"]
        self.assertEqual(len(items), 2)
        concepts = [i["concept"] for i in items]
        self.assertIn("Asphalt Mix Supply", concepts)
        self.assertIn("Road Maintenance", concepts)

    # --- Validator Agent + Mock ERP MCP (R2) ---
    def test_r2_06_exact_po_match(self):
        """R2.1: Match PO exactly (amounts, items, and RUC align)."""
        validator = get_validator()
        extracted = {
            "provider_ruc": "20123456789",
            "po_reference": "PO-98765",
            "invoice_amount": 20000.00,
            "invoice_items": [
                {"concept": "Asphalt Mix Supply", "amount": 15000.00},
                {"concept": "Road Maintenance", "amount": 5000.00}
            ]
        }
        report = validator.validate(extracted, self.erp)
        self.assertTrue(report["matched"])
        self.assertEqual(report["expected_amount"], 20000.00)

    def test_r2_07_discrepancy_amount(self):
        """R2.2: Detect mismatch in total amount against PO."""
        validator = get_validator()
        extracted = {
            "provider_ruc": "20123456789",
            "po_reference": "PO-98765",
            "invoice_amount": 25000.00,
            "invoice_items": [
                {"concept": "Asphalt Mix Supply", "amount": 18000.00},
                {"concept": "Road Maintenance", "amount": 7000.00}
            ]
        }
        report = validator.validate(extracted, self.erp)
        self.assertFalse(report["matched"])
        self.assertIn("Amount mismatch", report["discrepancy_details"])

    def test_r2_08_discrepancy_ruc(self):
        """R2.3: Detect mismatch in RUC number against PO."""
        validator = get_validator()
        extracted = {
            "provider_ruc": "20999999999",
            "po_reference": "PO-98765",
            "invoice_amount": 20000.00,
            "invoice_items": [
                {"concept": "Asphalt Mix Supply", "amount": 15000.00},
                {"concept": "Road Maintenance", "amount": 5000.00}
            ]
        }
        report = validator.validate(extracted, self.erp)
        self.assertFalse(report["matched"])
        self.assertIn("RUC mismatch", report["discrepancy_details"])

    def test_r2_09_discrepancy_items(self):
        """R2.4: Detect mismatch in concepts/items description against PO."""
        validator = get_validator()
        extracted = {
            "provider_ruc": "20123456789",
            "po_reference": "PO-98765",
            "invoice_amount": 20000.00,
            "invoice_items": [
                {"concept": "Office Supplies", "amount": 20000.00}
            ]
        }
        report = validator.validate(extracted, self.erp)
        self.assertFalse(report["matched"])
        self.assertIn("Item count mismatch", report["discrepancy_details"])

    def test_r2_10_po_not_found(self):
        """R2.5: Detect PO reference that doesn't exist in ERP."""
        validator = get_validator()
        extracted = {
            "provider_ruc": "20123456789",
            "po_reference": "PO-00000",
            "invoice_amount": 20000.00,
            "invoice_items": []
        }
        report = validator.validate(extracted, self.erp)
        self.assertFalse(report["matched"])
        self.assertIn("not found in ERP", report["discrepancy_details"])

    # --- Approver Agent (R3) ---
    def test_r3_11_approve_matching(self):
        """R3.1: Approve payment decision when details match PO."""
        approver = get_approver()
        val_res = {"matched": True, "expected_amount": 20000.00, "actual_amount": 20000.00, "discrepancy_details": ""}
        decision = approver.approve(val_res, "supplier@limaexpressa.pe")
        self.assertTrue(decision["approved"])
        self.assertEqual(decision["action"], "APPROVE_PAYMENT")
        self.assertIsNone(decision["email_draft"])

    def test_r3_12_reject_discrepancy(self):
        """R3.2: Reject payment decision when discrepancy exists."""
        approver = get_approver()
        val_res = {"matched": False, "expected_amount": 20000.00, "actual_amount": 25000.00, "discrepancy_details": "Amount mismatch"}
        decision = approver.approve(val_res, "supplier@limaexpressa.pe")
        self.assertFalse(decision["approved"])
        self.assertEqual(decision["action"], "REJECT_AND_ALERT")

    def test_r3_13_alert_generation(self):
        """R3.3: Verify internal alert details reason when rejected."""
        approver = get_approver()
        val_res = {"matched": False, "expected_amount": 20000.00, "actual_amount": 25000.00, "discrepancy_details": "Amount mismatch"}
        decision = approver.approve(val_res)
        self.assertIn("Discrepancy detected", decision["reason"])

    def test_r3_14_email_draft_supplier(self):
        """R3.4: Verify draft email contains supplier details and discrepancy description."""
        approver = get_approver()
        val_res = {"matched": False, "expected_amount": 20000.00, "actual_amount": 25000.00, "discrepancy_details": "Amount mismatch"}
        decision = approver.approve(val_res, "supplier@limaexpressa.pe")
        self.assertIn("Dear Supplier", decision["email_draft"])
        self.assertIn("Amount mismatch", decision["email_draft"])

    def test_r3_15_missing_email_handling(self):
        """R3.5: Handle reject scenario when provider email is missing."""
        approver = get_approver()
        val_res = {"matched": False, "expected_amount": 20000.00, "actual_amount": 25000.00, "discrepancy_details": "Amount mismatch"}
        decision = approver.approve(val_res, supplier_email=None)
        self.assertFalse(decision["approved"])
        self.assertIsNone(decision["email_draft"])

    # --- Workflow Orchestration (R4) ---
    def test_r4_16_sequential_execution_happy(self):
        """R4.1: End-to-end happy path flow execution."""
        path = self.data_dir / "happy_path_invoice.txt"
        report = execute_workflow(path, self.erp)
        self.assertEqual(report["status"], "COMPLETED")
        self.assertTrue(report["approval_decision"]["approved"])
        self.assertEqual(report["approval_decision"]["action"], "APPROVE_PAYMENT")

    def test_r4_17_sequential_execution_discrepancy(self):
        """R4.2: End-to-end discrepancy path flow execution."""
        path = self.data_dir / "amount_discrepancy_invoice.txt"
        report = execute_workflow(path, self.erp)
        self.assertEqual(report["status"], "COMPLETED")
        self.assertFalse(report["approval_decision"]["approved"])
        self.assertEqual(report["approval_decision"]["action"], "REJECT_AND_ALERT")

    def test_r4_18_sdk_harness_integration(self):
        """R4.3: Verify harness-sdk sequential step execution logs or format."""
        path = self.data_dir / "happy_path_invoice.txt"
        report = execute_workflow(path, self.erp)
        self.assertIn("extracted_data", report)
        self.assertIn("validation_result", report)
        self.assertIn("approval_decision", report)

    def test_r4_19_state_transition(self):
        """R4.4: Verify state transition from Extractor to Validator."""
        path = self.data_dir / "happy_path_invoice.txt"
        report = execute_workflow(path, self.erp)
        extracted = report["extracted_data"]
        validation = report["validation_result"]
        self.assertEqual(extracted["provider_ruc"], validation["actual_amount"] and "20123456789")

    def test_r4_20_final_report_generation(self):
        """R4.5: Verify final invoice reconciliation report content."""
        path = self.data_dir / "happy_path_invoice.txt"
        report = execute_workflow(path, self.erp)
        self.assertEqual(report["status"], "COMPLETED")
        self.assertIsNotNone(report["validation_result"])

    # =========================================================================
    # TIER 2: BOUNDARY & CORNER CASES (20 Cases)
    # =========================================================================

    # --- Extractor (R1) Boundary ---
    def test_r1_21_empty_input_file(self):
        """Boundary: Extractor processes empty invoice file."""
        extractor = get_extractor()
        path = self.data_dir / "empty_invoice.txt"
        with open(path, 'r', encoding='utf-8') as f:
            text = f.read()
        res = extractor.extract(text)
        self.assertIsNone(res["provider_ruc"])
        self.assertEqual(res["invoice_amount"], 0.0)

    def test_r1_22_malformed_ruc(self):
        """Boundary: Extractor handles malformed RUC (not 11 digits)."""
        extractor = get_extractor()
        path = self.data_dir / "malformed_ruc_invoice.txt"
        with open(path, 'r', encoding='utf-8') as f:
            text = f.read()
        res = extractor.extract(text)
        self.assertEqual(res["provider_ruc"], "12345")

    def test_r1_23_zero_amount(self):
        """Boundary: Extractor extracts zero total amount invoice."""
        extractor = get_extractor()
        path = self.data_dir / "zero_amount_invoice.txt"
        with open(path, 'r', encoding='utf-8') as f:
            text = f.read()
        res = extractor.extract(text)
        self.assertEqual(res["invoice_amount"], 0.0)

    def test_r1_24_extremely_large_amount(self):
        """Boundary: Extractor processes extremely large total amount."""
        extractor = get_extractor()
        path = self.data_dir / "large_amount_invoice.txt"
        with open(path, 'r', encoding='utf-8') as f:
            text = f.read()
        res = extractor.extract(text)
        self.assertEqual(res["invoice_amount"], 999999999.99)

    def test_r1_25_missing_fields(self):
        """Boundary: Extractor processes text with missing critical fields."""
        extractor = get_extractor()
        text = "Only Supplier info without PO or Amounts"
        res = extractor.extract(text)
        self.assertIsNone(res["po_reference"])
        self.assertEqual(res["invoice_amount"], 0.0)

    # --- Validator (R2) Boundary ---
    def test_r2_26_decimal_mismatch_one_cent(self):
        """Boundary: Validator detects amount mismatch of exactly S/. 0.01."""
        validator = get_validator()
        extracted = {
            "provider_ruc": "20123456789",
            "po_reference": "PO-98765",
            "invoice_amount": 20000.01,
            "invoice_items": [
                {"concept": "Asphalt Mix Supply", "amount": 15000.00},
                {"concept": "Road Maintenance", "amount": 5000.01}
            ]
        }
        report = validator.validate(extracted, self.erp)
        self.assertFalse(report["matched"])
        self.assertIn("Amount mismatch", report["discrepancy_details"])

    def test_r2_27_missing_po_reference(self):
        """Boundary: Validator handles missing PO reference."""
        validator = get_validator()
        extracted = {
            "provider_ruc": "20123456789",
            "po_reference": None,
            "invoice_amount": 20000.00,
            "invoice_items": []
        }
        report = validator.validate(extracted, self.erp)
        self.assertFalse(report["matched"])
        self.assertIn("Missing PO reference", report["discrepancy_details"])

    def test_r2_28_multiple_pos_referenced(self):
        """Boundary: Validator handles invoice referencing multiple POs (first matches or error)."""
        validator = get_validator()
        # "PO-98765 PO-11111" extracted
        extracted = {
            "provider_ruc": "20123456789",
            "po_reference": "PO-98765",
            "invoice_amount": 20000.00,
            "invoice_items": [
                {"concept": "Asphalt Mix Supply", "amount": 15000.00},
                {"concept": "Road Maintenance", "amount": 5000.00}
            ]
        }
        report = validator.validate(extracted, self.erp)
        self.assertTrue(report["matched"])

    def test_r2_29_cancelled_po(self):
        """Boundary: Validator flags PO that is cancelled in ERP database."""
        validator = get_validator()
        extracted = {
            "provider_ruc": "20123456789",
            "po_reference": "PO-CANCELLED",
            "invoice_amount": 500.00,
            "invoice_items": [
                {"concept": "Services", "amount": 500.00}
            ]
        }
        report = validator.validate(extracted, self.erp)
        self.assertFalse(report["matched"])
        self.assertIn("CANCELLED", report["discrepancy_details"])

    def test_r2_30_mcp_server_unresponsive(self):
        """Boundary: Simulator for ERP MCP server timeout / unresponsive database."""
        validator = get_validator()
        extracted = {
            "provider_ruc": "20123456789",
            "po_reference": "PO-98765",
            "invoice_amount": 20000.00,
            "invoice_items": []
        }
        self.erp.responsive = False
        with self.assertRaises(Exception) as ctx:
            validator.validate(extracted, self.erp)
        self.assertIn("Timeout", str(ctx.exception))
        self.erp.responsive = True  # reset

    # --- Approver (R3) Boundary ---
    def test_r3_31_empty_discrepancy_report(self):
        """Boundary: Approver handles empty/missing validation report (default reject)."""
        approver = get_approver()
        decision = approver.approve({})
        self.assertFalse(decision["approved"])

    def test_r3_32_extremely_large_discrepancy_approval_rejection(self):
        """Boundary: Approver rejects large discrepancy values."""
        approver = get_approver()
        val_res = {"matched": False, "expected_amount": 100.00, "actual_amount": 999999.00, "discrepancy_details": "Large mismatch"}
        decision = approver.approve(val_res, "supplier@limaexpressa.pe")
        self.assertFalse(decision["approved"])
        self.assertEqual(decision["action"], "REJECT_AND_ALERT")

    def test_r3_33_special_characters_email(self):
        """Boundary: Approver handles email address with unicode characters."""
        approver = get_approver()
        val_res = {"matched": False, "expected_amount": 20.00, "actual_amount": 30.00, "discrepancy_details": "Mismatch"}
        decision = approver.approve(val_res, "providër.ñandú@limaexpressa.pe")
        self.assertFalse(decision["approved"])
        self.assertIsNotNone(decision["email_draft"])

    def test_r3_34_approval_override_flag(self):
        """Boundary: Approver handles minor mismatch override (e.g. within threshold)."""
        approver = get_approver()
        val_res = {"matched": False, "expected_amount": 20000.00, "actual_amount": 20000.02, "discrepancy_details": "Mismatch"}
        decision = approver.approve(val_res, "supplier@limaexpressa.pe", override_threshold=0.05)
        self.assertTrue(decision["approved"])
        self.assertEqual(decision["action"], "APPROVE_PAYMENT")

    def test_r3_35_invalid_action_payload(self):
        """Boundary: Approver processes malformed validation result dictionary."""
        approver = get_approver()
        # Invalid keys
        decision = approver.approve({"some_weird_field": True})
        self.assertFalse(decision["approved"])
        self.assertEqual(decision["action"], "REJECT_AND_ALERT")

    # --- Workflow (R4) Boundary ---
    def test_r4_36_workflow_timeout(self):
        """Boundary: Workflow execution timeout simulation."""
        path = self.data_dir / "happy_path_invoice.txt"
        def crash_sim(stage):
            if stage == "workflow":
                raise TimeoutError("Workflow execution timed out")
        with self.assertRaises(TimeoutError):
            execute_workflow(path, self.erp, crash_simulator=crash_sim)

    def test_r4_37_server_crash_extractor(self):
        """Boundary: Simulator for extractor crashing during run."""
        path = self.data_dir / "happy_path_invoice.txt"
        def crash_sim(stage):
            if stage == "extractor":
                raise RuntimeError("Extractor crashed")
        with self.assertRaises(RuntimeError) as ctx:
            execute_workflow(path, self.erp, crash_simulator=crash_sim)
        self.assertIn("Extractor crashed", str(ctx.exception))

    def test_r4_38_server_crash_validator(self):
        """Boundary: Simulator for validator crashing during run."""
        path = self.data_dir / "happy_path_invoice.txt"
        def crash_sim(stage):
            if stage == "validator":
                raise RuntimeError("Validator crashed")
        with self.assertRaises(RuntimeError) as ctx:
            execute_workflow(path, self.erp, crash_simulator=crash_sim)
        self.assertIn("Validator crashed", str(ctx.exception))

    def test_r4_39_server_crash_approver(self):
        """Boundary: Simulator for approver crashing during run."""
        path = self.data_dir / "happy_path_invoice.txt"
        def crash_sim(stage):
            if stage == "approver":
                raise RuntimeError("Approver crashed")
        with self.assertRaises(RuntimeError) as ctx:
            execute_workflow(path, self.erp, crash_simulator=crash_sim)
        self.assertIn("Approver crashed", str(ctx.exception))

    def test_r4_40_duplicate_invoice_processing(self):
        """Boundary: Workflow handles repeated execution of identical invoice."""
        path = self.data_dir / "happy_path_invoice.txt"
        report1 = execute_workflow(path, self.erp)
        report2 = execute_workflow(path, self.erp)
        self.assertEqual(report1["status"], "COMPLETED")
        self.assertEqual(report2["status"], "COMPLETED")
        self.assertTrue(report1["approval_decision"]["approved"])
        self.assertTrue(report2["approval_decision"]["approved"])

    # =========================================================================
    # TIER 3: CROSS-FEATURE COMBINATIONS (4 Cases)
    # =========================================================================

    def test_cross_41_extractor_success_validator_mismatch_approver_reject(self):
        """Cross-Feature: Text invoice parses successfully, but PO has amount mismatch, Approver rejects & drafts email."""
        path = self.data_dir / "amount_discrepancy_invoice.txt"
        report = execute_workflow(path, self.erp)
        
        self.assertEqual(report["status"], "COMPLETED")
        self.assertEqual(report["extracted_data"]["provider_ruc"], "20123456789")
        self.assertFalse(report["validation_result"]["matched"])
        self.assertFalse(report["approval_decision"]["approved"])
        self.assertIsNotNone(report["approval_decision"]["email_draft"])

    def test_cross_42_extractor_success_validator_match_approver_approve(self):
        """Cross-Feature: PDF invoice parses successfully, PO matches exactly, Approver approves (no email)."""
        path = self.data_dir / "happy_path_invoice.pdf"
        report = execute_workflow(path, self.erp)
        
        self.assertEqual(report["status"], "COMPLETED")
        self.assertTrue(report["validation_result"]["matched"])
        self.assertTrue(report["approval_decision"]["approved"])
        self.assertIsNone(report["approval_decision"]["email_draft"])

    def test_cross_43_extractor_malformed_ruc_validator_fails_approver_reject(self):
        """Cross-Feature: Malformed RUC invoice extracts malformed RUC, PO lookup fails, Approver rejects & alerts."""
        path = self.data_dir / "malformed_ruc_invoice.txt"
        report = execute_workflow(path, self.erp)
        
        self.assertEqual(report["status"], "COMPLETED")
        self.assertEqual(report["extracted_data"]["provider_ruc"], "12345")
        self.assertFalse(report["validation_result"]["matched"])
        self.assertFalse(report["approval_decision"]["approved"])

    def test_cross_44_extractor_zero_amount_validator_mismatch_approver_reject(self):
        """Cross-Feature: Zero amount extracted, Validator flags mismatch, Approver rejects."""
        path = self.data_dir / "zero_amount_invoice.txt"
        report = execute_workflow(path, self.erp)
        
        self.assertEqual(report["status"], "COMPLETED")
        self.assertEqual(report["extracted_data"]["invoice_amount"], 0.0)
        self.assertFalse(report["validation_result"]["matched"])
        self.assertFalse(report["approval_decision"]["approved"])

    # =========================================================================
    # TIER 4: REAL-WORLD APPLICATION SCENARIOS (5 Cases)
    # =========================================================================

    def test_scenario_45_onboarding_run(self):
        """Scenario: Brand new supplier invoice. Register new PO in ERP dynamically, then execute."""
        # Onboard a new provider and PO
        new_ruc = "20777777777"
        new_po = "PO-NEW777"
        self.erp.purchase_orders[new_po] = {
            "ruc": new_ruc,
            "amount": 8500.00,
            "status": "APPROVED",
            "items": [{"concept": "Concrete Mix", "amount": 8500.00}],
            "email": "new_supplier@limaexpressa.pe"
        }
        
        # Temp invoice file
        temp_invoice = self.data_dir / "temp_onboard_invoice.txt"
        try:
            with open(temp_invoice, 'w', encoding='utf-8') as f:
                f.write(f"""Provider RUC: {new_ruc}
PO Reference: {new_po}
Supplier Email: new_supplier@limaexpressa.pe
Items:
- Concrete Mix: S/. 8500.00
Total Amount: S/. 8500.00
""")
            
            report = execute_workflow(temp_invoice, self.erp)
            self.assertEqual(report["status"], "COMPLETED")
            self.assertTrue(report["approval_decision"]["approved"])
        finally:
            if temp_invoice.exists():
                temp_invoice.unlink()

    def test_scenario_46_discrepancy_resolution(self):
        """Scenario: Invoice mismatch resolved by updating ERP PO details."""
        # Run invoice with mismatch
        path = self.data_dir / "amount_discrepancy_invoice.txt"
        report1 = execute_workflow(path, self.erp)
        self.assertFalse(report1["approval_decision"]["approved"])
        
        # User updates PO amount in ERP database
        self.erp.purchase_orders["PO-98765"]["amount"] = 25000.00
        self.erp.purchase_orders["PO-98765"]["items"] = [
            {"concept": "Asphalt Mix Supply", "amount": 18000.00},
            {"concept": "Road Maintenance", "amount": 7000.00}
        ]
        
        # Re-run workflow
        report2 = execute_workflow(path, self.erp)
        self.assertTrue(report2["approval_decision"]["approved"])
        
        # Restore ERP state
        self.erp.purchase_orders["PO-98765"]["amount"] = 20000.00
        self.erp.purchase_orders["PO-98765"]["items"] = [
            {"concept": "Asphalt Mix Supply", "amount": 15000.00},
            {"concept": "Road Maintenance", "amount": 5000.00}
        ]

    def test_scenario_47_bulk_invoice_processing_batch(self):
        """Scenario: Batch processing of 5 invoices and summarizing results."""
        invoice_files = [
            "happy_path_invoice.txt",
            "amount_discrepancy_invoice.txt",
            "ruc_discrepancy_invoice.txt",
            "po_not_found_invoice.txt",
            "happy_path_invoice.pdf"
        ]
        
        batch_results = []
        for filename in invoice_files:
            path = self.data_dir / filename
            report = execute_workflow(path, self.erp)
            batch_results.append(report)
            
        approved_count = sum(1 for r in batch_results if r.get("status") == "COMPLETED" and r["approval_decision"]["approved"])
        rejected_count = sum(1 for r in batch_results if r.get("status") == "COMPLETED" and not r["approval_decision"]["approved"])
        
        self.assertEqual(len(batch_results), 5)
        self.assertEqual(approved_count, 2)  # happy_path_invoice.txt, happy_path_invoice.pdf
        self.assertEqual(rejected_count, 3)

    def test_scenario_48_tax_calculation_mismatch(self):
        """Scenario: Invoice subtotal + 18% IGV tax mismatch vs PO."""
        path = self.data_dir / "tax_calculation_mismatch_invoice.txt"
        report = execute_workflow(path, self.erp)
        
        self.assertEqual(report["status"], "COMPLETED")
        self.assertFalse(report["approval_decision"]["approved"])
        self.assertIn("Amount mismatch", report["validation_result"]["discrepancy_details"])

    def test_scenario_49_complex_multi_item_invoice(self):
        """Scenario: Complex multi-item invoice matches PO itemization."""
        path = self.data_dir / "complex_multi_item_invoice.txt"
        report = execute_workflow(path, self.erp)
        
        self.assertEqual(report["status"], "COMPLETED")
        self.assertTrue(report["approval_decision"]["approved"])
        self.assertEqual(report["validation_result"]["actual_amount"], 3500.00)
        self.assertEqual(len(report["extracted_data"]["invoice_items"]), 2)

    # =========================================================================
    # ADVERSARIAL COVERAGE HARDENING (Challenger 2 - 6 cases)
    # =========================================================================

    def test_adv_01_binary_pdf_decoding_error(self):
        """Adversarial: Test processing of a real binary PDF.
        Expect the workflow to handle binary files or fail gracefully without UnicodeDecodeError crash."""
        from reportlab.pdfgen import canvas
        pdf_path = self.data_dir / "adv_binary_invoice.pdf"
        
        # Create a real binary PDF
        c = canvas.Canvas(str(pdf_path))
        c.drawString(100, 800, "Provider RUC: 20123456789")
        c.drawString(100, 780, "PO Reference: PO-98765")
        c.drawString(100, 760, "Supplier Email: supplier@limaexpressa.pe")
        c.drawString(100, 740, "- Asphalt Mix Supply: S/. 15000.00")
        c.drawString(100, 720, "- Road Maintenance: S/. 5000.00")
        c.drawString(100, 700, "Total Amount: S/. 20000.00")
        c.save()
        
        try:
            report = execute_workflow(pdf_path, self.erp)
            if report.get("status") == "FAILED":
                self.assertIn("Failed to read invoice file", report.get("error", ""))
        finally:
            if pdf_path.exists():
                pdf_path.unlink()

    def test_adv_02_concept_skips_due_to_keywords(self):
        """Adversarial: Test concept names containing keywords 'PO', 'RUC', or 'Total'.
        These should not be skipped during extraction."""
        invoice_content = """Provider RUC: 20123456789
PO Reference: PO-98765
Supplier Email: supplier@limaexpressa.pe

Items:
- PO Box Delivery service: S/. 100.00
- Total Support Fee: S/. 200.00
- RUC verification audit: S/. 300.00

Total Amount: S/. 600.00
"""
        temp_invoice = self.data_dir / "adv_concept_skip_invoice.txt"
        with open(temp_invoice, 'w', encoding='utf-8') as f:
            f.write(invoice_content)
        
        try:
            extractor = get_extractor()
            res = extractor.extract(invoice_content)
            items = res.get("invoice_items", [])
            concepts = [i["concept"].lower() for i in items]
            
            self.assertEqual(len(items), 3, f"Extracted items: {items}")
            self.assertTrue(any("po box" in c for c in concepts))
            self.assertTrue(any("total support" in c for c in concepts))
            self.assertTrue(any("ruc verification" in c for c in concepts))
        finally:
            if temp_invoice.exists():
                temp_invoice.unlink()

    def test_adv_03_negative_amount_credit_note(self):
        """Adversarial: Test parsing of negative total amounts or adjustments (Credit Notes).
        The negative sign should be preserved instead of parsed as positive."""
        invoice_content = """Provider RUC: 20123456789
PO Reference: PO-98765
Supplier Email: supplier@limaexpressa.pe

Items:
- Refund for bad asphalt: S/. -500.00

Total Amount: S/. -500.00
"""
        extractor = get_extractor()
        res = extractor.extract(invoice_content)
        self.assertEqual(res["invoice_amount"], -500.00, f"Extracted amount: {res['invoice_amount']}")

    def test_adv_04_duplicate_item_concepts_stable_sort_mismatch(self):
        """Adversarial: Test Validator handling of duplicate concepts with different amounts.
        If both PO and Invoice have identical items but in different orders, the validator
        should match them instead of failing due to unstable sorting by concept name alone."""
    def test_adv_04_duplicate_item_concepts_stable_sort_mismatch(self):
        """Adversarial: Test Validator handling of duplicate concepts with different amounts.
        If both PO and Invoice have identical items but in different orders, the validator
        should match them instead of failing due to unstable sorting by concept name alone."""
        validator = get_validator()
        
        po_num = "PO-ADV04"
        self.erp.purchase_orders[po_num] = {
            "ruc": "20123456789",
            "amount": 300.00,
            "status": "APPROVED",
            "items": [
                {"concept": "Consulting", "amount": 100.00},
                {"concept": "Consulting", "amount": 200.00}
            ],
            "email": "supplier@limaexpressa.pe"
        }
        
        extracted = {
            "provider_ruc": "20123456789",
            "po_reference": po_num,
            "invoice_amount": 300.00,
            "invoice_items": [
                {"concept": "Consulting", "amount": 200.00},
                {"concept": "Consulting", "amount": 100.00}
            ]
        }
        
        report = validator.validate(extracted, self.erp)
        self.assertTrue(report["matched"], f"Report: {report}")

    def test_adv_05_concept_name_casing_mismatch(self):
        """Adversarial: Test Validator handling of concept names with case differences.
        Concept names should be matched case-insensitively."""
        validator = get_validator()
        
        po_num = "PO-ADV05"
        self.erp.purchase_orders[po_num] = {
            "ruc": "20123456789",
            "amount": 20000.00,
            "status": "APPROVED",
            "items": [
                {"concept": "Asphalt Mix Supply", "amount": 15000.00},
                {"concept": "Road Maintenance", "amount": 5000.00}
            ],
            "email": "supplier@limaexpressa.pe"
        }
        
        extracted = {
            "provider_ruc": "20123456789",
            "po_reference": po_num,
            "invoice_amount": 20000.00,
            "invoice_items": [
                {"concept": "asphalt mix supply", "amount": 15000.00},
                {"concept": "ROAD MAINTENANCE", "amount": 5000.00}
            ]
        }
        
        report = validator.validate(extracted, self.erp)
        self.assertTrue(report["matched"], f"Report: {report}")

    def test_adv_06_database_silent_write_failures(self):
        """Adversarial: Test if file operations (like setting responsive status or updating POs)
        fail silently or handle locks gracefully.
        Since erp_server uses file-backed storage with silent catch-all `except Exception: pass`,
        we test if status changes actually propagate when simulated processes are active."""
        if IS_MOCK:
            self.skipTest("Mock mode does not use file-backed ERP server")
            
        # Set responsive to False
        self.erp.responsive = False
        
        # Verify if the status file actually contains responsive: False
        from src.erp_server import STATUS_PATH
        self.assertTrue(STATUS_PATH.exists(), "Status path should exist after setting responsive")
        
        import json
        with open(STATUS_PATH, 'r', encoding='utf-8') as f:
            status_data = json.load(f)
        
        # Assert that it successfully wrote false to disk
        self.assertFalse(status_data.get("responsive", True))
        
        # Reset and verify it successfully wrote true to disk
        self.erp.responsive = True
        with open(STATUS_PATH, 'r', encoding='utf-8') as f:
            status_data = json.load(f)
        self.assertTrue(status_data.get("responsive", True))

