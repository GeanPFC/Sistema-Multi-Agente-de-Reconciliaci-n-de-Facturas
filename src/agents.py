import re
import os
import sys
import json
import asyncio
from pathlib import Path
from opentelemetry import trace
from mcp import ClientSession
from mcp.client.stdio import stdio_client, StdioServerParameters
from harness_sdk.agent import Agent

# Initialize and instrument harness_sdk Agent
harness_agent = Agent()
harness_agent.instrument()

tracer = trace.get_tracer("lima_expresa_agents")

class ExtractorAgent:
    def __init__(self):
        # Ensure harness-sdk agent is loaded
        self.agent_otel = Agent()

    def extract(self, text: str) -> dict:
        with tracer.start_as_current_span("extractor_agent_extract") as span:
            span.set_attribute("gen_ai.system", "extractor_agent")
            
            def parse_numeric(val_str: str) -> float:
                val_str = val_str.strip()
                if not val_str:
                    return 0.0
                if '.' in val_str and ',' in val_str:
                    dot_idx = val_str.rfind('.')
                    comma_idx = val_str.rfind(',')
                    if comma_idx > dot_idx:
                        val_str = val_str.replace('.', '').replace(',', '.')
                    else:
                        val_str = val_str.replace(',', '')
                elif ',' in val_str:
                    parts = val_str.split(',')
                    if len(parts) == 2 and len(parts[1]) == 3:
                        val_str = val_str.replace(',', '')
                    else:
                        val_str = val_str.replace(',', '.')
                return float(val_str)

            # Extracts provider RUC (11 digits or malformed)
            ruc_match = re.search(r'RUC:\s*([\d\s-]+)', text, re.IGNORECASE)
            ruc = None
            if ruc_match:
                raw_ruc = ruc_match.group(1).strip()
                normalized_ruc = re.sub(r'[\s-]', '', raw_ruc)
                if len(normalized_ruc) >= 11:
                    ruc = normalized_ruc[:11]
                else:
                    ruc = normalized_ruc

            if not ruc:
                pattern_11 = re.compile(r'\b(?:\d[\s-]*){11}\b')
                all_11_matches = pattern_11.findall(text)
                if all_11_matches:
                    ruc = re.sub(r'[\s-]', '', all_11_matches[0])
                else:
                    short_ruc_match = re.search(r'RUC:\s*(\w+)', text, re.IGNORECASE)
                    if short_ruc_match:
                        ruc = short_ruc_match.group(1).strip()

            # Extracts PO reference (e.g. PO-98765)
            po_match = re.search(r'PO(?:[ -]Reference)?:\s*(PO-\w+)', text, re.IGNORECASE)
            po = po_match.group(1) if po_match else None
            if not po:
                po_words = re.findall(r'\bPO-\w+', text, re.IGNORECASE)
                if po_words:
                    po = po_words[0].upper()

            # Extracts supplier email
            email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', text)
            email = email_match.group(0) if email_match else None

            # Extracts total amount
            amount_match = re.search(r'(?:Total\s*Amount|Total):\s*(?:S/\.\s*)?(-?[\d.,]*\d)', text, re.IGNORECASE)
            amount = 0.0
            if amount_match:
                amount_str = amount_match.group(1)
                try:
                    amount = parse_numeric(amount_str)
                except ValueError:
                    pass

            # Extract items/concepts
            items = []
            lines = text.split('\n')
            item_pattern = re.compile(r'[-*]\s*(.+):\s*(?:S/\.\s*)?(-?[\d.,]*\d)', re.IGNORECASE)
            for line in lines:
                stripped_line = line.strip().lower()
                skip_headers = [
                    "provider ruc:", 
                    "ruc:", 
                    "po reference:", 
                    "po:", 
                    "total amount:", 
                    "total:", 
                    "supplier email:", 
                    "email:"
                ]
                if any(stripped_line.startswith(h) for h in skip_headers):
                    continue
                m = item_pattern.search(line)
                if m:
                    concept = m.group(1).strip()
                    val_str = m.group(2)
                    try:
                        val = parse_numeric(val_str)
                        items.append({"concept": concept, "amount": val})
                    except ValueError:
                        pass

            res = {
                "provider_ruc": ruc,
                "po_reference": po,
                "supplier_email": email,
                "invoice_amount": amount,
                "invoice_items": items
            }
            
            span.set_attribute("gen_ai.extracted.ruc", ruc or "None")
            span.set_attribute("gen_ai.extracted.po", po or "None")
            span.set_attribute("gen_ai.extracted.amount", amount)
            
            return res

async def fetch_po_from_mcp(provider_ruc: str, po_number: str) -> dict:
    python_exe = sys.executable
    server_path = str(Path(__file__).parent / "erp_server.py")
    
    server_params = StdioServerParameters(
        command=python_exe,
        args=[server_path],
        env=os.environ.copy()
    )
    
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            res = await session.call_tool("get_purchase_order", arguments={
                "provider_ruc": provider_ruc,
                "po_number": po_number
            })
            # Check if call_tool returned an error
            if getattr(res, "isError", False) or not res.content:
                err_msg = res.content[0].text if res.content else "Unknown MCP error"
                raise ValueError(err_msg)
                
            text = res.content[0].text
            return json.loads(text)

