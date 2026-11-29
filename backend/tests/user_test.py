from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from app.db.models.user_db import UserDb
from app.db.models.users_meals_db import UsersMealsDb
from app.errors.product_errors import ProductNotFoundError
from app.errors.recipe_errors import RecipeNotFoundError
from app.errors.user_errors import (
    UserNotFoundError,
    UsersMealNotFoundError,
    UsersProductNotFoundError,
)
from app.schemas.user import AddProductToUserRequest
from app.services.user_service import UserService

pytestmark = pytest.mark.integration


def test_add_and_list_user_product_uses_database(
    api_client, db_session, seeded_product, seeded_user
):
    other_user = UserDb(name="Other user")
    db_session.add(other_user)
    db_session.commit()

    payload = AddProductToUserRequest(
        user_id=seeded_user.id,
        product_id=seeded_product.id,
        quantity=2,
        quantity_measurement=100,
    ).model_dump(mode="json")

    add_response = api_client.post("/api/v1/user/product", json=payload)

    assert add_response.status_code == 201

    other_payload = AddProductToUserRequest(
        user_id=other_user.id,
        product_id=seeded_product.id,
    ).model_dump(mode="json")
    other_add_response = api_client.post("/api/v1/user/product", json=other_payload)
    assert other_add_response.status_code == 201

    list_response = api_client.post(
        "/api/v1/user/products",
        json={"user_id": seeded_user.id},
    )

    assert list_response.status_code == 200
    user_product = list_response.json()["users_products"][0]
    assert user_product["product_id"] == seeded_product.id
    assert user_product["quantity"] == 2
    assert user_product["quantity_measurement"] == 100
    assert user_product["total_measurement"] == 200
    assert user_product["shelf_life_left"] == 7

    other_list_response = api_client.post(
        "/api/v1/user/products",
        json={"user_id": other_user.id},
    )
    assert other_list_response.status_code == 200
    assert len(other_list_response.json()["users_products"]) == 1
    assert (
        other_list_response.json()["users_products"][0]["product_id"]
        == seeded_product.id
    )


def test_add_product_to_missing_user_raises_not_found(api_client, seeded_product):
    payload = AddProductToUserRequest(
        user_id=999_999,
        product_id=seeded_product.id,
    ).model_dump(mode="json")

    with pytest.raises(UserNotFoundError):
        api_client.post("/api/v1/user/product", json=payload)


def test_add_missing_product_to_user_raises_not_found(api_client, seeded_user):
    payload = AddProductToUserRequest(
        user_id=seeded_user.id,
        product_id=999_999,
    ).model_dump(mode="json")

    with pytest.raises(ProductNotFoundError):
        api_client.post("/api/v1/user/product", json=payload)


def test_list_user_products_requires_user_id(api_client):
    response = api_client.post("/api/v1/user/products", json={})

    assert response.status_code == 422


def test_remove_user_product_uses_database(api_client, seeded_user, seeded_product):
    payload = AddProductToUserRequest(
        user_id=seeded_user.id,
        product_id=seeded_product.id,
    ).model_dump(mode="json")
    add_response = api_client.post("/api/v1/user/product", json=payload)

    assert add_response.status_code == 201

    list_response = api_client.post(
        "/api/v1/user/products",
        json={"user_id": seeded_user.id},
    )
    assert list_response.status_code == 200
    users_product_id = list_response.json()["users_products"][0]["id"]

    remove_response = api_client.delete(f"/api/v1/user/product/{users_product_id}")

    assert remove_response.status_code == 204

    list_after_removal = api_client.post(
        "/api/v1/user/products",
        json={"user_id": seeded_user.id},
    )
    assert list_after_removal.status_code == 200
    assert list_after_removal.json()["users_products"] == []


def test_remove_missing_user_product_raises_not_found(db_session):
    with pytest.raises(UsersProductNotFoundError, match="User's product not found."):
        UserService.remove_users_product(999_999, db_session)


def test_remove_user_meal_uses_database(
    api_client, db_session, seeded_user, seeded_recipe
):
    users_meal = UsersMealsDb(user_id=seeded_user.id, recipe_id=seeded_recipe.id)
    db_session.add(users_meal)
    db_session.commit()
    users_meal_id = users_meal.id

    remove_response = api_client.delete(f"/api/v1/user/meal/{users_meal_id}")

    assert remove_response.status_code == 204
    db_session.expire_all()
    assert db_session.get(UsersMealsDb, users_meal_id) is None


