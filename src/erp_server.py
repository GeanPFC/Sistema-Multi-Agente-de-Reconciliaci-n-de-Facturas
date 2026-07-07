import logging
import json
import os
import copy
import time
from pathlib import Path
from collections import UserDict
from mcp.server.fastmcp import FastMCP

# Setup logging to stderr because stdout is used for the MCP stdio transport
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("erp_server")

# Initialize FastMCP Server
mcp = FastMCP("Mock ERP Server")

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "erp_db.json"
STATUS_PATH = Path(__file__).resolve().parent.parent / "data" / "erp_status.json"

def retry_file_op(op, retries=10, delay=0.05, default_val=None):
    for attempt in range(retries):
        try:
            return op()
        except Exception:
            if attempt < retries - 1:
                time.sleep(delay)
            else:
                if default_val is not None:
                    return default_val
                raise

class SyncedDict(UserDict):
    def __init__(self, data, parent_save_callback):
        super().__init__()
        for k, v in data.items():
            if isinstance(v, dict):
                self.data[k] = SyncedDict(v, parent_save_callback)
            elif isinstance(v, list):
                self.data[k] = SyncedList(v, parent_save_callback)
            else:
                self.data[k] = v
        self._save_callback = parent_save_callback

    def __setitem__(self, key, value):
        if isinstance(value, dict):
            value = SyncedDict(value, self._save_callback)
        elif isinstance(value, list):
            value = SyncedList(value, self._save_callback)
        super().__setitem__(key, value)
        self._save_callback()

    def __delitem__(self, key):
        super().__delitem__(key)
        self._save_callback()

class SyncedList(list):
    def __init__(self, data, parent_save_callback):
        self._save_callback = parent_save_callback
        wrapped = []
        for item in data:
            if isinstance(item, dict):
                wrapped.append(SyncedDict(item, parent_save_callback))
            elif isinstance(item, list):
                wrapped.append(SyncedList(item, parent_save_callback))
            else:
                wrapped.append(item)
        super().__init__(wrapped)

    def append(self, item):
        if isinstance(item, dict):
            item = SyncedDict(item, self._save_callback)
        super().append(item)
        self._save_callback()

    def __setitem__(self, key, value):
        if isinstance(value, dict):
            value = SyncedDict(value, self._save_callback)
        super().__setitem__(key, value)
        self._save_callback()

class FileBackedDict(UserDict):
    def __init__(self, filepath, initial_data=None):
        self._filepath = filepath
        self._initial_data = initial_data or {}
        super().__init__()
        self.load()

    def load(self):
        if os.path.exists(self._filepath):
            def op():
                with open(self._filepath, 'r', encoding='utf-8') as f:
                    return json.load(f)
            try:
                raw_data = retry_file_op(op, retries=10, delay=0.05)
                self.data = SyncedDict(raw_data, self.save).data
            except Exception:
                self.data = SyncedDict(self._initial_data, self.save).data
        else:
            try:
                retry_file_op(lambda: Path(self._filepath).parent.mkdir(parents=True, exist_ok=True), retries=5, delay=0.05)
            except Exception:
                pass
            self.data = SyncedDict(self._initial_data, self.save).data
            self.save()

    def save(self):
        def clean(obj):
            if isinstance(obj, (SyncedDict, dict)):
                return {k: clean(v) for k, v in obj.items()}
            elif isinstance(obj, (SyncedList, list)):
                return [clean(v) for v in obj]
            return obj
        def op():
            with open(self._filepath, 'w', encoding='utf-8') as f:
                json.dump(clean(self.data), f, indent=2)
        try:
            retry_file_op(op, retries=10, delay=0.05)
        except Exception:
            pass

    def __setitem__(self, key, value):
        if isinstance(value, dict):
            value = SyncedDict(value, self.save)
        elif isinstance(value, list):
            value = SyncedList(value, self.save)
        super().__setitem__(key, value)
        self.save()

    def __delitem__(self, key):
        super().__delitem__(key)
        self.save()

