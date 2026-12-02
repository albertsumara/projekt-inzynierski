from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal

import pytest
from app.db.models.users_goals_db import (
    ACTIVE_GOAL_INDEX,
    ActivityLevel,
    GoalType,
    UsersGoalsDb,
)
from app.db.models.users_meals_db import UsersMealsDb
from app.db.models.users_profiles_db import Gender, UsersProfilesDb
from app.db.models.users_weights_db import UsersWeightsDb
from app.schemas.user.user_goal import SetUsersGoalRequest
from app.schemas.user.user_profile import SetUsersProfileRequest
from app.utils.dates import utc_today
from sqlalchemy.exc import IntegrityError

pytestmark = pytest.mark.integration


def _profile_payload(user_id, **extra) -> dict[str, object]:
    today = utc_today()
    values = {
        "user_id": user_id,
        "gender": Gender.MALE,
        "birth_date": date(today.year - 23, 1, 1),
        "height_cm": Decimal("180"),
    }
    values.update(extra)
    return SetUsersProfileRequest(**values).model_dump(mode="json")


def _goal_payload(user_id, **extra) -> dict[str, object]:
    values = {
        "user_id": user_id,
        "weight_kg": Decimal("78"),
        "activity_level": ActivityLevel.MODERATE,
        "goal_type": GoalType.LOSE,
        "target_weight_kg": Decimal("73"),
        "target_date": utc_today() + timedelta(days=70),
        "calories": 2200,
        "protein": 160,
        "fat": 60,
        "carbs": 255,
    }
    values.update(extra)
    return SetUsersGoalRequest(**values).model_dump(mode="json")


def test_set_users_profile_creates_and_updates_profile(
    api_client, seeded_user_without_profile
):
    user_id = seeded_user_without_profile.id

    create_response = api_client.put(
        "/api/v1/user/profile", json=_profile_payload(user_id)
    )
    update_response = api_client.put(
        "/api/v1/user/profile",
        json=_profile_payload(user_id, height_cm=Decimal("185")),
    )

    assert create_response.status_code == 200
    assert create_response.json()["age"] == 23
    assert create_response.json()["height_cm"] == 180
    assert update_response.status_code == 200
    assert update_response.json()["id"] == create_response.json()["id"]
    assert update_response.json()["height_cm"] == 185

    get_response = api_client.get("/api/v1/user/profile", params={"user_id": user_id})
    assert get_response.status_code == 200
    assert get_response.json()["height_cm"] == 185


def test_set_users_profile_for_missing_user_raises_not_found(api_client):
    response = api_client.put("/api/v1/user/profile", json=_profile_payload(999_999))

    assert response.status_code == 404


@pytest.mark.parametrize(
    "field_values",
    [
        {"birth_date": "2020-01-01"},
        {"height_cm": 0},
        {"gender": "unknown"},
    ],
)
def test_set_users_profile_rejects_invalid_values(
    api_client, seeded_user_without_profile, field_values
):
    payload = {**_profile_payload(seeded_user_without_profile.id), **field_values}

    response = api_client.put("/api/v1/user/profile", json=payload)

    assert response.status_code == 422


def test_get_missing_users_profile_raises_not_found(
    api_client, seeded_user_without_profile
):
    response = api_client.get(
        "/api/v1/user/profile",
        params={"user_id": seeded_user_without_profile.id},
    )

    assert response.status_code == 404


