
import uuid

import httpx
import pytest
from backend.app.routes import cart as cart_route
from backend.app.routes import order_tracking as tracking_route
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from backend.app.rate_limit import limiter
from backend.app.main import app
from backend.app.database import Base, get_db
from backend.app.routes import orders as orders_route
from backend.app.models import (
    User,
    Restaurant,
    Dish,
    CartItem,
    Order,
)
from backend.app.routes.cart import get_current_user


@pytest.fixture
def api_data():
    # Create an isolated in-memory SQLite database.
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

    db = TestingSession()

    user_a = User(
        id=str(uuid.uuid4()),
        api_token="user-a-test-token",
        diet="veg",
        allergens=[],
        city="Bengaluru",
        budget=500,
    )

    user_b = User(
        id=str(uuid.uuid4()),
        api_token="user-b-test-token",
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
        name="Test Idli",
        veg_type="veg",
        jain_friendly=True,
        spice_level=1,
        allergens=[],
        price=100,
        prep_minutes=10,
        rating=4.5,
    )

    db.add_all([user_a, user_b, restaurant, dish])
    db.flush()

    # Cart item belongs to User B.
    cart_item = CartItem(
        user_id=user_b.id,
        dish_id=dish.id,
        quantity=2,
    )

    # Pending order belongs to User B.
    order = Order(
        id=str(uuid.uuid4()),
        user_id=user_b.id,
        status="PENDING_CONFIRMATION",
        total_amount=200,
        confirmation_id="other-user-confirmation-123456",
        confirmation_used=False,
    )

    db.add_all([cart_item, order])
    db.commit()

    # Override only the database dependency.
    # Keep the real get_current_user authentication logic.
    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    try:
        yield {
            "db": db,
            "user_a": user_a,
            "user_b": user_b,
            "dish": dish,
            "cart_item": cart_item,
            "order": order,
        }

    finally:
        app.dependency_overrides.clear()
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def anyio_backend():
    return "asyncio"


async def make_request(method, path, token=None, json=None):
    headers = {}

    if token is not None:
        headers["Authorization"] = f"Bearer {token}"

    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(
        transport=transport,
        base_url="http://testserver",
    ) as client:
        return await client.request(
            method,
            path,
            headers=headers,
            json=json,
        )


@pytest.mark.anyio
async def test_missing_token_is_rejected(api_data):
    response = await make_request(
        "GET",
        "/api/cart/",
    )

    assert response.status_code == 401