class ValidatorAgent:
    def __init__(self):
        self.agent_otel = Agent()

    def validate(self, extracted_data: dict, erp_server) -> dict:
        with tracer.start_as_current_span("validator_agent_validate") as span:
            span.set_attribute("gen_ai.system", "validator_agent")
            
            po_number = extracted_data.get("po_reference")
            provider_ruc = extracted_data.get("provider_ruc")
            invoice_amount = extracted_data.get("invoice_amount", 0.0)

            if not po_number:
                return {
                    "matched": False,
                    "expected_amount": 0.0,
                    "actual_amount": invoice_amount,
                    "discrepancy_details": "Missing PO reference in invoice"
                }

            # Fetch PO from the MCP server
            try:
                po = asyncio.run(fetch_po_from_mcp(provider_ruc or "", po_number))
            except Exception as e:
                # Recursively extract message from ExceptionGroup if present
                err_msgs = []
                def extract_msgs(exc):
                    if hasattr(exc, "exceptions"):
                        for sub_exc in exc.exceptions:
                            extract_msgs(sub_exc)
                    else:
                        err_msgs.append(str(exc))
                extract_msgs(e)
                
                err_str = " ".join(err_msgs)
                
                if "not found" in err_str.lower():
                    return {
                        "matched": False,
                        "expected_amount": 0.0,
                        "actual_amount": invoice_amount,
                        "discrepancy_details": f"PO {po_number} not found in ERP"
                    }
                elif "timeout" in err_str.lower():
                    raise Exception("ERP Database Connection Timeout")
                
                raise Exception(err_str)

            if po["status"] == "CANCELLED":
                return {
                    "matched": False,
                    "expected_amount": po["amount"],
                    "actual_amount": invoice_amount,
                    "discrepancy_details": f"PO {po_number} is CANCELLED"
                }

            # Check RUC mismatch
            if po["ruc"] != provider_ruc:
                return {
                    "matched": False,
                    "expected_amount": po["amount"],
                    "actual_amount": invoice_amount,
                    "discrepancy_details": f"RUC mismatch: PO has {po['ruc']}, Invoice has {provider_ruc}"
                }

            # Check amount mismatch (threshold 0.005)
            diff = abs(po["amount"] - invoice_amount)
            if diff > 0.005:
                return {
                    "matched": False,
                    "expected_amount": po["amount"],
                    "actual_amount": invoice_amount,
                    "discrepancy_details": f"Amount mismatch: PO has {po['amount']}, Invoice has {invoice_amount}"
                }

            # Check items mismatch
            po_items = po.get("items", [])
            inv_items = extracted_data.get("invoice_items", [])

            items_matched = True
            details = "All checks passed successfully."
            if len(po_items) != len(inv_items):
                items_matched = False
                details = f"Item count mismatch: PO has {len(po_items)}, Invoice has {len(inv_items)}"
            else:
                def get_sort_key(item):
                    concept = item.get("concept", "")
                    concept_clean = concept.strip().lower() if concept else ""
                    amount = item.get("amount", 0.0)
                    return (concept_clean, amount)
                
                sorted_po_items = sorted(po_items, key=get_sort_key)
                sorted_inv_items = sorted(inv_items, key=get_sort_key)
                
                for pi, ii in zip(sorted_po_items, sorted_inv_items):
                    po_concept = pi.get("concept", "").strip().lower()
                    inv_concept = ii.get("concept", "").strip().lower()
                    if po_concept != inv_concept or abs(pi.get("amount", 0.0) - ii.get("amount", 0.0)) > 0.005:
                        items_matched = False
                        details = f"Item mismatch: PO item {pi.get('concept')} ({pi.get('amount')}) vs Invoice item {ii.get('concept')} ({ii.get('amount')})"
                        break

            if not items_matched:
                return {
                    "matched": False,
                    "expected_amount": po["amount"],
                    "actual_amount": invoice_amount,
                    "discrepancy_details": details
                }

            return {
                "matched": True,
                "expected_amount": po["amount"],
                "actual_amount": invoice_amount,
                "discrepancy_details": details
            }

class ApproverAgent:
    def __init__(self):
        self.agent_otel = Agent()

    def approve(self, validation_result: dict, supplier_email: str = None, override_threshold: float = 0.0) -> dict:
        with tracer.start_as_current_span("approver_agent_approve") as span:
            span.set_attribute("gen_ai.system", "approver_agent")
            
            if validation_result is None:
                validation_result = {
                    "matched": False,
                    "discrepancy_details": "Validation result is None",
                    "expected_amount": 0.0,
                    "actual_amount": 0.0
                }
            
            matched = validation_result.get("matched", False)
            details = validation_result.get("discrepancy_details", "")
            expected = validation_result.get("expected_amount", 0.0)
            actual = validation_result.get("actual_amount", 0.0)

            # Check if discrepancy is within override threshold
            if not matched and override_threshold > 0.0:
                # payment is ONLY approved if the discrepancy is solely an amount discrepancy
                is_solely_amount = (
                    details 
                    and ("amount" in details.lower() or "mismatch" in details.lower())
                    and not any(k in details for k in ["RUC", "Item", "CANCELLED", "not found", "Missing"])
                )
                if is_solely_amount:
                    diff = abs(expected - actual)
                    if diff <= override_threshold:
                        matched = True

            if matched:
                return {
                    "approved": True,
                    "reason": "Invoice details match Purchase Order.",
                    "action": "APPROVE_PAYMENT",
                    "email_draft": None
                }
            else:
                email_draft = None
                if supplier_email:
                    email_draft = (
                        f"Subject: Invoice Discrepancy Notification\n\n"
                        f"Dear Supplier,\n\n"
                        f"Your invoice could not be processed due to a discrepancy:\n"
                        f"- Details: {details}\n"
                        f"- Expected amount: S/. {expected:.2f}\n"
                        f"- Invoice amount: S/. {actual:.2f}\n\n"
                        f"Please review and submit a corrected invoice.\n"
                        f"Best regards,\nLima Expresa Accounts Payable"
                    )
                return {
                    "approved": False,
                    "reason": f"Discrepancy detected: {details}",
                    "action": "REJECT_AND_ALERT",
                    "email_draft": email_draft
                }
