"""The logged-in user can neither see nor change another user's records."""

from datetime import timedelta
from decimal import Decimal

import pytest
from app.db.models.user_db import UserDb
from app.db.models.users_meals_db import UsersMealsDb
from app.db.models.users_products_db import UsersProductsDb
from app.db.models.users_weights_db import UsersWeightsDb
from app.utils.dates import utc_today

from tests.helpers import TEST_PASSWORD_HASH

pytestmark = pytest.mark.integration


@pytest.fixture
def other_user(db_session):
    user = UserDb(name="OtherUser", password_hash=TEST_PASSWORD_HASH)
    db_session.add(user)
    db_session.commit()
    return user


@pytest.fixture
def other_users_product(db_session, other_user, seeded_product):
    users_product = UsersProductsDb(
        user_id=other_user.id,
        product_id=seeded_product.id,
        quantity_measurement=Decimal("100"),
        total_measurement=Decimal("200"),
    )
    db_session.add(users_product)
    db_session.commit()
    return users_product


@pytest.fixture
def other_users_meal(db_session, other_user, seeded_recipe):
    users_meal = UsersMealsDb(user_id=other_user.id, recipe_id=seeded_recipe.id)
    db_session.add(users_meal)
    db_session.commit()
    return users_meal


@pytest.fixture
def other_users_weight(db_session, other_user):
    users_weight = UsersWeightsDb(
        user_id=other_user.id,
        weight_kg=Decimal("90.0"),
        date=utc_today() - timedelta(days=3),
    )
    db_session.add(users_weight)
    db_session.commit()
    return users_weight


def test_list_products_does_not_show_other_users_products(
    api_client, other_users_product
):
    response = api_client.post("/api/v1/user/products", json={})

    assert response.status_code == 200
    assert response.json()["users_products"] == []


def test_list_meals_does_not_show_other_users_meals(api_client, other_users_meal):
    response = api_client.get(
        "/api/v1/user/meals",
        params={"date": other_users_meal.created_at.date().isoformat()},
    )

    assert response.status_code == 200
    assert response.json()["users_meals"] == []


def test_remove_other_users_product_returns_not_found(
    api_client, db_session, other_users_product
):
    response = api_client.delete(f"/api/v1/user/product/{other_users_product.id}")

    assert response.status_code == 404
    db_session.expire_all()
    assert db_session.get(UsersProductsDb, other_users_product.id) is not None


def test_remove_other_users_meal_returns_not_found(
    api_client, db_session, other_users_meal
):
    response = api_client.delete(f"/api/v1/user/meal/{other_users_meal.id}")

    assert response.status_code == 404
    db_session.expire_all()
    assert db_session.get(UsersMealsDb, other_users_meal.id) is not None


def test_edit_other_users_weight_returns_not_found(
    api_client, db_session, other_users_weight
):
    response = api_client.put(
        f"/api/v1/user/weight/{other_users_weight.id}", json={"weight_kg": 50}
    )

    assert response.status_code == 404
    db_session.expire_all()
    assert db_session.get(UsersWeightsDb, other_users_weight.id).weight_kg == Decimal(
        "90.0"
    )


def test_remove_other_users_weight_returns_not_found(
    api_client, db_session, other_users_weight
):
    response = api_client.delete(f"/api/v1/user/weight/{other_users_weight.id}")

    assert response.status_code == 404
    db_session.expire_all()
    assert db_session.get(UsersWeightsDb, other_users_weight.id) is not None
