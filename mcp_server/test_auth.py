
import asyncio
from mcp import Client


async def main():
    print("Testing MCP without authentication...")

    try:
        async with Client(
            "http://127.0.0.1:8001/mcp"
        ) as client:
            await client.list_tools()

        print("FAIL: Unauthenticated access was allowed.")

    except Exception as exc:
        print("PASS: Unauthenticated access rejected.")
        print("Response:", str(exc))


if __name__ == "__main__":
    asyncio.run(main())
