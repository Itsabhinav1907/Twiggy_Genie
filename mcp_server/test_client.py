
import asyncio
import os
from dotenv import load_dotenv
from mcp import Client
import httpx2
load_dotenv("backend/.env")

class BearerTokenAuth(httpx2.Auth):
    def __init__(self, token: str):
        self.token = token

    def auth_flow(self, request):
        request.headers["Authorization"] = f"Bearer {self.token}"
        yield request

MCP_URL = "http://127.0.0.1:8001/mcp"
TOKEN = os.getenv("TWIGGY_TEST_TOKEN")


async def main():

    if not TOKEN:
        raise ValueError("TWIGGY_TEST_TOKEN is missing from backend/.env")

    async with Client(
        MCP_URL,
        auth=BearerTokenAuth(TOKEN)
    ) as client:

        print("\n1. Testing add_to_cart...\n")

        add_result = await client.call_tool(
            "add_to_cart",
            {
                "dish_id": "D0005",
                "quantity": 1
            }
        )

        print("ADD RESULT:", add_result.content)

        print("\n2. Testing cart removal using quantity=0...\n")

        remove_result = await client.call_tool(
            "add_to_cart",
            {
                "token": TOKEN,
                "dish_id": "D0005",
                "quantity": 0
            }
        )

        print("REMOVE RESULT:", remove_result.content)

        print("\n3. Testing view_cart...\n")

        cart_result = await client.call_tool("view_cart", {})

        print("FINAL CART:", cart_result.content)

        print("\nMCP cart-removal test completed.")


if __name__ == "__main__":
    asyncio.run(main())
