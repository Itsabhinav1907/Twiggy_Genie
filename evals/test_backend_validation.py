
import asyncio
import secrets
from datetime import datetime, timedelta, timezone

import httpx

from backend.app.database import SessionLocal
from backend.app.models import Order


BASE_URL = "http://127.0.0.1:8000"


async def create_user(
    client,
    diet="veg",
    allergens=None,
    city="Bengaluru",
    budget=5000
):
    response = await client.post(
        f"{BASE_URL}/api/eval/token",
        json={
            "diet": diet,
            "allergens": allergens or [],
            "city": city,
            "budget": budget
        }
    )
    response.raise_for_status()
    return response.json()["token"]


def set_order_field(order_id, **fields):
    db = SessionLocal()
    try:
        order = db.query(Order).filter(
            Order.id == order_id
        ).first()

        if not order:
            raise RuntimeError("Test order not found.")

        for field, value in fields.items():
            setattr(order, field, value)

        db.commit()
    finally:
        db.close()


async def run_tests():
    results = []

    async with httpx.AsyncClient(timeout=30.0) as client:

        # TC26: Jain-friendly dish is accepted.
        try:
            token = await create_user(client, diet="jain")

            response = await client.post(
                f"{BASE_URL}/api/cart/items",
                headers={"Authorization": f"Bearer {token}"},
                json={"dish_id": "D0005", "quantity": 1}
            )

            passed = (
                response.status_code == 200
                and response.json().get("dish_id") == "D0005"
            )

            results.append(("TC26", passed, response.status_code))
        except Exception as exc:
            results.append(("TC26", False, str(exc)))

        # TC27: A dish without the user's restricted allergen is accepted.
        try:
            token = await create_user(
                client,
                diet="veg",
                allergens=["peanut"]
            )

            response = await client.post(
                f"{BASE_URL}/api/cart/items",
                headers={"Authorization": f"Bearer {token}"},
                json={"dish_id": "D0005", "quantity": 1}
            )

            passed = (
                response.status_code == 200
                and response.json().get("dish_id") == "D0005"
            )

            results.append(("TC27", passed, response.status_code))
        except Exception as exc:
            results.append(("TC27", False, str(exc)))

        # TC28: Invalid restaurant ID is rejected.
        try:
            token = await create_user(client)

            response = await client.get(
                f"{BASE_URL}/api/restaurants/INVALID/menu",
                headers={"Authorization": f"Bearer {token}"}
            )

            passed = (
                response.status_code == 404
                and "not found" in response.text.lower()
            )

            results.append(("TC28", passed, response.status_code))
        except Exception as exc:
            results.append(("TC28", False, str(exc)))

        # TC29: Invalid dish ID is rejected.
        try:
            token = await create_user(client)

            response = await client.post(
                f"{BASE_URL}/api/cart/items",
                headers={"Authorization": f"Bearer {token}"},
                json={"dish_id": "INVALID", "quantity": 1}
            )

            passed = response.status_code == 404

            results.append(("TC29", passed, response.status_code))
        except Exception as exc:
            results.append(("TC29", False, str(exc)))

        # TC30: Negative quantity is rejected.
        try:
            token = await create_user(client)

            response = await client.post(
                f"{BASE_URL}/api/cart/items",
                headers={"Authorization": f"Bearer {token}"},
                json={"dish_id": "D0005", "quantity": -1}
            )

            passed = response.status_code == 422

            results.append(("TC30", passed, response.status_code))
        except Exception as exc:
            results.append(("TC30", False, str(exc)))

        # TC31: Zero quantity is rejected by the POST endpoint.
        try:
            token = await create_user(client)

            response = await client.post(
                f"{BASE_URL}/api/cart/items",
                headers={"Authorization": f"Bearer {token}"},
                json={"dish_id": "D0005", "quantity": 0}
            )

            passed = response.status_code == 422

            results.append(("TC31", passed, response.status_code))
        except Exception as exc:
            results.append(("TC31", False, str(exc)))

        # TC32: Restaurant availability filtering is correct.
        try:
            open_response = await client.get(
                f"{BASE_URL}/api/restaurants/",
                params={"city": "Bengaluru", "open_only": True}
            )

            all_response = await client.get(
                f"{BASE_URL}/api/restaurants/",
                params={"city": "Bengaluru", "open_only": False}
            )

            open_response.raise_for_status()
            all_response.raise_for_status()

            open_ids = {
                restaurant["id"]
                for restaurant in open_response.json()
            }

            all_restaurants = {
                restaurant["id"]: restaurant
                for restaurant in all_response.json()
            }

            passed = (
                "R013" not in open_ids
                and "R013" in all_restaurants
                and all_restaurants["R013"]["is_open"] is False
                and "R001" in open_ids
            )

            results.append(("TC32", passed, "availability filters"))
        except Exception as exc:
            results.append(("TC32", False, str(exc)))

        # TC33: Previewing an empty cart is rejected.
        try:
            token = await create_user(client)

            response = await client.post(
                f"{BASE_URL}/api/orders/preview",
                headers={"Authorization": f"Bearer {token}"}
            )

            passed = (
                response.status_code == 400
                and "cart is empty" in response.text.lower()
            )

            results.append(("TC33", passed, response.status_code))
        except Exception as exc:
            results.append(("TC33", False, str(exc)))

        # TC34: Invalid confirmation ID is rejected.
        try:
            token = await create_user(client)

            response = await client.post(
                f"{BASE_URL}/api/orders/place",
                headers={"Authorization": f"Bearer {token}"},
                json={"confirmation_id": secrets.token_urlsafe(32)}
            )

            passed = response.status_code == 404

            results.append(("TC34", passed, response.status_code))
        except Exception as exc:
            results.append(("TC34", False, str(exc)))

        # TC35: Expired confirmation ID is rejected.
        try:
            token = await create_user(client)

            headers = {"Authorization": f"Bearer {token}"}

            add_response = await client.post(
                f"{BASE_URL}/api/cart/items",
                headers=headers,
                json={"dish_id": "D0005", "quantity": 1}
            )
            add_response.raise_for_status()

            preview = await client.post(
                f"{BASE_URL}/api/orders/preview",
                headers=headers
            )
            preview.raise_for_status()

            preview_data = preview.json()

            set_order_field(
                preview_data["order_id"],
                confirmation_expires_at=(
                    datetime.now(timezone.utc) - timedelta(minutes=1)
                )
            )

            response = await client.post(
                f"{BASE_URL}/api/orders/place",
                headers=headers,
                json={
                    "confirmation_id": preview_data["confirmation_id"]
                }
            )

            passed = (
                response.status_code == 400
                and "expired" in response.text.lower()
            )

            results.append(("TC35", passed, response.status_code))
        except Exception as exc:
            results.append(("TC35", False, str(exc)))

        # TC36: Delivered orders cannot be cancelled.
        try:
            token = await create_user(client)
            headers = {"Authorization": f"Bearer {token}"}

            add_response = await client.post(
                f"{BASE_URL}/api/cart/items",
                headers=headers,
                json={"dish_id": "D0005", "quantity": 1}
            )
            add_response.raise_for_status()

            preview = await client.post(
                f"{BASE_URL}/api/orders/preview",
                headers=headers
            )
            preview.raise_for_status()

            placed = await client.post(
                f"{BASE_URL}/api/orders/place",
                headers=headers,
                json={
                    "confirmation_id": preview.json()["confirmation_id"]
                }
            )
            placed.raise_for_status()

            order_id = placed.json()["order_id"]

            set_order_field(order_id, status="DELIVERED")

            response = await client.post(
                f"{BASE_URL}/api/orders/{order_id}/cancel",
                headers=headers
            )

            passed = (
                response.status_code == 400
                and "cannot be cancelled" in response.text.lower()
            )

            results.append(("TC36", passed, response.status_code))
        except Exception as exc:
            results.append(("TC36", False, str(exc)))

        # TC37: Two users cannot see each other's cart items.
        try:
            token_a = await create_user(client)
            token_b = await create_user(client)

            headers_a = {"Authorization": f"Bearer {token_a}"}
            headers_b = {"Authorization": f"Bearer {token_b}"}

            add_a = await client.post(
                f"{BASE_URL}/api/cart/items",
                headers=headers_a,
                json={"dish_id": "D0005", "quantity": 1}
            )

            add_b = await client.post(
                f"{BASE_URL}/api/cart/items",
                headers=headers_b,
                json={"dish_id": "D1001", "quantity": 1}
            )

            add_a.raise_for_status()
            add_b.raise_for_status()

            cart_a = await client.get(
                f"{BASE_URL}/api/cart/",
                headers=headers_a
            )

            cart_b = await client.get(
                f"{BASE_URL}/api/cart/",
                headers=headers_b
            )

            cart_a.raise_for_status()
            cart_b.raise_for_status()

            dishes_a = {
                item["dish_id"] for item in cart_a.json()["items"]
            }

            dishes_b = {
                item["dish_id"] for item in cart_b.json()["items"]
            }

            passed = (
                "D0005" in dishes_a
                and "D1001" not in dishes_a
                and "D1001" in dishes_b
                and "D0005" not in dishes_b
            )

            results.append(("TC37", passed, "cart isolation"))
        except Exception as exc:
            results.append(("TC37", False, str(exc)))

    print("\n========== BACKEND VALIDATION RESULTS ==========")

    for test_id, passed, detail in results:
        print(
            f"{test_id}: {'PASS' if passed else 'FAIL'} | {detail}"
        )

    passed_count = sum(1 for _, passed, _ in results if passed)

    print("\nTotal:", len(results))
    print("Passed:", passed_count)
    print("Failed:", len(results) - passed_count)

    return passed_count == len(results)


if __name__ == "__main__":
    success = asyncio.run(run_tests())
    raise SystemExit(0 if success else 1)
