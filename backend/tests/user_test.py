from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from app.db.models.ingredients_db import IngredientsDb
from app.db.models.product_db import MeasurementType, ProductDb
from app.db.models.recipe_db import RecipeDb
from app.db.models.recipe_db import RecipeDifficulty as DbRecipeDifficulty
from app.db.models.recipes_products_db import RecipesProductsDb
from app.db.models.user_db import UserDb
from app.db.models.users_meals_db import UsersMealsDb
from app.db.models.users_products_db import UsersProductsDb
from app.db.queries.users_product_query import (
    UsersProductQuery,
    UsersProductSortColumn,
)
from app.db.repositories.user_repository import list_users_products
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
    assert user_product["product_name"] == "Apple"
    assert user_product["measurement"] == "g"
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


def test_add_user_product_defaults_unit_to_average_size(
    api_client, seeded_user, seeded_product
):
    api_client.post(
        "/api/v1/user/product",
        json={"user_id": seeded_user.id, "product_id": seeded_product.id, "quantity": 3},
    )

    response = api_client.post(
        "/api/v1/user/products", json={"user_id": seeded_user.id}
    )

    [user_product] = response.json()["users_products"]
    assert user_product["quantity"] == 3
    assert user_product["quantity_measurement"] == 120
    assert user_product["total_measurement"] == 360


def test_list_user_products_keeps_package_size_after_meal(
    api_client, db_session, seeded_user
):
    milk = ProductDb(
        id_ml=301,
        name="Milk",
        measurement_type=MeasurementType.VOLUME,
        ingredients=IngredientsDb(
            calories=50, protein=3, fat=2, carbs=5, average_size=1000, shelf_life=7
        ),
    )
    recipe = RecipeDb(
        name="Glass of milk",
        time=1,
        difficulty=DbRecipeDifficulty.EASY,
        is_vegetarian=True,
        is_gluten_free=True,
        instruction="Pour.",
        recipes_products=[
            RecipesProductsDb(product=milk, quantity=1, quantity_measurement=200)
        ],
    )
    db_session.add(recipe)
    db_session.commit()
    _add_fridge_product(db_session, seeded_user, milk, 2)

    _add_meal(api_client, seeded_user, recipe, consume_products=True)
    response = api_client.post(
        "/api/v1/user/products", json={"user_id": seeded_user.id}
    )

    [user_product] = response.json()["users_products"]
    assert user_product["quantity"] == 1.8
    assert user_product["quantity_measurement"] == 1000
    assert user_product["total_measurement"] == 1800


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
    other_user = UserDb(name="Other user")
    db_session.add(other_user)
    db_session.flush()
    other_users_meal = UsersMealsDb(
        user_id=other_user.id,
        recipe_id=seeded_recipe.id,
        created_at=day.replace(hour=12),
    )
    db_session.add_all([breakfast, dinner, previous_day, next_day, other_users_meal])
    db_session.commit()

    response = api_client.get(
        "/api/v1/user/meals",
        params={"user_id": seeded_user.id, "date": "2026-05-10"},
    )

    assert response.status_code == 200
    users_meals = response.json()["users_meals"]
    assert [meal["id"] for meal in users_meals] == [breakfast.id, dinner.id]
    assert [meal["quantity"] for meal in users_meals] == [0.5, 1.5]


def test_list_user_meals_returns_empty_list_for_day_without_meals(
    api_client, seeded_user
):
    response = api_client.get(
        "/api/v1/user/meals",
        params={"user_id": seeded_user.id, "date": "2000-01-01"},
    )

    assert response.status_code == 200
    assert response.json() == {"users_meals": []}


def _add_fridge_product(
    db_session,
    user,
    product,
    quantity,
    quantity_measurement=None,
    created_at=None,
):
    unit = Decimal(
        str(
            quantity_measurement
            if quantity_measurement is not None
            else product.ingredients.average_size
        )
    )
    users_product = UsersProductsDb(
        user_id=user.id,
        product_id=product.id,
        quantity_measurement=unit,
        total_measurement=Decimal(quantity) * unit,
    )
    if created_at is not None:
        users_product.created_at = created_at
    db_session.add(users_product)
    db_session.commit()
    return users_product.id


@dataclass(frozen=True)
class FridgeRow:
    id: int
    quantity: float
    total_measurement: Decimal
    quantity_measurement: Decimal
    created_at: datetime


