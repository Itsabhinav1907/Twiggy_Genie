import httpx

from mcp_server.config import BACKEND_URL


def backend_request(
    method: str,
    endpoint: str,
    token: str,
    payload: dict | None = None,
    params: dict | None = None
):
    headers = {
        "Authorization": f"Bearer {token}"
    }

    try:
        response = httpx.request(
            method=method,
            url=f"{BACKEND_URL}{endpoint}",
            headers=headers,
            json=payload,
            params=params,
            timeout=15.0
        )

        response.raise_for_status()
        return response.json()

    except httpx.HTTPStatusError as exc:
        return {
            "error": True,
            "status_code": exc.response.status_code,
            "detail": exc.response.text
        }

    except httpx.RequestError as exc:
        return {
            "error": True,
            "detail": str(exc)
        }