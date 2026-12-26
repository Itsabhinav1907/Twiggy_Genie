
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

        try:
            return response.json()

        except ValueError:
            return {
                "error": True,
                "status_code": response.status_code,
                "detail": "Backend returned an invalid response."
            }

    except httpx.HTTPStatusError as exc:
        status_code = exc.response.status_code

        if status_code == 401 or status_code == 403:
            detail = "Authentication failed or access was denied."
        elif status_code == 404:
            detail = "The requested resource was not found."
        elif status_code == 422:
            detail = "The backend rejected the request data."
        elif status_code == 429:
            detail = "Too many requests. Please try again later."
        elif status_code >= 500:
            detail = "Backend service error. Please try again later."
        else:
            detail = "The backend could not process the request."

        return {
            "error": True,
            "status_code": status_code,
            "detail": detail
        }

    except httpx.TimeoutException:
        return {
            "error": True,
            "detail": "Backend request timed out. Please try again."
        }

    except httpx.RequestError:
        return {
            "error": True,
            "detail": "Unable to connect to the backend service."
        }