def _fridge(db_session, user) -> list[FridgeRow]:
    """Reads the fridge the same way the API does, oldest entries first."""
    db_session.expire_all()
    items = list_users_products(
        db_session,
        UsersProductQuery(
            user_id=user.id,
            sort_by=UsersProductSortColumn.CREATED_AT,
        ),
    )
    return [
        FridgeRow(
            id=item.users_product.id,
            quantity=item.quantity,
            total_measurement=item.users_product.total_measurement,
            quantity_measurement=item.users_product.quantity_measurement,
            created_at=item.users_product.created_at,
        )
        for item in items
    ]


def _add_meal(api_client, user, recipe, **extra):
    return api_client.post(
        "/api/v1/user/meal",
        json={"user_id": user.id, "recipe_id": recipe.id, **extra},
    )


# seeded_recipe needs 2 x 100 g of seeded_product (Apple, average_size 120 g),
# so one portion consumes 200 g.


def test_add_user_meal_does_not_consume_products_by_default(
    api_client, db_session, seeded_user, seeded_recipe, seeded_product
):
    _add_fridge_product(db_session, seeded_user, seeded_product, 2, 100)

    response = _add_meal(api_client, seeded_user, seeded_recipe)

    assert response.status_code == 201
    assert response.json()["consumed_products"] is None
    [fridge_product] = _fridge(db_session, seeded_user)
    assert fridge_product.quantity == 2
    assert fridge_product.quantity_measurement == Decimal("100")


def test_add_user_meal_consumes_products_proportionally_to_quantity(
    api_client, db_session, seeded_user, seeded_recipe, seeded_product
):
    _add_fridge_product(db_session, seeded_user, seeded_product, 2, 100)

    response = _add_meal(
        api_client, seeded_user, seeded_recipe, quantity=0.5, consume_products=True
    )

    assert response.status_code == 201
    assert response.json()["consumed_products"] == [
        {
            "product_id": seeded_product.id,
            "unit": "g",
            "required_amount": 100.0,
            "consumed_amount": 100.0,
            "missing_amount": 0.0,
        }
    ]
    [fridge_product] = _fridge(db_session, seeded_user)
    assert fridge_product.quantity == 1
    assert fridge_product.quantity_measurement == Decimal("100")


def test_add_user_meal_removes_product_when_not_enough(
    api_client, db_session, seeded_user, seeded_recipe, seeded_product
):
    _add_fridge_product(db_session, seeded_user, seeded_product, 1, 50)

    response = _add_meal(api_client, seeded_user, seeded_recipe, consume_products=True)

    assert response.status_code == 201
    assert response.json()["consumed_products"] == [
        {
            "product_id": seeded_product.id,
            "unit": "g",
            "required_amount": 200.0,
            "consumed_amount": 50.0,
            "missing_amount": 150.0,
        }
    ]
    assert _fridge(db_session, seeded_user) == []


def test_add_user_meal_without_products_in_fridge_still_adds_meal(
    api_client, db_session, seeded_user, seeded_recipe, seeded_product
):
    response = _add_meal(api_client, seeded_user, seeded_recipe, consume_products=True)

    assert response.status_code == 201
    assert response.json()["consumed_products"] == [
        {
            "product_id": seeded_product.id,
            "unit": "g",
            "required_amount": 200.0,
            "consumed_amount": 0.0,
            "missing_amount": 200.0,
        }
    ]
    assert db_session.get(UsersMealsDb, response.json()["id"]) is not None


def test_add_user_meal_consumes_oldest_products_first(
    api_client, db_session, seeded_user, seeded_recipe, seeded_product
):
    now = datetime.now(timezone.utc)
    older_id = _add_fridge_product(
        db_session,
        seeded_user,
        seeded_product,
        1,
        150,
        created_at=now - timedelta(days=2),
    )
    newer_id = _add_fridge_product(
        db_session,
        seeded_user,
        seeded_product,
        1,
        100,
        created_at=now - timedelta(days=1),
    )

    response = _add_meal(api_client, seeded_user, seeded_recipe, consume_products=True)

    assert response.status_code == 201
    [fridge_product] = _fridge(db_session, seeded_user)
    assert fridge_product.id == newer_id != older_id
    assert fridge_product.total_measurement == Decimal("50")
    assert fridge_product.quantity_measurement == Decimal("100")
    assert fridge_product.quantity == Decimal("0.5")