@pytest.mark.anyio
async def test_invalid_token_is_rejected(api_data):
    response = await make_request(
        "GET",
        "/api/cart/",
        token="invalid-test-token",
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or expired token."


@pytest.mark.anyio
async def test_valid_token_can_access_own_cart(api_data):
    response = await make_request(
        "GET",
        "/api/cart/",
        token="user-a-test-token",
    )

    assert response.status_code == 200


@pytest.mark.anyio
async def test_user_cannot_delete_another_users_cart_item(api_data):
    response = await make_request(
        "DELETE",
        "/api/cart/items/DTEST",
        token="user-a-test-token",
    )

    assert response.status_code == 404

    # Verify User B's cart item still exists.
    db = api_data["db"]
    cart_item = db.query(CartItem).filter(
        CartItem.user_id == api_data["user_b"].id,
        CartItem.dish_id == "DTEST",
    ).first()

    assert cart_item is not None


@pytest.mark.anyio
async def test_user_cannot_use_another_users_order_confirmation(api_data):
    response = await make_request(
        "POST",
        "/api/orders/place",
        token="user-a-test-token",
        json={
            "confirmation_id": "other-user-confirmation-123456"
        },
    )

    assert response.status_code == 404

    # Verify User B's order was not modified.
    db = api_data["db"]
    order = db.query(Order).filter(
        Order.id == api_data["order"].id
    ).first()

    assert order.status == "PENDING_CONFIRMATION"
    assert order.confirmation_used is False


@pytest.mark.anyio
async def test_evaluation_token_rate_limit(api_data):
    # Reset counters to make the test independent.
    limiter._storage.reset()

    profile = {
        "diet": "veg",
        "allergens": [],
        "city": "Bengaluru",
        "budget": 500,
    }

    try:
        # The first five requests should succeed.
        for attempt in range(5):
            response = await make_request(
                "POST",
                "/api/eval/token",
                json=profile,
            )

            assert response.status_code == 200, (
                f"Request {attempt + 1} unexpectedly returned "
                f"{response.status_code}: {response.text}"
            )

            assert response.json().get("token")

        # The sixth request should be rate-limited.
        response = await make_request(
            "POST",
            "/api/eval/token",
            json=profile,
        )

        assert response.status_code == 429

    finally:
        limiter._storage.reset()


@pytest.mark.anyio
async def test_agent_rate_limit(api_data, monkeypatch):
    from backend.app.routes import agent as agent_route

    limiter._storage.reset()

    async def fake_run_agent(message, token, session_id):
        return "Mocked agent response"

    class FakeSession:
        last_run_trace = {
            "tool_calls": [],
            "token_usage": {},
            "gemini_requests": 1,
            "errors": [],
        }

    async def fake_request_handler(
        message,
        token,
        session_id=None,
    ):
        agent_route.agent_sessions[session_id] = FakeSession()
        return await fake_run_agent(message, token, session_id)

    monkeypatch.setattr(
        agent_route,
        "run_agent",
        fake_request_handler,
    )

    try:
        for attempt in range(10):
            response = await make_request(
                "POST",
                "/api/agent/chat",
                token="user-a-test-token",
                json={"message": "Find vegetarian restaurants"},
            )

            assert response.status_code == 200, (
                f"Request {attempt + 1} returned "
                f"{response.status_code}: {response.text}"
            )

        response = await make_request(
            "POST",
            "/api/agent/chat",
            token="user-a-test-token",
            json={"message": "Find vegetarian restaurants"},
        )

        assert response.status_code == 429

    finally:
        limiter._storage.reset()
        for session_id in list(agent_route.agent_sessions):
            if session_id.startswith(
                f"{api_data['user_a'].id}:"
            ):
                agent_route.agent_sessions.pop(session_id, None)


@pytest.mark.anyio
async def test_add_cart_item_rate_limit(api_data, monkeypatch):
    limiter._storage.reset()

    class FakeCartItem:
        dish_id = "DTEST"
        quantity = 1

    def fake_add_item_to_cart(db, user, dish_id, quantity):
        return FakeCartItem()

    monkeypatch.setattr(
        cart_route,
        "add_item_to_cart",
        fake_add_item_to_cart,
    )

    try:
        for attempt in range(30):
            response = await make_request(
                "POST",
                "/api/cart/items",
                token="user-a-test-token",
                json={
                    "dish_id": "DTEST",
                    "quantity": 1,
                },
            )

            assert response.status_code == 200, (
                f"Request {attempt + 1} returned "
                f"{response.status_code}: {response.text}"
            )

        response = await make_request(
            "POST",
            "/api/cart/items",
            token="user-a-test-token",
            json={
                "dish_id": "DTEST",
                "quantity": 1,
            },
        )

        assert response.status_code == 429

    finally:
        limiter._storage.reset()


@pytest.mark.anyio
async def test_remove_cart_item_rate_limit(api_data):
    limiter._storage.reset()

    try:
        for attempt in range(30):
            response = await make_request(
                "DELETE",
                "/api/cart/items/DTEST",
                token="user-a-test-token",
            )

            # User A does not own this item.
            # The request still counts towards the rate limit.
            assert response.status_code == 404, (
                f"Request {attempt + 1} returned "
                f"{response.status_code}: {response.text}"
            )

        response = await make_request(
            "DELETE",
            "/api/cart/items/DTEST",
            token="user-a-test-token",
        )

        assert response.status_code == 429

    finally:
        limiter._storage.reset()


@pytest.mark.anyio
async def test_order_preview_rate_limit(api_data, monkeypatch):
    limiter._storage.reset()

    def fake_preview_user_order(db, user):
        return {
            "status": "PREVIEW",
            "total_amount": 200,
        }

    monkeypatch.setattr(
        orders_route,
        "preview_user_order",
        fake_preview_user_order,
    )

    try:
        for attempt in range(10):
            response = await make_request(
                "POST",
                "/api/orders/preview",
                token="user-a-test-token",
            )

            assert response.status_code == 200, (
                f"Request {attempt + 1} returned "
                f"{response.status_code}: {response.text}"
            )

        response = await make_request(
            "POST",
            "/api/orders/preview",
            token="user-a-test-token",
        )

        assert response.status_code == 429

    finally:
        limiter._storage.reset()


@pytest.mark.anyio
async def test_order_placement_rate_limit(api_data, monkeypatch):
    limiter._storage.reset()

    def fake_place_user_order(db, user, confirmation_id):
        return {
            "status": "PLACED",
            "order_id": "mock-order-id",
        }

    monkeypatch.setattr(
        orders_route,
        "place_user_order",
        fake_place_user_order,
    )

    try:
        for attempt in range(5):
            response = await make_request(
                "POST",
                "/api/orders/place",
                token="user-a-test-token",
                json={
                    "confirmation_id": "test-confirmation-123456789"
                },
            )

            assert response.status_code == 200, (
                f"Request {attempt + 1} returned "
                f"{response.status_code}: {response.text}"
            )

        response = await make_request(
            "POST",
            "/api/orders/place",
            token="user-a-test-token",
            json={
                "confirmation_id": "test-confirmation-123456789"
            },
        )

        assert response.status_code == 429

    finally:
        limiter._storage.reset()

@pytest.mark.anyio
async def test_simulation_is_blocked_in_production(api_data, monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")

    response = await make_request(
        "POST",
        f"/api/orders/{api_data['order'].id}/simulate",
        token="user-b-test-token",
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Endpoint not found."


@pytest.mark.anyio
async def test_simulation_is_blocked_when_app_env_is_missing(
    api_data, monkeypatch
):
    monkeypatch.delenv("APP_ENV", raising=False)

    response = await make_request(
        "POST",
        f"/api/orders/{api_data['order'].id}/simulate",
        token="user-b-test-token",
    )

    assert response.status_code == 404


@pytest.mark.anyio
async def test_user_cannot_simulate_another_users_order(
    api_data, monkeypatch
):
    monkeypatch.setenv("APP_ENV", "development")

    response = await make_request(
        "POST",
        f"/api/orders/{api_data['order'].id}/simulate",
        token="user-a-test-token",
    )

    assert response.status_code == 404


@pytest.mark.anyio
async def test_simulation_works_in_development(api_data, monkeypatch):
    monkeypatch.setenv("APP_ENV", "development")

    order = api_data["order"]
    order.status = "PLACED"
    api_data["db"].commit()

    response = await make_request(
        "POST",
        f"/api/orders/{order.id}/simulate",
        token="user-b-test-token",
    )

    assert response.status_code == 200

    api_data["db"].refresh(order)
    assert order.status == "ACCEPTED"


@pytest.mark.anyio
async def test_cancel_order_rate_limit(api_data, monkeypatch):
    limiter._storage.reset()

    def fake_cancel_user_order(db, user, order_id):
        return {"status": "CANCELLED"}

    monkeypatch.setattr(
        tracking_route,
        "cancel_user_order",
        fake_cancel_user_order,
    )

    try:
        for attempt in range(5):
            response = await make_request(
                "POST",
                f"/api/orders/{api_data['order'].id}/cancel",
                token="user-b-test-token",
            )

            assert response.status_code == 200, (
                f"Request {attempt + 1} returned "
                f"{response.status_code}: {response.text}"
            )

        response = await make_request(
            "POST",
            f"/api/orders/{api_data['order'].id}/cancel",
            token="user-b-test-token",
        )

        assert response.status_code == 429

    finally:
        limiter._storage.reset()

@pytest.mark.anyio
async def test_restaurant_search_respects_requested_limit(api_data):
    db = api_data["db"]

    restaurants = [
        Restaurant(
            id="RTEST2",
            name="Test Restaurant 2",
            city="Bengaluru",
            cuisine="Indian",
            description="Test restaurant",
            lat=12.97,
            lng=77.59,
            rating=4.9,
            is_open=True,
            price_band=2,
        ),
        Restaurant(
            id="RTEST3",
            name="Test Restaurant 3",
            city="Bengaluru",
            cuisine="Indian",
            description="Test restaurant",
            lat=12.97,
            lng=77.59,
            rating=4.8,
            is_open=True,
            price_band=2,
        ),
        Restaurant(
            id="RTEST4",
            name="Test Restaurant 4",
            city="Bengaluru",
            cuisine="Indian",
            description="Test restaurant",
            lat=12.97,
            lng=77.59,
            rating=4.7,
            is_open=True,
            price_band=2,
        ),
    ]

    db.add_all(restaurants)
    db.commit()

    response = await make_request(
        "GET",
        "/api/restaurants/?city=Bengaluru&limit=2",
    )

    assert response.status_code == 200

    results = response.json()

    assert len(results) == 2
    assert results[0]["id"] == "RTEST2"
    assert results[1]["id"] == "RTEST3"

@pytest.mark.anyio
async def test_restaurant_search_rejects_invalid_limit(api_data):
    for invalid_limit in [0, 51]:
        response = await make_request(
            "GET",
            f"/api/restaurants/?limit={invalid_limit}",
        )

        assert response.status_code == 422
