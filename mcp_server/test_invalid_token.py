import asyncio
import httpx


async def main():
    print("Testing MCP with invalid bearer token...")

    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(
                "http://127.0.0.1:8001/mcp",
                headers={
                    "Authorization": "Bearer invalid_test_token"
                }
            )

            if response.status_code in (401, 403):
                print("PASS: Invalid bearer token rejected.")
                print("HTTP Status:", response.status_code)
            else:
                print("FAIL: Unexpected response.")
                print("HTTP Status:", response.status_code)
                print("Response:", response.text[:300])

        except httpx.RequestError as exc:
            print("ERROR: Could not connect to MCP server.")
            print(str(exc))


if __name__ == "__main__":
    asyncio.run(main())