def test_add_user_meal_uses_average_size_when_measurement_missing(
    api_client, db_session, seeded_user, seeded_recipe, seeded_product
):
    _add_fridge_product(db_session, seeded_user, seeded_product, 3)

    response = _add_meal(api_client, seeded_user, seeded_recipe, consume_products=True)

    assert response.status_code == 201
    [fridge_product] = _fridge(db_session, seeded_user)
    assert fridge_product.total_measurement == Decimal("160")
    assert fridge_product.quantity_measurement == Decimal("120")


def test_add_user_meal_keeps_pieces_when_remainder_is_whole(
    api_client, db_session, seeded_user, seeded_recipe, seeded_product
):
    _add_fridge_product(db_session, seeded_user, seeded_product, 5, 100)

    response = _add_meal(api_client, seeded_user, seeded_recipe, consume_products=True)

    assert response.status_code == 201
    [fridge_product] = _fridge(db_session, seeded_user)
    assert fridge_product.quantity == 3
    assert fridge_product.quantity_measurement == Decimal("100")


def test_add_user_meal_for_missing_recipe_does_not_touch_fridge(
    api_client, db_session, seeded_user, seeded_product
):
    _add_fridge_product(db_session, seeded_user, seeded_product, 2, 100)

    with pytest.raises(RecipeNotFoundError):
        api_client.post(
            "/api/v1/user/meal",
            json={
                "user_id": seeded_user.id,
                "recipe_id": 999_999,
                "consume_products": True,
            },
        )

    [fridge_product] = _fridge(db_session, seeded_user)
    assert fridge_product.quantity == 2


def _make_product_with_recipe(
    db_session, name, id_ml, measurement_type, recipe_quantity, recipe_measurement
):
    product = ProductDb(
        id_ml=id_ml,
        name=name,
        measurement_type=measurement_type,
        ingredients=IngredientsDb(
            calories=100,
            protein=1,
            fat=1,
            carbs=1,
            average_size=recipe_measurement,
            shelf_life=30,
        ),
    )
    recipe = RecipeDb(
        name=f"{name} dish",
        time=10,
        difficulty=DbRecipeDifficulty.EASY,
        is_vegetarian=True,
        is_gluten_free=True,
        instruction="Cook.",
        recipes_products=[
            RecipesProductsDb(
                product=product,
                quantity=recipe_quantity,
                quantity_measurement=recipe_measurement,
            )
        ],
    )
    db_session.add(recipe)
    db_session.commit()
    return product, recipe


@pytest.fixture
def eggs_recipe(db_session):
    """Countable product: the recipe needs 7 eggs (60 g each)."""
    return _make_product_with_recipe(
        db_session, "Egg", 201, MeasurementType.COUNTABLE, 7, 60
    )


@pytest.fixture
def flour_recipe(db_session):
    """Weight product: the recipe needs 1 x 1000 g of flour."""
    return _make_product_with_recipe(
        db_session, "Flour", 202, MeasurementType.WEIGHT, 1, 1000
    )


# 7 eggs x portion: 0.5 -> 3.5, 0.6 -> 4.2, 0.54 -> 3.78 eggs needed.
# Pieces leave the fridge rounded up to a half: 3.5 -> 3.5, 4.2 -> 4.5, 3.78 -> 4.
COUNTABLE_CASES = [
    ("0.5", 3.5, Decimal("1.5")),
    ("0.6", 4.2, Decimal("0.5")),
    ("0.54", 3.78, Decimal("1")),
]


@pytest.mark.parametrize(("portion", "required", "left"), COUNTABLE_CASES)
def test_add_user_meal_rounds_countable_products_up_to_half(
    api_client, db_session, seeded_user, eggs_recipe, portion, required, left
):
    eggs, recipe = eggs_recipe
    _add_fridge_product(db_session, seeded_user, eggs, 5, 60)

    response = _add_meal(
        api_client, seeded_user, recipe, quantity=portion, consume_products=True
    )

    assert response.status_code == 201
    assert response.json()["consumed_products"] == [
        {
            "product_id": eggs.id,
            "unit": "pcs",
            "required_amount": required,
            "consumed_amount": required,
            "missing_amount": 0.0,
        }
    ]
    [fridge_product] = _fridge(db_session, seeded_user)
    assert fridge_product.quantity == left
    [record] = db_session.get(UsersMealsDb, response.json()["id"]).consumed_products
    assert record.consumed_amount == Decimal(str(required))


