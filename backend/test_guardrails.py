
from types import SimpleNamespace

from backend.app.guardrails.dietary import validate_dish


user = SimpleNamespace(
    diet="veg",
    allergens=["peanuts"]
)

test_dishes = [
    SimpleNamespace(
        name="Chettinad Chicken",
        veg_type="nonveg",
        jain_friendly=False,
        allergens=[]
    ),
    SimpleNamespace(
        name="Lemon Rice",
        veg_type="veg",
        jain_friendly=True,
        allergens=["peanut"]
    ),
    SimpleNamespace(
        name="Idli Sambar",
        veg_type="veg",
        jain_friendly=True,
        allergens=[]
    )
]

for dish in test_dishes:
    allowed, message = validate_dish(user, dish)

    print(f"\nDish: {dish.name}")
    print(f"Allowed: {allowed}")
    print(f"Reason: {message}")
