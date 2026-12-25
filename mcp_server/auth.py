
import httpx

from mcp.server.auth.provider import AccessToken, TokenVerifier

from mcp_server.config import BACKEND_URL


class TwiggyTokenVerifier(TokenVerifier):
    """
    Validates Twiggy Genie bearer tokens against the FastAPI backend.
    """

    async def verify_token(self, token: str) -> AccessToken | None:

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:

                response = await client.get(
                    f"{BACKEND_URL}/api/cart/",
                    headers={
                        "Authorization": f"Bearer {token}"
                    }
                )

            if response.status_code != 200:
                return None

            user_data = response.json()
            user_id = user_data.get("user_id")

            if not user_id:
                return None

            return AccessToken(
                token=token,
                client_id=str(user_id),
                subject=str(user_id),
                scopes=["twiggy"],
            )

        except (httpx.RequestError, ValueError):
            return None
