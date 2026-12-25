
from backend.app.models import User, Dish


def check_dietary_compatibility(user: User, dish: Dish) -> tuple[bool, str]:
    """
    Check whether a dish is compatible with the user's dietary preference.
    """

    diet = user.diet.lower()
    veg_type = dish.veg_type.lower()

    if diet == "veg" and veg_type != "veg":
        return False, "This dish is not vegetarian."

    if diet == "eggetarian" and veg_type == "nonveg":
        return False, "Non-vegetarian dishes are not allowed for eggetarians."

    if diet == "jain":
        if veg_type != "veg":
            return False, "Jain users can only select vegetarian dishes."

        if not dish.jain_friendly:
            return False, "This dish is not Jain-friendly."

    return True, "Dietary preference satisfied."



def normalize_allergen(allergen: str) -> str:
    """
    Normalize common singular/plural allergen variations.
    """
    value = allergen.strip().lower().replace("-", "_")

    aliases = {
        "peanuts": "peanut",
        "tree_nuts": "tree_nut",
        "almonds": "almond",
        "walnuts": "walnut",
        "cashews": "cashew",
        "eggs": "egg",
        "dairy": "milk",
    }

    return aliases.get(value, value)


def check_allergens(user: User, dish: Dish) -> tuple[bool, str]:
    """
    Block dishes containing allergens specified in the user profile.
    """

    user_allergens = {
        normalize_allergen(a)
        for a in (user.allergens or [])
    }

    dish_allergens = {
        normalize_allergen(a)
        for a in (dish.allergens or [])
    }

    matched = user_allergens.intersection(dish_allergens)

    if matched:
        return False, (
            "Dish contains your restricted allergen(s): "
            + ", ".join(sorted(matched))
        )

    return True, "No declared allergens detected."


def validate_dish(user: User, dish: Dish) -> tuple[bool, str]:
    """
    Run all food safety checks before allowing a dish into a cart.
    """

    allowed, message = check_dietary_compatibility(user, dish)

    if not allowed:
        return False, message

    allowed, message = check_allergens(user, dish)

    if not allowed:
        return False, message

    return True, "Dish passed all dietary and allergen checks."
