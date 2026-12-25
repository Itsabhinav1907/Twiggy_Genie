import asyncio
from mcp import Client
import httpx2

with open("mcp_server/disposable_test_token.txt") as file:
    token = file.read().strip()

class BearerTokenAuth(httpx2.Auth):
    def auth_flow(self, request):
        request.headers["Authorization"] = f"Bearer {token}"
        yield request

async def main():
    async with Client(
        "http://127.0.0.1:8001/mcp",
        auth=BearerTokenAuth()
    ) as client:

        order_id = "76579b7e-9f6f-44e3-acb3-e3a8f1b7806a"

        print("1. Testing cancel_order...")
        result = await client.call_tool(
            "cancel_order",
            {"order_id": order_id}
        )
        print("CANCEL RESULT:", result.content)

        print("\n2. Verifying final order status...")
        result = await client.call_tool(
            "track_order",
            {"order_id": order_id}
        )
        print("FINAL TRACK RESULT:", result.content)

if __name__ == "__main__":
    asyncio.run(main())
