
import json
from pathlib import Path

from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from backend.app.database import Base, engine, SessionLocal
from backend.app.models import Restaurant, Dish


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
BATCH_SIZE = 500


def load_json(filename):
    file_path = DATA_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(f"Dataset not found: {file_path}")

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def bulk_upsert(db: Session, model, records):
    if not records:
        return

    for start in range(0, len(records), BATCH_SIZE):
        batch = records[start:start + BATCH_SIZE]

        statement = insert(model).values(batch)

        update_values = {
            key: getattr(statement.excluded, key)
            for key in batch[0]
            if key != "id"
        }

        statement = statement.on_conflict_do_update(
            index_elements=["id"],
            set_=update_values
        )

        db.execute(statement)

        print(
            f"{model.__tablename__}: "
            f"{min(start + BATCH_SIZE, len(records))}/{len(records)} processed",
            flush=True
        )


def import_data():
    restaurants_data = load_json("restaurants.json")
    dishes_data = load_json("dishes.json")

    if len(restaurants_data) != 120 or len(dishes_data) != 3000:
        raise ValueError("Unexpected dataset size!")

    db: Session = SessionLocal()

    try:
        Base.metadata.create_all(bind=engine)

        print("Importing restaurants...", flush=True)
        bulk_upsert(db, Restaurant, restaurants_data)

        db.flush()

        print("\nImporting dishes...", flush=True)
        bulk_upsert(db, Dish, dishes_data)

        restaurant_count = db.query(func.count(Restaurant.id)).scalar()
        dish_count = db.query(func.count(Dish.id)).scalar()

        if restaurant_count != 120 or dish_count != 3000:
            raise ValueError(
                f"Count validation failed: "
                f"Restaurants={restaurant_count}, Dishes={dish_count}"
            )

        db.commit()

        print("\nDATA IMPORT SUCCESSFUL")
        print("----------------------")
        print(f"Restaurants: {restaurant_count}")
        print(f"Dishes: {dish_count}")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    import_data()