def test_propose_users_goal_uses_profile(api_client, seeded_user):
    response = api_client.post(
        "/api/v1/user/goal/proposal",
        json={
            "user_id": seeded_user.id,
            "weight_kg": 78,
            "activity_level": "moderate",
            "goal_type": "lose",
            "target_weight_kg": 73,
            "target_date": (utc_today() + timedelta(days=70)).isoformat(),
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "goal_type": "lose",
        "bmr": 1795,
        "tdee": 2782,
        "calorie_adjustment": -550,
        "calories": 2232,
        "protein": 156,
        "fat": 62,
        "carbs": 262,
        "estimated_target_date": (utc_today() + timedelta(days=70)).isoformat(),
        "warnings": [],
    }


def test_propose_maintenance_ignores_target(api_client, seeded_user):
    response = api_client.post(
        "/api/v1/user/goal/proposal",
        json={
            "user_id": seeded_user.id,
            "weight_kg": 78,
            "activity_level": "moderate",
            "goal_type": "maintain",
            "target_weight_kg": 70,
        },
    )

    assert response.status_code == 200
    assert response.json()["calories"] == 2782
    assert response.json()["estimated_target_date"] is None


def test_propose_users_goal_requires_profile(api_client, seeded_user_without_profile):
    response = api_client.post(
        "/api/v1/user/goal/proposal",
        json={
            "user_id": seeded_user_without_profile.id,
            "weight_kg": 78,
            "activity_level": "moderate",
            "goal_type": "maintain",
        },
    )

    assert response.status_code == 404


@pytest.mark.parametrize(
    "field_values",
    [
        {"target_weight_kg": None},
        {"target_date": None},
        {"target_date": "2000-01-01"},
        {"target_weight_kg": 80},
        {"goal_type": "gain"},
        {"activity_level": "lazy"},
        {"weight_kg": 0},
    ],
)
def test_propose_users_goal_rejects_invalid_target(
    api_client, seeded_user, field_values
):
    payload = {
        "user_id": seeded_user.id,
        "weight_kg": 78,
        "activity_level": "moderate",
        "goal_type": "lose",
        "target_weight_kg": 73,
        "target_date": (utc_today() + timedelta(days=70)).isoformat(),
        **field_values,
    }

    response = api_client.post("/api/v1/user/goal/proposal", json=payload)

    assert response.status_code == 422


def test_set_users_goal_closes_previous_goal(api_client, seeded_user):
    response = api_client.post("/api/v1/user/goal", json=_goal_payload(seeded_user.id))

    assert response.status_code == 201
    body = response.json()
    assert body["goal_type"] == "lose"
    assert body["calories"] == 2200
    assert body["valid_to"] is None

    progress = api_client.get(
        "/api/v1/user/progress", params={"user_id": seeded_user.id}
    ).json()
    previous_goal, new_goal = progress["users_goals"]
    assert previous_goal["goal_type"] == "maintain"
    assert previous_goal["valid_to"] == new_goal["valid_from"]
    assert new_goal["id"] == body["id"]
    assert new_goal["valid_to"] is None


def test_set_users_goal_keeps_users_values(api_client, seeded_user):
    response = api_client.post(
        "/api/v1/user/goal",
        json=_goal_payload(seeded_user.id, calories=1000, protein=0),
    )

    assert response.status_code == 201
    assert response.json()["calories"] == 1000
    assert response.json()["protein"] == 0


def test_set_users_goal_saves_weight_as_todays_weigh_in(api_client, seeded_user):
    response = api_client.post(
        "/api/v1/user/goal",
        json=_goal_payload(seeded_user.id, weight_kg=Decimal("81.5")),
    )

    assert response.status_code == 201
    weights = api_client.get(
        "/api/v1/user/progress", params={"user_id": seeded_user.id}
    ).json()["users_weights"]
    assert [(w["date"], w["weight_kg"]) for w in weights] == [
        (utc_today().isoformat(), 81.5)
    ]


def test_set_users_goal_overwrites_todays_weigh_in(api_client, seeded_user):
    weigh_in = api_client.post(
        "/api/v1/user/weight", json={"user_id": seeded_user.id, "weight_kg": 79}
    ).json()

    api_client.post(
        "/api/v1/user/goal",
        json=_goal_payload(seeded_user.id, weight_kg=Decimal("78.2")),
    )

    weights = api_client.get(
        "/api/v1/user/progress", params={"user_id": seeded_user.id}
    ).json()["users_weights"]
    assert len(weights) == 1
    assert weights[0]["id"] == weigh_in["id"]
    assert weights[0]["weight_kg"] == 78.2


def test_set_users_goal_requires_profile(api_client, seeded_user_without_profile):
    response = api_client.post(
        "/api/v1/user/goal",
        json=_goal_payload(seeded_user_without_profile.id),
    )

    assert response.status_code == 404


def test_get_users_goal_returns_goal_valid_on_given_day(api_client, seeded_user):
    seeded_goal = api_client.get(
        "/api/v1/user/goal", params={"user_id": seeded_user.id}
    ).json()
    new_goal = api_client.post(
        "/api/v1/user/goal", json=_goal_payload(seeded_user.id)
    ).json()

    yesterday = api_client.get(
        "/api/v1/user/goal",
        params={
            "user_id": seeded_user.id,
            "date": (utc_today() - timedelta(days=1)).isoformat(),
        },
    )
    today = api_client.get("/api/v1/user/goal", params={"user_id": seeded_user.id})

    assert yesterday.status_code == 200
    assert yesterday.json()["id"] == seeded_goal["id"]
    assert today.json()["id"] == new_goal["id"]


def test_get_users_goal_before_first_goal_raises_not_found(api_client, seeded_user):
    response = api_client.get(
        "/api/v1/user/goal",
        params={
            "user_id": seeded_user.id,
            "date": (utc_today() - timedelta(days=31)).isoformat(),
        },
    )

    assert response.status_code == 404


def test_expired_goal_switches_to_maintenance(
    api_client, db_session, seeded_user_without_profile
):
    user_id = seeded_user_without_profile.id
    api_client.put("/api/v1/user/profile", json=_profile_payload(user_id))
    target_date = utc_today() - timedelta(days=2)
    expired_goal = UsersGoalsDb(
        user_id=user_id,
        goal_type=GoalType.LOSE,
        activity_level=ActivityLevel.MODERATE,
        weight_kg=Decimal("80"),
        target_weight_kg=Decimal("78"),
        target_date=target_date,
        calories=2300,
        protein=160,
        fat=64,
        carbs=271,
        valid_from=datetime.now(timezone.utc) - timedelta(days=40),
    )
    # Made before the goal was set, so the goal's own weight is newer.
    weigh_in_before_goal = UsersWeightsDb(
        user_id=user_id,
        weight_kg=Decimal("90"),
        date=utc_today() - timedelta(days=60),
    )
    db_session.add_all([expired_goal, weigh_in_before_goal])
    db_session.commit()

    response = api_client.get("/api/v1/user/goal", params={"user_id": user_id})

    assert response.status_code == 200
    body = response.json()
    switched_at = datetime.combine(
        target_date + timedelta(days=1), time.min, tzinfo=timezone.utc
    )
    assert body["goal_type"] == "maintain"
    # No weigh-in, so the target is not assumed reached: the goal's weight is kept.
    assert body["weight_kg"] == 80
    assert body["calories"] == 2813
    assert datetime.fromisoformat(body["valid_from"]) == switched_at
    db_session.expire_all()
    assert db_session.get(UsersGoalsDb, expired_goal.id).valid_to == switched_at
    # No weight entry is created on the user's behalf.
    assert db_session.query(UsersWeightsDb).filter_by(user_id=user_id).count() == 1


def test_expired_goal_uses_weigh_in_made_during_the_goal(
    api_client, db_session, seeded_user_without_profile
):
    user_id = seeded_user_without_profile.id
    api_client.put("/api/v1/user/profile", json=_profile_payload(user_id))
    expired_goal = UsersGoalsDb(
        user_id=user_id,
        goal_type=GoalType.LOSE,
        activity_level=ActivityLevel.MODERATE,
        weight_kg=Decimal("80"),
        target_weight_kg=Decimal("75"),
        target_date=utc_today() - timedelta(days=2),
        calories=2300,
        protein=160,
        fat=64,
        carbs=271,
        valid_from=datetime.now(timezone.utc) - timedelta(days=40),
    )
    weigh_in_during_goal = UsersWeightsDb(
        user_id=user_id,
        weight_kg=Decimal("78"),
        date=utc_today() - timedelta(days=10),
    )
    db_session.add_all([expired_goal, weigh_in_during_goal])
    db_session.commit()

    response = api_client.get("/api/v1/user/goal", params={"user_id": user_id})

    assert response.status_code == 200
    assert response.json()["weight_kg"] == 78


def test_database_allows_only_one_active_goal_per_user(
    db_session, seeded_user_without_profile
):
    def active_goal():
        return UsersGoalsDb(
            user_id=seeded_user_without_profile.id,
            goal_type=GoalType.MAINTAIN,
            activity_level=ActivityLevel.MODERATE,
            weight_kg=Decimal("80"),
            calories=2500,
            protein=128,
            fat=83,
            carbs=310,
        )

    db_session.add_all([active_goal(), active_goal()])

    with pytest.raises(IntegrityError, match=ACTIVE_GOAL_INDEX):
        db_session.commit()
    db_session.rollback()


def test_add_users_weight_saves_weight_and_keeps_goal(
    api_client, db_session, seeded_user
):
    goal_before = api_client.get(
        "/api/v1/user/goal", params={"user_id": seeded_user.id}
    ).json()

    response = api_client.post(
        "/api/v1/user/weight",
        json={"user_id": seeded_user.id, "weight_kg": 76},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["weight_kg"] == 76
    assert body["date"] == utc_today().isoformat()
    assert "proposal" not in body
    assert (
        db_session.query(UsersWeightsDb).filter_by(user_id=seeded_user.id).count() == 1
    )

    goal = api_client.get("/api/v1/user/goal", params={"user_id": seeded_user.id})
    assert goal.json() == goal_before  # the goal itself is not changed


def test_add_users_weight_works_without_goal(api_client, seeded_user_without_profile):
    response = api_client.post(
        "/api/v1/user/weight",
        json={"user_id": seeded_user_without_profile.id, "weight_kg": 76},
    )

    assert response.status_code == 201


def test_add_users_weight_for_missing_user_raises_not_found(api_client):
    response = api_client.post(
        "/api/v1/user/weight", json={"user_id": 999999, "weight_kg": 76}
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "User not found."


def test_add_users_weight_twice_a_day_is_rejected(api_client, seeded_user):
    first = api_client.post(
        "/api/v1/user/weight", json={"user_id": seeded_user.id, "weight_kg": 78.4}
    ).json()
    second = api_client.post(
        "/api/v1/user/weight", json={"user_id": seeded_user.id, "weight_kg": 77.9}
    )

    assert second.status_code == 409
    weights = api_client.get(
        "/api/v1/user/progress", params={"user_id": seeded_user.id}
    ).json()["users_weights"]
    assert [(w["id"], w["weight_kg"]) for w in weights] == [(first["id"], 78.4)]


def test_add_users_weight_after_goal_set_today_is_rejected(api_client, seeded_user):
    api_client.post("/api/v1/user/goal", json=_goal_payload(seeded_user.id))

    response = api_client.post(
        "/api/v1/user/weight", json={"user_id": seeded_user.id, "weight_kg": 76}
    )

    assert response.status_code == 409


def test_add_users_weight_concurrent_duplicate_is_rejected(
    api_client, seeded_user, monkeypatch
):
    payload = {"user_id": seeded_user.id, "weight_kg": 78.4}
    api_client.post("/api/v1/user/weight", json=payload)
    # Simulates a second request that checked for today's entry too early.
    monkeypatch.setattr(
        "app.services.user_goal_service.get_users_weight_for_day",
        lambda *_: None,
    )

    response = api_client.post("/api/v1/user/weight", json=payload)

    assert response.status_code == 409


def test_edit_todays_users_weight_is_not_limited(api_client, seeded_user):
    weigh_in = api_client.post(
        "/api/v1/user/weight", json={"user_id": seeded_user.id, "weight_kg": 78.4}
    ).json()

    for weight_kg in (78.1, 77.9):
        response = api_client.put(
            f"/api/v1/user/weight/{weigh_in['id']}", json={"weight_kg": weight_kg}
        )
        assert response.status_code == 200
        assert response.json()["weight_kg"] == weight_kg


def test_edit_users_weight_corrects_past_entry(api_client, db_session, seeded_user):
    past_weight = UsersWeightsDb(
        user_id=seeded_user.id,
        weight_kg=Decimal("79.0"),
        date=utc_today() - timedelta(days=10),
    )
    db_session.add(past_weight)
    db_session.commit()

    response = api_client.put(
        f"/api/v1/user/weight/{past_weight.id}", json={"weight_kg": 78.6}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == past_weight.id
    assert body["weight_kg"] == 78.6
    assert body["date"] == past_weight.date.isoformat()
    assert "proposal" not in body


def test_edit_missing_users_weight_raises_not_found(api_client):
    response = api_client.put("/api/v1/user/weight/999999", json={"weight_kg": 78})

    assert response.status_code == 404
    assert response.json()["detail"] == "User's weight not found."


def test_remove_users_weight_deletes_only_given_entry(
    api_client, db_session, seeded_user
):
    past_weight = UsersWeightsDb(
        user_id=seeded_user.id,
        weight_kg=Decimal("79.0"),
        date=utc_today() - timedelta(days=10),
    )
    db_session.add(past_weight)
    db_session.commit()
    today = api_client.post(
        "/api/v1/user/weight", json={"user_id": seeded_user.id, "weight_kg": 78.4}
    ).json()

    response = api_client.delete(f"/api/v1/user/weight/{past_weight.id}")

    assert response.status_code == 204
    progress = api_client.get(
        "/api/v1/user/progress", params={"user_id": seeded_user.id}
    ).json()
    assert [w["id"] for w in progress["users_weights"]] == [today["id"]]


def test_remove_todays_users_weight_keeps_goal_and_allows_new_weigh_in(
    api_client, seeded_user
):
    goal = api_client.post(
        "/api/v1/user/goal", json=_goal_payload(seeded_user.id)
    ).json()
    weights = api_client.get(
        "/api/v1/user/progress", params={"user_id": seeded_user.id}
    ).json()["users_weights"]

    response = api_client.delete(f"/api/v1/user/weight/{weights[0]['id']}")

    assert response.status_code == 204
    active_goal = api_client.get(
        "/api/v1/user/goal", params={"user_id": seeded_user.id}
    ).json()
    assert active_goal == goal
    weigh_in = api_client.post(
        "/api/v1/user/weight", json={"user_id": seeded_user.id, "weight_kg": 77}
    )
    assert weigh_in.status_code == 201


def test_remove_missing_users_weight_raises_not_found(api_client):
    response = api_client.delete("/api/v1/user/weight/999999")

    assert response.status_code == 404
    assert response.json()["detail"] == "User's weight not found."


def test_users_progress_lists_goals_and_weights(api_client, db_session, seeded_user):
    db_session.add(
        UsersWeightsDb(
            user_id=seeded_user.id,
            weight_kg=Decimal("78.4"),
            date=utc_today() - timedelta(days=7),
        )
    )
    db_session.commit()
    api_client.post(
        "/api/v1/user/weight", json={"user_id": seeded_user.id, "weight_kg": 77.9}
    )

    response = api_client.get(
        "/api/v1/user/progress", params={"user_id": seeded_user.id}
    )

    assert response.status_code == 200
    assert len(response.json()["users_goals"]) == 1
    assert [w["weight_kg"] for w in response.json()["users_weights"]] == [78.4, 77.9]


def test_add_meal_without_goal_raises_goal_not_found(
    api_client, db_session, seeded_user_without_profile, seeded_recipe
):
    db_session.add(
        UsersProfilesDb(
            user_id=seeded_user_without_profile.id,
            gender=Gender.FEMALE,
            birth_date=date(1990, 1, 1),
            height_cm=Decimal("165"),
        )
    )
    db_session.commit()

    response = api_client.post(
        "/api/v1/user/meal",
        json={
            "user_id": seeded_user_without_profile.id,
            "recipe_id": seeded_recipe.id,
        },
    )

    assert response.status_code == 404


def test_users_product_does_not_require_goal(
    api_client, seeded_user_without_profile, seeded_product
):
    response = api_client.post(
        "/api/v1/user/product",
        json={
            "user_id": seeded_user_without_profile.id,
            "product_id": seeded_product.id,
        },
    )

    assert response.status_code == 201


def _add_meal(db_session, user, recipe, quantity, eaten_at):
    db_session.add(
        UsersMealsDb(
            user_id=user.id,
            recipe_id=recipe.id,
            quantity=Decimal(quantity),
            created_at=eaten_at,
        )
    )
    db_session.commit()


def test_users_summary_sums_meals_and_shows_goal_per_day(
    api_client, db_session, seeded_user, seeded_recipe
):
    # One recipe portion = 200 g of banana: 178 kcal, 2.2 P, 0.6 F, 45.6 C.
    today = utc_today()
    yesterday = today - timedelta(days=1)
    _add_meal(db_session, seeded_user, seeded_recipe, "0.5", _at(today, 8))
    _add_meal(db_session, seeded_user, seeded_recipe, "1.5", _at(today, 18))
    _add_meal(db_session, seeded_user, seeded_recipe, "1", _at(yesterday, 12))

    response = api_client.get(
        "/api/v1/user/summary",
        params={
            "user_id": seeded_user.id,
            "date_from": (today - timedelta(days=40)).isoformat(),
            "date_to": today.isoformat(),
        },
    )

    assert response.status_code == 200
    days = response.json()["days"]
    assert len(days) == 41
    assert days[0]["goal"] is None  # before the seeded goal started
    assert days[0]["eaten"] == {"calories": 0, "protein": 0, "fat": 0, "carbs": 0}
    assert days[-2]["date"] == yesterday.isoformat()
    assert days[-2]["eaten"]["calories"] == 178
    assert days[-1]["date"] == today.isoformat()
    assert days[-1]["goal"] == {
        "calories": 2782,
        "protein": 125,
        "fat": 93,
        "carbs": 361,
    }
    assert days[-1]["eaten"] == {
        "calories": 356,
        "protein": 4.4,
        "fat": 1.2,
        "carbs": 91.2,
    }


def test_users_summary_for_single_day(api_client, seeded_user):
    response = api_client.get(
        "/api/v1/user/summary",
        params={"user_id": seeded_user.id, "date_from": utc_today().isoformat()},
    )

    assert response.status_code == 200
    [day] = response.json()["days"]
    assert day["date"] == utc_today().isoformat()


@pytest.mark.parametrize(
    "date_from, date_to",
    [
        (date(2026, 5, 10), date(2026, 5, 9)),
        (date(2025, 1, 1), date(2026, 1, 2)),  # 367 days, the limit is 366
    ],
)
def test_users_summary_rejects_invalid_range(
    api_client, seeded_user, date_from, date_to
):
    response = api_client.get(
        "/api/v1/user/summary",
        params={
            "user_id": seeded_user.id,
            "date_from": date_from.isoformat(),
            "date_to": date_to.isoformat(),
        },
    )

    assert response.status_code == 422


def _at(day, hour):
    return datetime.combine(day, time(hour), tzinfo=timezone.utc)
