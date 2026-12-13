
import asyncio
import json
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


def print_result(name, result):
    print(f"\n--- {name} ---")

    for item in result.content:
        if hasattr(item, "text"):
            try:
                print(json.dumps(json.loads(item.text), indent=2))
            except json.JSONDecodeError:
                print(item.text)

    if result.isError:
        print("TOOL REPORTED AN ERROR")


async def main():
    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "src.mcp_server"]
    )

    print("Starting MCP integration tests...", flush=True)

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:

            # Test 1: Initialize MCP connection
            await session.initialize()
            print("\n[PASS] MCP connection established")

            # Test 2: Check registered tools
            result = await session.list_tools()
            tool_names = [tool.name for tool in result.tools]

            expected_tools = {
                "create_support_ticket",
                "get_support_ticket",
                "calculate_refund_estimate"
            }

            print("\nRegistered tools:", tool_names)

            assert expected_tools.issubset(set(tool_names)), (
                "One or more MCP tools are missing"
            )
            print("[PASS] All three MCP tools registered")

            # Test 3: Retrieve existing ticket
            existing = await session.call_tool(
                "get_support_ticket",
                {"ticket_id": "TCK9001"}
            )
            print_result("Existing ticket retrieval", existing)

            assert not existing.isError
            assert "TCK9001" in str(existing.content)
            print("[PASS] Existing ticket retrieved")

            # Test 4: Calculate refund estimate
            refund = await session.call_tool(
                "calculate_refund_estimate",
                {"order_id": "ORD1001"}
            )
            print_result("Refund estimate", refund)

            assert not refund.isError
            assert "2999" in str(refund.content)
            print("[PASS] Refund estimate calculated")

            # Test 5: Create a new test ticket
            created = await session.call_tool(
                "create_support_ticket",
                {
                    "customer_id": "CUST1001",
                    "issue": "Automated MCP integration test",
                    "order_id": "ORD1001",
                    "priority": "Normal"
                }
            )
            print_result("New ticket creation", created)

            assert not created.isError

            created_data = json.loads(created.content[0].text)

            assert "ticket_id" in created_data, (
                f"Ticket creation failed: {created_data}"
            )

            ticket_id = created_data["ticket_id"]
            print("[PASS] New ticket created:", ticket_id)

            # Test 6: Retrieve the newly created ticket
            retrieved = await session.call_tool(
                "get_support_ticket",
                {"ticket_id": ticket_id}
            )
            print_result("New ticket retrieval", retrieved)

            assert not retrieved.isError
            assert ticket_id in str(retrieved.content)
            print("[PASS] Newly created ticket retrieved")

            print("\n================================")
            print("ALL MCP INTEGRATION TESTS PASSED")
            print("================================")


if __name__ == "__main__":
    asyncio.run(main())
