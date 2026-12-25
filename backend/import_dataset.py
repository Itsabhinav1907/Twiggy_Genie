
import json
from pathlib import Path

from sqlalchemy.orm import Session

from backend.app.database import engine, Base, SessionLocal
from backend.app.models import Restaurant, Dish


# Project root/data directory
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"


def load_json(filename):
    file_path = DATA_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(f"Dataset not found: {file_path}")

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def import_data():
    restaurants_data = load_json("restaurants.json")
    dishes_data = load_json("dishes.json")

    db: Session = SessionLocal()

    try:
        # Create database tables
        Base.metadata.create_all(bind=engine)

        # Import restaurants
        for item in restaurants_data:
            restaurant = db.get(Restaurant, item["id"])

            if restaurant is None:
                restaurant = Restaurant(id=item["id"])
                db.add(restaurant)

            for key, value in item.items():
                setattr(restaurant, key, value)

        db.flush()

        # Import dishes
        for item in dishes_data:
            dish = db.get(Dish, item["id"])

            if dish is None:
                dish = Dish(id=item["id"])
                db.add(dish)

            for key, value in item.items():
                setattr(dish, key, value)

        db.commit()

        # Verify imported records
        restaurant_count = db.query(Restaurant).count()
        dish_count = db.query(Dish).count()

        print("\nDATA IMPORT SUCCESSFUL")
        print("----------------------")
        print(f"Restaurants: {restaurant_count}")
        print(f"Dishes: {dish_count}")

        if restaurant_count != 120 or dish_count != 3000:
            raise ValueError("Dataset count validation failed!")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    import_data()