def test_remove_missing_user_meal_raises_not_found(api_client):
    with pytest.raises(UsersMealNotFoundError, match="User's meal not found."):
        api_client.delete("/api/v1/user/meal/999999")


def test_add_user_meal_defaults_quantity_to_one(api_client, seeded_user, seeded_recipe):
    response = api_client.post(
        "/api/v1/user/meal",
        json={"user_id": seeded_user.id, "recipe_id": seeded_recipe.id},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["user_id"] == seeded_user.id
    assert body["recipe_id"] == seeded_recipe.id
    assert body["quantity"] == 1


def test_add_user_meal_stores_fractional_quantity(
    api_client, db_session, seeded_user, seeded_recipe
):
    response = api_client.post(
        "/api/v1/user/meal",
        json={
            "user_id": seeded_user.id,
            "recipe_id": seeded_recipe.id,
            "quantity": 0.75,
        },
    )

    assert response.status_code == 201
    assert response.json()["quantity"] == 0.75
    users_meal = db_session.get(UsersMealsDb, response.json()["id"])
    assert users_meal.quantity == Decimal("0.75")


@pytest.mark.parametrize("quantity", [0, -1, -0.5, 0.001])
def test_add_user_meal_rejects_invalid_quantity(
    api_client, seeded_user, seeded_recipe, quantity
):
    response = api_client.post(
        "/api/v1/user/meal",
        json={
            "user_id": seeded_user.id,
            "recipe_id": seeded_recipe.id,
            "quantity": quantity,
        },
    )

    assert response.status_code == 422


def test_add_meal_to_missing_user_raises_not_found(api_client, seeded_recipe):
    with pytest.raises(UserNotFoundError):
        api_client.post(
            "/api/v1/user/meal",
            json={"user_id": 999_999, "recipe_id": seeded_recipe.id},
        )


def test_add_missing_recipe_to_user_raises_not_found(api_client, seeded_user):
    with pytest.raises(RecipeNotFoundError):
        api_client.post(
            "/api/v1/user/meal",
            json={"user_id": seeded_user.id, "recipe_id": 999_999},
        )


def test_list_user_meals_returns_only_meals_from_given_day(
    api_client, db_session, seeded_user, seeded_recipe
):
    day = datetime(2026, 5, 10, 12, 0, tzinfo=timezone.utc)
    breakfast = UsersMealsDb(
        user_id=seeded_user.id,
        recipe_id=seeded_recipe.id,
        quantity=Decimal("0.5"),
        created_at=day.replace(hour=8),
    )
    dinner = UsersMealsDb(
        user_id=seeded_user.id,
        recipe_id=seeded_recipe.id,
        quantity=Decimal("1.5"),
        created_at=day.replace(hour=18),
    )
    previous_day = UsersMealsDb(
        user_id=seeded_user.id,
        recipe_id=seeded_recipe.id,
        created_at=day - timedelta(days=1),
    )
    next_day = UsersMealsDb(
        user_id=seeded_user.id,
        recipe_id=seeded_recipe.id,
        created_at=day + timedelta(days=1),
    )
    db_session.add_all([breakfast, dinner, previous_day, next_day])
    db_session.commit()

    response = api_client.get("/api/v1/user/meals", params={"date": "2026-05-10"})

    assert response.status_code == 200
    users_meals = response.json()["users_meals"]
    assert [meal["id"] for meal in users_meals] == [breakfast.id, dinner.id]
    assert [meal["quantity"] for meal in users_meals] == [0.5, 1.5]


def test_list_user_meals_returns_empty_list_for_day_without_meals(api_client):
    response = api_client.get("/api/v1/user/meals", params={"date": "2000-01-01"})

    assert response.status_code == 200
    assert response.json() == {"users_meals": []}


def test_list_user_meals_requires_valid_date(api_client):
    missing = api_client.get("/api/v1/user/meals")
    invalid = api_client.get("/api/v1/user/meals", params={"date": "not-a-date"})

    assert missing.status_code == 422
    assert invalid.status_code == 422
