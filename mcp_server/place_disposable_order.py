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

        print("Placing confirmed test order...")

        result = await client.call_tool(
            "place_order",
            {
                "confirmation_id": "wW4YNhOU29tdj1VAiThEgptHW1k2KfI1V_wZGloOJ9Q"
            }
        )

        print("PLACE ORDER RESULT:", result.content)

if __name__ == "__main__":
    asyncio.run(main())
