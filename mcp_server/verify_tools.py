
import asyncio
import os

from dotenv import load_dotenv
from mcp import Client

from mcp_server.test_client import BearerTokenAuth

load_dotenv("backend/.env")

MCP_URL = "http://127.0.0.1:8001/mcp"
TOKEN = os.getenv("TWIGGY_TEST_TOKEN")


async def main():

    if not TOKEN:
        raise ValueError("TWIGGY_TEST_TOKEN is missing.")

    async with Client(
        MCP_URL,
        auth=BearerTokenAuth(TOKEN)
    ) as client:

        result = await client.list_tools()

        print("\nREGISTERED MCP TOOLS:")
        for tool in result.tools:
            print("-", tool.name)

        print("\nTOTAL TOOLS:", len(result.tools))

        expected = {
            "search_restaurants",
            "get_menu",
            "add_to_cart",
            "view_cart",
            "preview_order",
            "place_order",
            "track_order",
            "cancel_order"
        }

        actual = {tool.name for tool in result.tools}

        if actual == expected:
            print("\nPASS: All eight required tools are registered.")
        else:
            print("\nFAIL: Tool registration mismatch.")
            print("Missing:", expected - actual)
            print("Unexpected:", actual - expected)


if __name__ == "__main__":
    asyncio.run(main())
