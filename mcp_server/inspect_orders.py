import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv("backend/.env")

database_url = os.getenv("DATABASE_URL")

if not database_url:
    raise ValueError("DATABASE_URL missing from backend/.env")

engine = create_engine(database_url)

with engine.connect() as connection:
    result = connection.execute(text("""
        SELECT column_name
        FROM information_schema.columns
        WHERE table_name = 'orders'
        ORDER BY ordinal_position
    """))

    print("ORDERS TABLE COLUMNS:")
    for row in result:
        print(row[0])
