
from backend.app.database import engine

try:
    with engine.connect() as connection:
        print("Successfully connected to PostgreSQL!")
        print("Database:", connection.engine.url.database)

except Exception as e:
    print("Database connection failed:", e)
