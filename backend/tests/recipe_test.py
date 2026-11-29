import pytest
from app.db.models.ingredients_db import IngredientsDb
from app.db.models.product_db import MeasurementType, ProductDb
from app.db.models.recipe_db import RecipeDb
from app.db.models.recipe_db import RecipeDifficulty as DbRecipeDifficulty
from app.db.models.recipes_products_db import RecipesProductsDb
from app.db.models.user_db import UserDb
from app.db.models.users_products_db import UsersProductsDb
from app.errors.recipe_errors import RecipeSortRequiresUserError

pytestmark = pytest.mark.integration


def test_list_recipes_reads_database_and_calculates_nutrition(
    api_client, seeded_recipe
):
    response = api_client.post("/api/v1/recipe", json={})

    assert response.status_code == 200
    recipe = response.json()["recipes"][0]
    assert recipe["recipe"]["name"] == seeded_recipe.name
    assert recipe["recipe"]["recipes_products"][0]["product_name"] == "Apple"
    assert recipe["recipe_nutrition"]["calories"] == 178
    assert recipe["recipe_nutrition"]["protein"] == 2.2
    assert recipe["recipe_nutrition"]["carbs"] == 45.6
    assert recipe["recipe_nutrition"]["fat"] == 0.6


def _make_product(id_ml: int, name: str) -> ProductDb:
    return ProductDb(
        id_ml=id_ml,
        name=name,
        measurement_type=MeasurementType.WEIGHT,
        ingredients=IngredientsDb(
            calories=50,
            protein=1,
            fat=1,
            carbs=10,
            average_size=100,
            shelf_life=7,
        ),
    )


def _make_recipe(name: str, products: list[ProductDb]) -> RecipeDb:
    return RecipeDb(
        name=name,
        time=10,
        difficulty=DbRecipeDifficulty.EASY,
        is_vegetarian=True,
        is_gluten_free=True,
        instruction="Mix.",
        recipes_products=[
            RecipesProductsDb(product=product, quantity_measurement=100, quantity=1)
            for product in products
        ],
    )


def _fridge_entry(user: UserDb, product: ProductDb) -> UsersProductsDb:
    return UsersProductsDb(
        user_id=user.id,
        product_id=product.id,
        quantity_measurement=100,
        total_measurement=100,
    )


@pytest.fixture
def products_match_setup(db_session):
    """
    User owns A and B (A twice). Another user owns C.

    full: A, B       -> owned A, B
    half: B, C       -> owned B
    big:  A, B, C, D -> owned A, B
    none: C          -> owned nothing
    """
    a, b, c, d = (
        _make_product(101, "A"),
        _make_product(102, "B"),
        _make_product(103, "C"),
        _make_product(104, "D"),
    )
    user = UserDb(name="Fridge owner")
    other_user = UserDb(name="Other fridge owner")
    db_session.add_all([a, b, c, d, user, other_user])
    db_session.flush()

    recipes = {
        "full": _make_recipe("full", [a, b]),
        "half": _make_recipe("half", [b, c]),
        "big": _make_recipe("big", [a, b, c, d]),
        "none": _make_recipe("none", [c]),
    }
    db_session.add_all(recipes.values())
    db_session.add_all(
        [
            _fridge_entry(user, a),
            _fridge_entry(user, a),
            _fridge_entry(user, b),
            _fridge_entry(other_user, c),
        ]
    )
    db_session.commit()
    return user, {"A": a, "B": b, "C": c, "D": d}


def _owned_ids_by_recipe(response) -> dict[str, list[int] | None]:
    return {
        item["recipe"]["name"]: item["owned_product_ids"]
        for item in response.json()["recipes"]
    }


def test_list_recipes_without_user_has_no_owned_product_ids(
    api_client, products_match_setup
):
    response = api_client.post("/api/v1/recipe", json={})

    assert response.status_code == 200
    assert all(ids is None for ids in _owned_ids_by_recipe(response).values())


def test_list_recipes_with_user_returns_owned_product_ids(
    api_client, products_match_setup
):
    user, products = products_match_setup
    a_id, b_id = products["A"].id, products["B"].id

    response = api_client.post("/api/v1/recipe", json={"user_id": user.id})

    assert response.status_code == 200
    assert _owned_ids_by_recipe(response) == {
        "full": sorted([a_id, b_id]),
        "half": [b_id],
        "big": sorted([a_id, b_id]),
        "none": [],
    }


def test_list_recipes_sorts_by_owned_products_count(api_client, products_match_setup):
    user, _ = products_match_setup

    response = api_client.post(
        "/api/v1/recipe",
        json={
            "user_id": user.id,
            "sort": {"field": "owned_products_count", "order": "desc"},
        },
    )

    assert response.status_code == 200
    names = [item["recipe"]["name"] for item in response.json()["recipes"]]
    assert names == ["full", "big", "half", "none"]


def test_list_recipes_sort_by_owned_products_without_user_raises_error(api_client):
    with pytest.raises(
        RecipeSortRequiresUserError,
        match="user_id is required to sort by owned products.",
    ):
        api_client.post(
            "/api/v1/recipe",
            json={"sort": {"field": "owned_products_count", "order": "desc"}},
        )
