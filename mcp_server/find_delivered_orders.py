import os
import httpx
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv("backend/.env")

token = os.getenv("TWIGGY_TEST_TOKEN")
engine = create_engine(os.getenv("DATABASE_URL"))

response = httpx.get(
    "http://127.0.0.1:8000/api/cart/",
    headers={"Authorization": f"Bearer {token}"}
)
response.raise_for_status()

user_id = response.json()["user_id"]

with engine.connect() as connection:
    result = connection.execute(text("""
        SELECT status, COUNT(*)
        FROM orders
        WHERE user_id = :user_id
        GROUP BY status
    """), {"user_id": user_id})

    print("TEST USER ORDER SUMMARY:")
    rows = result.fetchall()

    if not rows:
        print("No existing orders found.")
    else:
        for row in rows:
            print(f"Status: {row[0]}, Count: {row[1]}")