class MockERP:
    def __init__(self):
        initial_pos = {
            "PO-98765": {
                "ruc": "20123456789",
                "amount": 20000.00,
                "status": "APPROVED",
                "items": [
                    {"concept": "Asphalt Mix Supply", "amount": 15000.00},
                    {"concept": "Road Maintenance", "amount": 5000.00}
                ],
                "email": "supplier@limaexpressa.pe"
            },
            "PO-11111": {
                "ruc": "20111111111",
                "amount": 100.00,
                "status": "APPROVED",
                "items": [
                    {"concept": "Paper Clips", "amount": 100.00}
                ],
                "email": "office@supplies.com"
            },
            "PO-CANCELLED": {
                "ruc": "20123456789",
                "amount": 500.00,
                "status": "CANCELLED",
                "items": [
                    {"concept": "Services", "amount": 500.00}
                ],
                "email": "supplier@limaexpressa.pe"
            },
            "PO-TAXERR": {
                "ruc": "20222222222",
                "amount": 1180.00,
                "status": "APPROVED",
                "items": [
                    {"concept": "Subtotal", "amount": 1000.00},
                    {"concept": "IGV", "amount": 180.00}
                ],
                "email": "tax@example.com"
            },
            "PO-MULTI": {
                "ruc": "20333333333",
                "amount": 3500.00,
                "status": "APPROVED",
                "items": [
                    {"concept": "Item A", "amount": 1000.00},
                    {"concept": "Item B", "amount": 2500.00}
                ],
                "email": "multi@example.com"
            },
            "PO-1001": {
                "ruc": "20100012345",
                "amount": 1500.00,
                "status": "APPROVED",
                "items": [
                    {"concept": "Servicio de limpieza vial", "amount": 1000.00},
                    {"concept": "Mantenimiento de áreas verdes", "amount": 500.00},
                ],
                "email": "supplier@limaexpressa.pe"
            },
            "PO-2002": {
                "ruc": "20500067890",
                "amount": 3000.00,
                "status": "OPEN",
                "items": [{"concept": "Repavimentación de pista auxiliar", "amount": 3000.00}],
                "email": "supplier@limaexpressa.pe"
            }
        }
        
        # Reset DB file and status file on MockERP initialization to ensure clean state
        if os.path.exists(DB_PATH):
            def op_rm_db():
                if os.path.exists(DB_PATH):
                    os.remove(DB_PATH)
            try:
                retry_file_op(op_rm_db, retries=10, delay=0.05)
            except Exception:
                pass
        if os.path.exists(STATUS_PATH):
            def op_rm_status():
                if os.path.exists(STATUS_PATH):
                    os.remove(STATUS_PATH)
            try:
                retry_file_op(op_rm_status, retries=10, delay=0.05)
            except Exception:
                pass
                
        self.purchase_orders = FileBackedDict(DB_PATH, initial_pos)
        self.responsive = True

    @property
    def responsive(self) -> bool:
        if os.path.exists(STATUS_PATH):
            def op():
                with open(STATUS_PATH, 'r', encoding='utf-8') as f:
                    return json.load(f).get("responsive", True)
            try:
                return retry_file_op(op, retries=10, delay=0.05, default_val=True)
            except Exception:
                return True
        return True

    @responsive.setter
    def responsive(self, val: bool):
        try:
            retry_file_op(lambda: STATUS_PATH.parent.mkdir(parents=True, exist_ok=True), retries=5, delay=0.05)
        except Exception:
            pass
        def op():
            with open(STATUS_PATH, 'w', encoding='utf-8') as f:
                json.dump({"responsive": val}, f)
        try:
            retry_file_op(op, retries=10, delay=0.05)
        except Exception:
            pass

    def get_purchase_order(self, provider_ruc: str, po_number: str):
        if not self.responsive:
            raise Exception("ERP Database Connection Timeout")
        self.purchase_orders.load()
        return self.purchase_orders.get(po_number)

def check_mcp_responsive():
    if os.path.exists(STATUS_PATH):
        def op():
            with open(STATUS_PATH, 'r', encoding='utf-8') as f:
                return json.load(f).get("responsive", True)
        try:
            resp = retry_file_op(op, retries=10, delay=0.05, default_val=True)
        except Exception:
            resp = True
    else:
        resp = True
    if not resp:
        raise RuntimeError("ERP Database Connection Timeout")

@mcp.tool()
def get_purchase_order(provider_ruc: str, po_number: str) -> dict:
    """
    Retrieve Purchase Order (PO) details from the ERP system.

    Args:
        provider_ruc (str): The RUC (Registro Único de Contribuyentes) of the provider.
        po_number (str): The Purchase Order identifier/number.

    Returns:
        dict: A dictionary containing PO details: ruc, amount, status, and items.
              Raises ValueError if the purchase order is not found.
    """
    # Check responsive state first
    check_mcp_responsive()
    
    logger.info(f"Retrieving PO {po_number} for provider RUC {provider_ruc}")

    # Normalizing inputs (strip whitespace)
    ruc_norm = provider_ruc.strip()
    po_norm = po_number.strip()

    # Load from the file-backed db
    if os.path.exists(DB_PATH):
        def op():
            with open(DB_PATH, 'r', encoding='utf-8') as f:
                return json.load(f)
        try:
            db = retry_file_op(op, retries=10, delay=0.05, default_val={})
        except Exception:
            db = {}
    else:
        db = {}

    if po_norm not in db:
        error_msg = (
            f"Purchase order '{po_norm}' for provider RUC '{ruc_norm}' not found"
        )
        logger.error(error_msg)
        raise ValueError(error_msg)

    po_details = db[po_norm]
    logger.info(f"Found PO: {po_details}")
    return po_details


if __name__ == "__main__":
    # Start the server on stdio transport (default)
    logger.info("Starting Mock ERP MCP Server on stdio transport...")
    mcp.run(transport="stdio")
