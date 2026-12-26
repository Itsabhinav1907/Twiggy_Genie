
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.database import Base
from backend.app.models import (
    User,
    Restaurant,
    Dish,
    Order,
    OrderItem,
)
from backend.app.services.orders import place_user_order


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=engine)

    TestingSession = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )

    session = TestingSession()

    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def order_data(db):
    user = User(
        id=str(uuid.uuid4()),
        api_token="test-token",
        diet="veg",
        allergens=[],
        city="Bengaluru",
        budget=500,
    )

    other_user = User(
        id=str(uuid.uuid4()),
        api_token="other-test-token",
        diet="veg",
        allergens=[],
        city="Bengaluru",
        budget=500,
    )

    restaurant = Restaurant(
        id="RTEST",
        name="Test Restaurant",
        city="Bengaluru",
        cuisine="Indian",
        description="Test restaurant",
        lat=12.97,
        lng=77.59,
        rating=4.5,
        is_open=True,
        price_band=2,
    )

    dish = Dish(
        id="DTEST",
        restaurant_id="RTEST",
        name="Idli",
        veg_type="veg",
        jain_friendly=True,
        spice_level=1,
        allergens=[],
        price=100,
        prep_minutes=10,
        rating=4.5,
    )

    db.add_all([user, other_user, restaurant, dish])
    db.flush()

    order = Order(
        id=str(uuid.uuid4()),
        user_id=user.id,
        status="PENDING_CONFIRMATION",
        total_amount=200,
        confirmation_id="valid-test-confirmation-123456",
        confirmation_expires_at=(
            datetime.now(timezone.utc) + timedelta(minutes=10)
        ),
        confirmation_used=False,
    )

    db.add(order)
    db.flush()

    item = OrderItem(
        order_id=order.id,
        dish_id=dish.id,
        dish_name=dish.name,
        quantity=2,
        unit_price=100,
        subtotal=200,
    )

    db.add(item)
    db.commit()

    return {
        "user": user,
        "other_user": other_user,
        "order": order,
    }


def test_invalid_confirmation_is_rejected(db, order_data):
    with pytest.raises(HTTPException) as exc:
        place_user_order(
            db,
            order_data["user"],
            "invalid-confirmation-123456",
        )

    assert exc.value.status_code == 404


def test_confirmation_from_another_user_is_rejected(db, order_data):
    with pytest.raises(HTTPException) as exc:
        place_user_order(
            db,
            order_data["other_user"],
            "valid-test-confirmation-123456",
        )

    assert exc.value.status_code == 404


def test_reused_confirmation_is_rejected(db, order_data):
    order = order_data["order"]
    order.confirmation_used = True
    db.commit()

    with pytest.raises(HTTPException) as exc:
        place_user_order(
            db,
            order_data["user"],
            "valid-test-confirmation-123456",
        )

    assert exc.value.status_code == 400
    assert "already been used" in exc.value.detail
    db.refresh(order)

    assert order.status == "PENDING_CONFIRMATION"
    assert order.confirmation_used is True

from backend.app.services import orders as order_service



def test_expired_confirmation_is_rejected(db, order_data, monkeypatch):
    from datetime import datetime as RealDateTime

    order = order_data["order"]

    order.confirmation_expires_at = (
        RealDateTime.now(timezone.utc).replace(tzinfo=None)
        - timedelta(minutes=1)
    )
    db.commit()

    class NaiveDateTime:
        @staticmethod
        def now(tz=None):
            return RealDateTime.now(timezone.utc).replace(
                tzinfo=None
            )

    monkeypatch.setattr(order_service, "datetime", NaiveDateTime)

    with pytest.raises(HTTPException) as exc:
        place_user_order(
            db,
            order_data["user"],
            "valid-test-confirmation-123456",
        )

    assert exc.value.status_code == 400
    assert "expired" in exc.value.detail.lower()
    db.refresh(order)

    assert order.status == "PENDING_CONFIRMATION"
    assert order.confirmation_used is False


def test_missing_expiry_is_rejected(db, order_data):
    order = order_data["order"]
    order.confirmation_expires_at = None
    db.commit()

    with pytest.raises(HTTPException) as exc:
        place_user_order(
            db,
            order_data["user"],
            "valid-test-confirmation-123456",
        )

    assert exc.value.status_code == 400
    assert "expired" in exc.value.detail.lower()


def test_high_value_order_requires_second_confirmation(
    db, order_data, monkeypatch
):
    from datetime import datetime as RealDateTime

    order = order_data["order"]
    user = order_data["user"]

    user.budget = 5000
    order.total_amount = 2500
    db.commit()

    class NaiveDateTime:
        @staticmethod
        def now(tz=None):
            return RealDateTime.now(timezone.utc).replace(
                tzinfo=None
            )

    monkeypatch.setattr(order_service, "datetime", NaiveDateTime)

    first_result = place_user_order(
        db,
        user,
        "valid-test-confirmation-123456",
    )

    assert first_result["requires_additional_confirmation"] is True
    assert first_result["status"] == "PENDING_HIGH_VALUE_CONFIRMATION"
    assert first_result["confirmation_id"]
    assert (
        first_result["confirmation_id"]
        != "valid-test-confirmation-123456"
    )

    second_result = place_user_order(
        db,
        user,
        first_result["confirmation_id"],
    )

    assert second_result["status"] == "PLACED"
    assert second_result["requires_additional_confirmation"] is False
    # Original confirmation must no longer be valid.
    with pytest.raises(HTTPException) as exc:
        place_user_order(
            db,
            user,
            "valid-test-confirmation-123456",
        )

    assert exc.value.status_code == 404

    # Final order state must be secure.
    db.refresh(order)

    assert order.status == "PLACED"
    assert order.confirmation_used is True
