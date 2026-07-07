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

# Determine Mock Mode
IS_MOCK = os.environ.get("MOCK_WORKFLOW") == "true"

from tests.test_cases import get_extractor, get_validator, get_approver, get_erp_server

class TestInvoiceReconciliationAdversarial(unittest.TestCase):

    def setUp(self):
        self.erp = get_erp_server()

    def test_adv_01_ruc_mismatch_with_override(self):
        """Adversarial: Non-zero override threshold must NOT approve payment on RUC mismatch."""
        approver = get_approver()
        # Validation report shows matched=False due to RUC mismatch, but expected and actual amounts are equal
        val_res = {
            "matched": False,
            "expected_amount": 20000.00,
            "actual_amount": 20000.00,
            "discrepancy_details": "RUC mismatch: PO has 20123456789, Invoice has 20999999999"
        }
        # Calling approve with small override threshold
        decision = approver.approve(val_res, "supplier@limaexpressa.pe", override_threshold=0.05)
        # It must NOT be approved because RUC mismatch is a critical identity discrepancy, not a minor rounding error
        self.assertFalse(decision["approved"], "Invoice with RUC discrepancy was incorrectly approved via override threshold!")
        self.assertEqual(decision["action"], "REJECT_AND_ALERT")

    def test_adv_02_item_mismatch_with_override(self):
        """Adversarial: Non-zero override threshold must NOT approve payment on item discrepancy."""
        approver = get_approver()
        # Validation report shows matched=False due to item mismatch, but total amounts are equal
        val_res = {
            "matched": False,
            "expected_amount": 20000.00,
            "actual_amount": 20000.00,
            "discrepancy_details": "Item mismatch: PO item Asphalt Mix Supply (15000) vs Invoice item Office Supplies (15000)"
        }
        decision = approver.approve(val_res, "supplier@limaexpressa.pe", override_threshold=0.05)
        # It must NOT be approved because item description discrepancy is a qualitative mismatch
        self.assertFalse(decision["approved"], "Invoice with item discrepancy was incorrectly approved via override threshold!")
        self.assertEqual(decision["action"], "REJECT_AND_ALERT")

    def test_adv_03_european_number_formatting(self):
        """Adversarial: Extractor must correctly extract amounts formatted with European/Spanish separators."""
        extractor = get_extractor()
        # S/. 20.000,00 is 20000.00 (dot as thousands, comma as decimal)
        text = "Total Amount: S/. 20.000,00"
        res = extractor.extract(text)
        self.assertEqual(res["invoice_amount"], 20000.00, f"Expected 20000.00, but extracted {res['invoice_amount']}")

    def test_adv_04_ruc_with_dashes_spaces(self):
        """Adversarial: Extractor must correctly extract and normalize RUCs containing spaces or dashes."""
        extractor = get_extractor()
        texts = [
            "RUC: 20-12345678-9",
            "RUC: 20 12345678 9"
        ]
        for t in texts:
            res = extractor.extract(t)
            self.assertEqual(res["provider_ruc"], "20123456789", f"Failed to extract and normalize RUC from: '{t}'")

    def test_adv_05_colons_in_item_description(self):
        """Adversarial: Extractor must extract items containing colons in their description."""
        extractor = get_extractor()
        text = """Items:
- Road Maintenance: Service Area A: S/. 5000.00
"""
        res = extractor.extract(text)
        items = res.get("invoice_items", [])
        self.assertEqual(len(items), 1, "Failed to extract item with colon in description")
        self.assertEqual(items[0]["concept"], "Road Maintenance: Service Area A")
        self.assertEqual(items[0]["amount"], 5000.00)

    def test_adv_06_approver_none_payload(self):
        """Adversarial: Approver must handle None validation result gracefully without crashing."""
        approver = get_approver()
        try:
            decision = approver.approve(None)
            self.assertFalse(decision["approved"])
            self.assertEqual(decision["action"], "REJECT_AND_ALERT")
        except AttributeError as e:
            self.fail(f"Approver crashed with AttributeError when validation_result is None: {e}")

if __name__ == "__main__":
    unittest.main()
