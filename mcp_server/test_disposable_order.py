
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

        print("\n1. Testing add_to_cart...")
        result = await client.call_tool(
            "add_to_cart",
            {"dish_id": "D0005", "quantity": 1}
        )
        print("ADD RESULT:", result.content)

        print("\n2. Testing view_cart...")
        result = await client.call_tool(
            "view_cart", {}
        )
        print("CART RESULT:", result.content)

        print("\n3. Testing preview_order...")
        result = await client.call_tool(
            "preview_order", {}
        )
        print("PREVIEW RESULT:", result.content)


if __name__ == "__main__":
    asyncio.run(main())
