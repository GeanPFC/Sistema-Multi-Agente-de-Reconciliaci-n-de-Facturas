import asyncio
import sys
import os
import json
from mcp import ClientSession, stdio_client, StdioServerParameters


async def run_verification():
    print("Starting MCP Client verification for Mock ERP Server...")

    # Path to the virtual environment python interpreter
    # We want to run the server using the same virtual environment
    python_exe = sys.executable
    server_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "src", "erp_server.py")
    )

    print(f"Server script path: {server_path}")
    print(f"Python interpreter: {python_exe}")

    server_params = StdioServerParameters(
        command=python_exe, args=[server_path], env=os.environ.copy()
    )

    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            print("Initializing session...")
            await session.initialize()

            # 1. List tools and verify get_purchase_order is present
            print("Listing tools...")
            tools_response = await session.list_tools()
            tools = tools_response.tools
            tool_names = [tool.name for tool in tools]
            print(f"Exposed tools: {tool_names}")
            assert "get_purchase_order" in tool_names, (
                "Tool 'get_purchase_order' not exposed by server"
            )

            # 2. Call get_purchase_order with Happy Path (PO-1001)
            print("Testing PO-1001 (Happy Path)...")
            result_1 = await session.call_tool(
                "get_purchase_order",
                {"provider_ruc": "20100012345", "po_number": "PO-1001"},
            )
            # Support both isError and is_error dynamically depending on the SDK version
            is_error_1 = getattr(
                result_1, "isError", getattr(result_1, "is_error", False)
            )
            print(f"PO-1001 result content: {result_1.content}")
            print(f"PO-1001 result is_error: {is_error_1}")

            assert not is_error_1, "PO-1001 tool call returned an error"
            assert len(result_1.content) == 1, "Expected exactly 1 content block"

            po_data_str = result_1.content[0].text
            print(f"Deserialized text content: {po_data_str}")

            po_data = json.loads(po_data_str)
            assert po_data["ruc"] == "20100012345"
            assert po_data["amount"] == 1500.00
            assert po_data["status"] == "APPROVED"
            assert len(po_data["items"]) == 2
            assert po_data["items"][0]["concept"] == "Servicio de limpieza vial"
            assert po_data["items"][1]["concept"] == "Mantenimiento de áreas verdes"
            print("PO-1001 verified successfully!")

            # 3. Call get_purchase_order with Discrepancy Path (PO-2002)
            print("Testing PO-2002 (Discrepancy Path)...")
            result_2 = await session.call_tool(
                "get_purchase_order",
                {"provider_ruc": "20500067890", "po_number": "PO-2002"},
            )
            is_error_2 = getattr(
                result_2, "isError", getattr(result_2, "is_error", False)
            )
            print(f"PO-2002 result content: {result_2.content}")
            print(f"PO-2002 result is_error: {is_error_2}")

            assert not is_error_2, "PO-2002 tool call returned an error"
            po_data_2 = json.loads(result_2.content[0].text)
            assert po_data_2["ruc"] == "20500067890"
            assert po_data_2["amount"] == 3000.00
            assert po_data_2["status"] == "OPEN"
            assert len(po_data_2["items"]) == 1
            assert (
                po_data_2["items"][0]["concept"] == "Repavimentación de pista auxiliar"
            )
            print("PO-2002 verified successfully!")

            # 4. Test Not Found Path
            print("Testing unknown/non-existent PO...")
            result_3 = await session.call_tool(
                "get_purchase_order",
                {"provider_ruc": "99999999999", "po_number": "PO-9999"},
            )
            is_error_3 = getattr(
                result_3, "isError", getattr(result_3, "is_error", False)
            )
            print(f"Non-existent PO result is_error: {is_error_3}")
            print(f"Non-existent PO result content: {result_3.content}")
            assert is_error_3, (
                "Expected tool call to return an error for non-existent PO"
            )
            print("Unknown PO test verified successfully!")

    print("All ERP MCP Server verifications passed successfully!")


if __name__ == "__main__":
    asyncio.run(run_verification())