@pytest.mark.parametrize(("portion", "required", "left"), COUNTABLE_CASES)
def test_remove_user_meal_restores_countable_products(
    api_client, db_session, seeded_user, eggs_recipe, portion, required, left
):
    eggs, recipe = eggs_recipe
    _add_fridge_product(db_session, seeded_user, eggs, 5, 60)
    meal_id = _add_meal(
        api_client, seeded_user, recipe, quantity=portion, consume_products=True
    ).json()["id"]

    response = api_client.delete(f"/api/v1/user/meal/{meal_id}")

    assert response.status_code == 204
    [fridge_product] = _fridge(db_session, seeded_user)
    assert fridge_product.quantity == 5
    assert db_session.get(UsersMealsDb, meal_id) is None


def test_remove_user_meal_restores_products_across_entries(
    api_client, db_session, seeded_user, eggs_recipe
):
    eggs, recipe = eggs_recipe
    now = datetime.now(timezone.utc)
    older_created_at = now - timedelta(days=3)
    _add_fridge_product(
        db_session, seeded_user, eggs, 2, 60, created_at=older_created_at
    )
    newer_id = _add_fridge_product(
        db_session, seeded_user, eggs, 3, 60, created_at=now - timedelta(days=1)
    )

    meal_id = _add_meal(
        api_client, seeded_user, recipe, quantity=0.5, consume_products=True
    ).json()["id"]

    [left] = _fridge(db_session, seeded_user)
    assert (left.id, left.quantity) == (newer_id, Decimal("1.5"))

    api_client.delete(f"/api/v1/user/meal/{meal_id}")

    restored = sorted(_fridge(db_session, seeded_user), key=lambda p: p.created_at)
    assert [p.quantity for p in restored] == [2, 3]
    assert restored[0].created_at == older_created_at
    assert restored[1].id == newer_id


def test_remove_user_meal_restores_only_what_was_in_fridge(
    api_client, db_session, seeded_user, flour_recipe
):
    flour, recipe = flour_recipe
    created_at = datetime.now(timezone.utc) - timedelta(days=5)
    _add_fridge_product(db_session, seeded_user, flour, 1, 800, created_at=created_at)

    add_response = _add_meal(api_client, seeded_user, recipe, consume_products=True)

    assert add_response.json()["consumed_products"] == [
        {
            "product_id": flour.id,
            "unit": "g",
            "required_amount": 1000.0,
            "consumed_amount": 800.0,
            "missing_amount": 200.0,
        }
    ]
    assert _fridge(db_session, seeded_user) == []

    api_client.delete(f"/api/v1/user/meal/{add_response.json()['id']}")

    [restored] = _fridge(db_session, seeded_user)
    assert restored.total_measurement == Decimal("800")
    assert restored.quantity_measurement == Decimal("800")
    assert restored.created_at == created_at


def test_remove_user_meal_can_skip_restoring_products(
    api_client, db_session, seeded_user, eggs_recipe
):
    eggs, recipe = eggs_recipe
    _add_fridge_product(db_session, seeded_user, eggs, 5, 60)
    meal_id = _add_meal(
        api_client, seeded_user, recipe, quantity=0.5, consume_products=True
    ).json()["id"]

    response = api_client.delete(
        f"/api/v1/user/meal/{meal_id}", params={"restore_products": False}
    )

    assert response.status_code == 204
    [fridge_product] = _fridge(db_session, seeded_user)
    assert fridge_product.quantity == Decimal("1.5")


def test_list_user_meals_requires_user_id_and_valid_date(api_client):
    missing_date = api_client.get("/api/v1/user/meals", params={"user_id": 1})
    missing_user = api_client.get("/api/v1/user/meals", params={"date": "2026-05-10"})
    invalid_date = api_client.get(
        "/api/v1/user/meals", params={"user_id": 1, "date": "not-a-date"}
    )

    assert missing_date.status_code == 422
    assert missing_user.status_code == 422
    assert invalid_date.status_code == 422
