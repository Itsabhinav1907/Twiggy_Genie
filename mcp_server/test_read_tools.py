
import asyncio
import os
from dotenv import load_dotenv
from mcp import Client
import httpx2

load_dotenv("backend/.env")


class BearerTokenAuth(httpx2.Auth):
    def __init__(self, token):
        self.token = token

    def auth_flow(self, request):
        request.headers["Authorization"] = f"Bearer {self.token}"
        yield request


async def main():
    token = os.getenv("TWIGGY_TEST_TOKEN")

    if not token:
        raise ValueError("Test token missing from backend/.env")

    async with Client(
        "http://127.0.0.1:8001/mcp",
        auth=BearerTokenAuth(token)
    ) as client:

        print("\n1. Testing search_restaurants...")
        result = await client.call_tool(
            "search_restaurants",
            {"city": "Bengaluru"}
        )
        print("SEARCH RESULT:", result.content)

        print("\n2. Testing get_menu...")
        result = await client.call_tool(
            "get_menu",
            {"restaurant_id": "R001"}
        )
        print("MENU RESULT:", result.content)

        print("\n3. Testing place_order with invalid confirmation...")
        result = await client.call_tool(
            "place_order",
            {"confirmation_id": "invalid_test_confirmation"}
        )
        print("INVALID ORDER RESULT:", result.content)

        print("\n4. Testing track_order with invalid ID...")
        result = await client.call_tool(
            "track_order",
            {"order_id": "invalid_test_order_id"}
        )
        print("INVALID TRACK RESULT:", result.content)

        print("\n5. Testing cancel_order with invalid ID...")
        result = await client.call_tool(
            "cancel_order",
            {"order_id": "invalid_test_order_id"}
        )
        print("INVALID CANCEL RESULT:", result.content)

if __name__ == "__main__":
    asyncio.run(main())
