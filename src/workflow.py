from src.agents import ExtractorAgent, ValidatorAgent, ApproverAgent

def run_workflow(invoice_path: str, erp_server, crash_simulator=None, override_threshold: float = 0.0):
    if crash_simulator:
        crash_simulator("workflow")

    try:
        with open(invoice_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except Exception as e:
        return {
            "status": "FAILED",
            "error": f"Failed to read invoice file: {str(e)}"
        }

    # Extractor step
    if crash_simulator:
        crash_simulator("extractor")
    extractor = ExtractorAgent()
    extracted = extractor.extract(content)

    # Validator step
    if crash_simulator:
        crash_simulator("validator")
    validator = ValidatorAgent()
    validation = validator.validate(extracted, erp_server)

    # Approver step
    if crash_simulator:
        crash_simulator("approver")
    approver = ApproverAgent()
    email = extracted.get("supplier_email")
    decision = approver.approve(validation, supplier_email=email, override_threshold=override_threshold)

    return {
        "status": "COMPLETED",
        "extracted_data": extracted,
        "validation_result": validation,
        "approval_decision": decision
    }
