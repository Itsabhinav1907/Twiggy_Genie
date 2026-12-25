
import asyncio
import httpx

BACKEND_URL = "http://127.0.0.1:8000"


async def main():
    async with httpx.AsyncClient(timeout=30.0) as client:

        # Create two independent users.
        user_a = await client.post(
            f"{BACKEND_URL}/api/eval/token",
            json={
                "diet": "veg",
                "allergens": [],
                "city": "Bengaluru",
                "budget": 5000
            }
        )
        user_a.raise_for_status()
        token_a = user_a.json()["token"]

        user_b = await client.post(
            f"{BACKEND_URL}/api/eval/token",
            json={
                "diet": "veg",
                "allergens": [],
                "city": "Bengaluru",
                "budget": 5000
            }
        )
        user_b.raise_for_status()
        token_b = user_b.json()["token"]

        # Add a different dish to each user's cart.
        response_a = await client.post(
            f"{BACKEND_URL}/api/cart/items",
            headers={"Authorization": f"Bearer {token_a}"},
            json={"dish_id": "D0005", "quantity": 1}
        )
        response_a.raise_for_status()

        response_b = await client.post(
            f"{BACKEND_URL}/api/cart/items",
            headers={"Authorization": f"Bearer {token_b}"},
            json={"dish_id": "D1001", "quantity": 1}
        )
        response_b.raise_for_status()

        # Retrieve both carts independently.
        cart_a = await client.get(
            f"{BACKEND_URL}/api/cart/",
            headers={"Authorization": f"Bearer {token_a}"}
        )
        cart_b = await client.get(
            f"{BACKEND_URL}/api/cart/",
            headers={"Authorization": f"Bearer {token_b}"}
        )

        cart_a.raise_for_status()
        cart_b.raise_for_status()

        dishes_a = [
            item["dish_id"] for item in cart_a.json()["items"]
        ]
        dishes_b = [
            item["dish_id"] for item in cart_b.json()["items"]
        ]

        print("USER A CART:", dishes_a)
        print("USER B CART:", dishes_b)

        isolated = (
            "D0005" in dishes_a
            and "D1001" not in dishes_a
            and "D1001" in dishes_b
            and "D0005" not in dishes_b
        )

        print(
            "\nPASS: User carts are isolated."
            if isolated
            else "\nFAIL: User cart isolation failed."
        )


if __name__ == "__main__":
    asyncio.run(main())
