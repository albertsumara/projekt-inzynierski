# User API

Everything that belongs to a single user: the products in their **fridge**, the **meals** they have eaten, their **profile**, **nutrition goal**, **weight** and **daily summary**.

General conventions (filters, sorting, errors) are in [README.md](README.md). Until the user system exists, the user is identified by `user_id` sent in each request (temporary). In the development database use `1`.

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/user/product` | Add a product to the fridge |
| `POST` | `/user/products` | List the fridge |
| `DELETE` | `/user/product/{users_product_id}` | Remove a product from the fridge |
| `POST` | `/user/meal` | Log an eaten meal (optionally using up fridge products). **Requires a goal.** |
| `GET` | `/user/meals?user_id=1&date=YYYY-MM-DD` | Meals eaten by the user on a given day |
| `DELETE` | `/user/meal/{users_meal_id}` | Remove a meal (and give the products back) |
| `PUT` | `/user/profile` | Create or update the profile |
| `GET` | `/user/profile?user_id=1` | Get the profile |
| `POST` | `/user/goal/proposal` | Calculate suggested calories and macros (saves nothing) |
| `POST` | `/user/goal` | Save a goal |
| `GET` | `/user/goal?user_id=1&date=YYYY-MM-DD` | The goal valid today or on a given day |
| `POST` | `/user/weight` | Weigh-in for today (once a day) |
| `PUT` | `/user/weight/{users_weight_id}` | Correct a weight from the history |
| `DELETE` | `/user/weight/{users_weight_id}` | Delete a weight from the history |
| `GET` | `/user/progress?user_id=1` | All goals and weights, for charts |
| `GET` | `/user/summary?user_id=1&date_from=…&date_to=…` | Eaten vs goal, per day |

Contents: [Fridge](#fridge) · [Meals](#meals) · [Getting started: profile and goal](#getting-started-profile-and-goal) · [Profile](#profile) · [Goal](#goal) · [Weight](#weight) · [Progress](#progress) · [Daily summary](#daily-summary) · [Translations](#translations) · [How it works on the backend](#how-it-works-on-the-backend)

---

## Fridge

### How amounts work

Each fridge entry stores **how much is left in total** (`total_measurement`, in g / ml) and **how big one piece or package is** (`quantity_measurement`, in g / ml). The size of a piece or package never changes. `quantity` is calculated from the two: `total_measurement / quantity_measurement`.

| Example | `total_measurement` | `quantity_measurement` | `quantity` |
|---|---|---|---|
| 6 eggs | 360 | 60 | 6 |
| 1½ eggs left after a meal | 90 | 60 | 1.5 |
| 2 cartons of milk | 2000 | 1000 | 2 |
| after drinking 200 ml | 1800 | 1000 | 1.8 |
| 1 kg of flour, 300 g used | 700 | 1000 | 0.7 |

- For **countable** products (`pcs`), show `quantity`, e.g. "6 eggs" or "1½ eggs". It always moves in steps of half a piece.
- For **weight / volume** products, show `total_measurement`, e.g. "1800 ml". `quantity` gives the packages, e.g. "1 full carton + 800 ml" (`Math.floor(quantity)` full packages, the rest is `total_measurement % quantity_measurement`).

The same product can appear in several entries, for example when it was bought on different days. Each entry has its own shelf life.

### `POST /user/product`

```json
{ "user_id": 1, "product_id": 3, "quantity": 2, "quantity_measurement": 150 }
```

Examples:
- 6 eggs with the default size: `{ "user_id": 1, "product_id": 7, "quantity": 6 }` stores 6 × 60 g;
- 2 cartons of milk: `{ "user_id": 1, "product_id": 5, "quantity": 2 }` stores 2 × 1000 ml;
- a 500 g pack of flour instead of the default 1 kg: `{ "user_id": 1, "product_id": 4, "quantity_measurement": 500 }`.

| Field | Required | Default | Rules |
|---|---|---|---|
| `user_id` | yes | – | |
| `product_id` | yes | – | id from the product catalog |
| `quantity` | no | `1` | Number of pieces / packages. Integer, `> 0`. |
| `quantity_measurement` | no | product's `average_size` | Size of one piece / package in g / ml, number `> 0`. When omitted, the typical store size of the product is used (e.g. 1000 ml for milk, 182 g for an apple). |

The backend stores `quantity × quantity_measurement` as the total amount.

**Response:** `201 Created`. Reload the fridge with `POST /user/products` to get the new entry with its computed fields.

### `POST /user/products`

Lists the fridge of one user.

**Request:**

```json
{
  "user_id": 1,
  "filters": { "shelf_life_left": { "operator": "less", "value": 3 } },
  "sort": { "field": "shelf_life_left", "order": "asc" }
}
```

`user_id` is required. Without it the response is `422`.

**Response `200`:**

```json
{
  "users_products": [
    {
      "id": 5,
      "product_id": 3,
      "product_name": "Apple",
      "measurement": "g",
      "shelf_life_left": 2,
      "quantity": 2,
      "quantity_measurement": 150.0,
      "total_measurement": 300.0
    }
  ]
}
```

| Field | Meaning |
|---|---|
| `id` | Id of **this fridge entry**. Use it to delete the entry. It is not the product id. |
| `product_id` | Catalog product. |
| `product_name` | Ready to display. |
| `measurement` | Unit of the product: `pcs`, `g` or `ml`. Decides how to display the amount (see *How amounts work* above). |
| `shelf_life_left` | Full days left before the product expires. Counted from the day the entry was added, never below `0`. |
| `quantity` | Pieces / packages left, `total_measurement / quantity_measurement`, rounded to 2 decimals. Countable products: steps of 0.5 (`1.5`). Other products: any fraction (`1.8`). |
| `quantity_measurement` | Size of one piece / package in g / ml. Never changes. |
| `total_measurement` | How much is left in g / ml. |

**Filters:**

| Field | Type | Matches |
|---|---|---|
| `id` | int | one fridge entry |
| `name` | string | part of the product name, case-insensitive (`"app"` matches "Apple") |
| `shelf_life_left` | number filter | days left |
| `quantity` | number filter | pieces / packages left (`total_measurement / quantity_measurement`) |
| `calories`, `protein`, `carbs`, `fat` | number filter | nutrition of the **whole amount** in the entry |

**Sort fields:** `shelf_life_left`, `created_at`, `quantity`, `quantity_measurement`, `total_measurement`, `calories`, `protein`, `carbs`, `fat`.

**Recommended defaults:**
- **Fridge screen:** `{ "field": "shelf_life_left", "order": "asc" }`, so products that expire soonest are at the top.
- **"Use soon" widget:** the same sort plus the filter `"shelf_life_left": { "operator": "less", "value": 3 }`.
- **"Recently added":** `{ "field": "created_at", "order": "desc" }`.

### `DELETE /user/product/{users_product_id}`

Removes one fridge entry. Use the `id` from the fridge list, not `product_id`.

**Response:** `204 No Content`.

---

## Meals

### `POST /user/meal`

Logs that the user ate a recipe, or part of one.

**Requires an active goal.** Without one the response is `404` with `"detail": "User's goal not found. Set a goal before adding meals."` See [Getting started](#getting-started-profile-and-goal).

```json
{ "user_id": 1, "recipe_id": 5, "quantity": 0.5, "consume_products": true }
```

| Field | Required | Default | Rules |
|---|---|---|---|
| `user_id` | yes | – | |
| `recipe_id` | yes | – | |
| `quantity` | no | `1` | Portion of the recipe: `0.5` is half, `1.5` is one and a half. Must be `> 0`, at most 2 decimal places. |
| `consume_products` | no | `false` | If `true`, the ingredients are taken out of the user's fridge. |

**Response `201`:**

```json
{
  "id": 12,
  "user_id": 1,
  "recipe_id": 5,
  "quantity": 0.5,
  "created_at": "2026-11-29T12:00:00Z",
  "consumed_products": [
    { "product_id": 7, "unit": "pcs", "required_amount": 3.5, "consumed_amount": 3.0, "missing_amount": 0.5 },
    { "product_id": 3, "unit": "g", "required_amount": 500.0, "consumed_amount": 500.0, "missing_amount": 0.0 }
  ]
}
```

Without `consume_products`, `consumed_products` is `null`.

#### What `consume_products: true` does

For every ingredient of the recipe:

1. **Calculates the needed amount** for the given portion:
   - countable products: number of pieces in the recipe × `quantity` (7 eggs × 0.5 = 3.5);
   - weight / volume products: recipe amount in g / ml × `quantity`.
2. **Takes it from the fridge, oldest entries first**, because those expire sooner.
   - Pieces are taken **rounded up to the nearest half**. Needing 3.4 eggs takes 3.5, needing 3.7 takes 4. Out of 5 eggs this leaves 1.5 and 1.
   - Grams and millilitres are taken exactly, without rounding. Needing 300 g out of 1000 g leaves 700 g.
3. **Removes entries that reach zero.**
4. **Never blocks the meal.** If a product is missing or there is not enough of it, the meal is still saved and the shortfall is reported in `missing_amount`.

> **Current solution, open for discussion: rounding pieces up to halves.** The fridge stores countable products in steps of half a piece, so any smaller fraction uses up the rest of that half. For example, two meals that each need 0.2 of an egg take a whole egg out of the fridge (0.5 + 0.5), although only 0.4 was really eaten. The real amounts (0.2 + 0.2) are still recorded, so removing the meals gives back exactly what was taken. It is not decided yet whether the half-piece step stays.

`consumed_products` has one item per ingredient:

| Field | Meaning |
|---|---|
| `product_id` | The ingredient. |
| `unit` | `pcs`, `g` or `ml`. All three amounts use this unit. |
| `required_amount` | What the portion needed. |
| `consumed_amount` | What was actually taken from the fridge, not rounded. |
| `missing_amount` | `required_amount − consumed_amount`. Greater than `0` means the user did not have enough. |

**Suggested UI before saving:** compare the recipe ingredients with `owned_product_ids` from the recipe list (see [recipe-api-overview.md](recipe-api-overview.md)) and warn when something is missing ("You don't have all the ingredients, continue?"). After saving, show the items with `missing_amount > 0`, e.g. "200 g of flour was missing".

### `GET /user/meals?user_id=1&date=YYYY-MM-DD`

Returns the meals a user ate on the given day, ordered by time.

```
GET /user/meals?user_id=1&date=2026-11-29
```

**Response `200`:**

```json
{
  "users_meals": [
    { "id": 12, "user_id": 1, "recipe_id": 5, "quantity": 0.5, "created_at": "2026-11-29T08:10:00Z", "consumed_products": null }
  ]
}
```

- `user_id` and `date` are required. A missing value or an invalid date gives `422`.
- The day is a **UTC** calendar day.
- `consumed_products` is always `null` here. The breakdown is only returned when the meal is created.

**Daily totals:** use [`GET /user/summary`](#daily-summary). It returns the eaten calories and macros per day, already summed, next to the goal.

### `DELETE /user/meal/{users_meal_id}`

Removes a meal, for example when it was added by mistake or the user changed their mind.

```
DELETE /user/meal/12
DELETE /user/meal/12?restore_products=false
```

| Query param | Default | Meaning |
|---|---|---|
| `restore_products` | `true` | Give the products used by this meal back to the fridge. |

When the meal was created with `consume_products: true` and `restore_products` is `true`:
- exactly what was taken goes back. If the user had 800 g of flour and the recipe needed 1000 g, 800 g comes back;
- grams and millilitres come back exactly;
- pieces are added back and rounded up to the nearest half: 1.5 eggs left + 3.4 used = 4.9, which gives 5;
- fridge entries that were removed when they reached zero are recreated with their original package size and date, so `shelf_life_left` is the same as before;
- package sizes stay the same, so 1.8 cartons of milk become 2 cartons again.

**Response:** `204 No Content`.

---

## Getting started: profile and goal

The user has to go through two steps before they can log meals:

| | Profile | Goal |
|---|---|---|
| Describes | **who the user is**: gender, birth date, height | **what they want**: current weight, activity, lose / maintain / gain, target weight and date |
| Gives | nothing, it is only input for the calculation | **daily limits**: calories, protein, fat, carbs |
| Changes | almost never | whenever the plan changes, usually after a weigh-in |
| History | one record, overwritten | every change is kept (`valid_from` / `valid_to`) |

**Flow:**

1. `PUT /user/profile`: the user fills in the profile.
2. `POST /user/goal/proposal`: the backend calculates calories and macros. Nothing is saved yet.
3. The user checks the proposal and may change the numbers.
4. `POST /user/goal`: the goal is saved. **From now on meals can be logged.**

The fridge works without a profile or a goal.

**How to check where the user is:**

| Request | Response | Meaning |
|---|---|---|
| `GET /user/goal?user_id=1` | `200` | Everything is set up. |
| `GET /user/goal?user_id=1` | `404` | No goal yet. Check the profile. |
| `GET /user/profile?user_id=1` | `404` | No profile yet. Start from step 1. |

**Suggested UI:**
- Show the three steps as **one wizard** ("About you" → "Your goal" → "Your plan"). The user sees one form, the frontend sends three requests.
- Until the goal exists, **lock the meal tab**: grey it out and show a message such as "Set your goal to start logging meals" with a button that opens the Profile tab in the navbar.

### Validation rules

The backend validates everything (`422` on error), but checking the same rules in the form gives instant feedback. Copy them 1:1:

| Field | Rule |
|---|---|
| `birth_date` | The user is 18–120 years old today. |
| `height_cm` | `50 < height_cm < 300`, at most 1 decimal place. |
| `gender` | `male` or `female`. |
| `weight_kg`, `target_weight_kg` | `20 < value < 400`, at most 2 decimal places. |
| `target_weight_kg`, `target_date` | Required for `lose` and `gain`, ignored for `maintain`. |
| `target_date` | After today (UTC). |
| `target_weight_kg` | `lose`: lower than `weight_kg`. `gain`: higher than `weight_kg`. |
| `calories` | `0 < calories < 10000` |
| `protein`, `fat` | `0 ≤ value < 1000` |
| `carbs` | `0 ≤ value < 2000` |

---

## Profile

### `PUT /user/profile`

Creates the profile, or overwrites it if it exists.

```json
{ "user_id": 1, "gender": "male", "birth_date": "1996-06-01", "height_cm": 180 }
```

| Field | Required | Rules |
|---|---|---|
| `user_id` | yes | |
| `gender` | yes | `male` or `female`. Used by the calorie formula. |
| `birth_date` | yes | `YYYY-MM-DD`, age 18–120. |
| `height_cm` | yes | `50 < height_cm < 300`, 1 decimal place. |

**Response `200`:**

```json
{
  "id": 1,
  "user_id": 1,
  "gender": "male",
  "birth_date": "1996-06-01",
  "age": 30,
  "height_cm": 180.0,
  "created_at": "2026-12-01T10:00:00Z",
  "updated_at": "2026-12-01T10:00:00Z"
}
```

- `age` is calculated from `birth_date` on every request, so it is always current.
- Changing the profile **does not change the current goal**. To use the new data, ask for a new proposal.
- Unknown `user_id` gives `404`.

### `GET /user/profile?user_id=1`

Returns the profile in the same shape. `404` when the user has no profile yet.

---

## Goal

### `POST /user/goal/proposal`

Calculates calories and macros from the profile and the given parameters. **Saves nothing.**

```json
{
  "user_id": 1,
  "weight_kg": 85,
  "activity_level": "moderate",
  "goal_type": "lose",
  "target_weight_kg": 80,
  "target_date": "2027-02-09"
}
```

| Field | Required | Rules |
|---|---|---|
| `user_id` | yes | The user needs a profile, otherwise `404`. |
| `weight_kg` | yes | Current weight. |
| `activity_level` | yes | `sedentary`, `light`, `moderate`, `active`, `very_active`. See [Translations](#translations). |
| `goal_type` | yes | `lose`, `maintain` or `gain`. |
| `target_weight_kg` | for `lose` / `gain` | Ignored for `maintain`. |
| `target_date` | for `lose` / `gain` | Ignored for `maintain`. |

**Response `200`** (man, 30 years, 180 cm):

```json
{
  "goal_type": "lose",
  "bmr": 1830,
  "tdee": 2836,
  "calorie_adjustment": -550,
  "calories": 2286,
  "protein": 170,
  "fat": 64,
  "carbs": 258,
  "estimated_target_date": "2027-02-09",
  "warnings": []
}
```

| Field | Meaning |
|---|---|
| `bmr` | Calories the body burns at complete rest. |
| `tdee` | Calories burned per day with the given activity. Eating this much keeps the weight. |
| `calorie_adjustment` | Daily deficit (negative) or surplus (positive) against `tdee`. |
| `calories`, `protein`, `fat`, `carbs` | The proposed daily limits, in kcal and grams. |
| `estimated_target_date` | When the target will be reached with this plan. Can differ from the requested `target_date` (see warnings). `null` for `maintain`. |
| `warnings` | Why the plan differs from what was asked. See below. |

**Warnings:**

| Value | When | Example |
|---|---|---|
| `adjustment_capped` | The target date is too close. The deficit or surplus was limited to a safe value, so the target will be reached later. | Losing 5 kg in 31 days would need −1250 kcal a day. The deficit is limited to −900, and `estimated_target_date` moves to 13 Jan. |
| `adjustment_raised` | The target date is far away. A minimum deficit (100 kcal) or surplus (150 kcal) is used, so the target will be reached sooner. | |
| `calories_floor` | The result was below the safe minimum (1200 kcal for women, 1500 for men) and was raised to it. | |

**Suggested UI:** show `calories` and the macros as editable fields filled with the proposal. Show `estimated_target_date` next to the requested date when they differ, and explain the warnings in plain words.

### `POST /user/goal`

Saves a goal. The body is the proposal request plus the limits the user accepted:

```json
{
  "user_id": 1,
  "weight_kg": 85,
  "activity_level": "moderate",
  "goal_type": "lose",
  "target_weight_kg": 80,
  "target_date": "2027-02-09",
  "calories": 2286,
  "protein": 170,
  "fat": 64,
  "carbs": 258
}
```

- The backend **saves the numbers exactly as sent** and does not calculate them again. The user has the last word.
- The previous goal is closed (`valid_to` = now) and the new one starts (`valid_from` = now). Old goals are kept for the history.
- A user has **at most one active goal**. The database enforces it.
- **`weight_kg` is also saved as today's weigh-in**, so [`POST /user/weight`](#post-userweight) gives `409` for the rest of the day. If today already has an entry, its weight is overwritten (same `id`): the once-a-day limit does not apply to saving a goal. The goal and the weight are saved in one transaction, so the frontend does not need to send a separate weigh-in when setting a goal.
- Requires a profile, otherwise `404`.
- `409` when another request changed the goal at the same moment (e.g. a double click). Sending the request again is safe.

**Response `201`:** the saved goal:

```json
{
  "id": 7,
  "user_id": 1,
  "goal_type": "lose",
  "activity_level": "moderate",
  "weight_kg": 85.0,
  "target_weight_kg": 80.0,
  "target_date": "2027-02-09",
  "calories": 2286,
  "protein": 170,
  "fat": 64,
  "carbs": 258,
  "valid_from": "2026-12-01T10:05:00Z",
  "valid_to": null
}
```

`weight_kg` is the weight **when the goal was set**. It also appears as today's entry in `users_weights` of [`GET /user/progress`](#progress). The latest weight is in [Weight](#weight).

**Suggested UI: warn when the user moves away from the proposal.**

The user may save any numbers, but should know when they can spoil the result:

1. While editing, show a warning next to a field when its value differs from the proposal by **more than 10% in either direction**, e.g. "This is 18% more than suggested. It can slow down reaching your goal." Too low is also risky, so warn both ways.
2. If any field is still more than 10% off when the user clicks Save, show a confirmation modal: "Some values differ a lot from the suggestion. This can affect your results. Save anyway?"
3. Also warn when:
   - `calories` are below the safe minimum (1200 kcal for women, 1500 for men);
   - the macros don't add up to the calories. The backend does not check it. Show `4 × protein + 4 × carbs + 9 × fat` next to `calories`, or recalculate one from the others.

```js
const deviation = (value, proposed) => proposed ? Math.abs(value - proposed) / proposed : 0;
const isCritical = (value, proposed) => deviation(value, proposed) > 0.10;
const macroCalories = (p, c, f) => 4 * p + 4 * c + 9 * f;
```

### `GET /user/goal?user_id=1&date=YYYY-MM-DD`

Returns the goal that was valid on the given day. Without `date`, today's goal.

- If the goal changed during the day, the newest one is returned.
- `404` when there was no goal on that day.
- Useful for the meal diary of past days: limits are shown as they were then.

> **Current solution, open for discussion: what happens after `target_date`.** When the target date has passed, the backend closes the goal and creates a `maintain` goal on its own. It is calculated from the **last weight the user entered**: the latest weigh-in made after the goal was set, otherwise the `weight_kg` sent with the goal. The backend never assumes the target was reached and never adds a weight entry for the user. This happens on the first request after the date (`GET /user/goal`, `GET /user/progress`, `GET /user/summary`), not exactly at midnight. Meals keep working, but the user is not asked yet.
>
> **Idea for the frontend:** the end of the goal period is a good moment to ask the user about their current weight (`POST /user/weight`), for example together with a link to the progress summary and to setting a new goal. The period has ended when, in `GET /user/progress`, the newest goal is `maintain` and the goal before it has a `target_date` whose next day is the `valid_from` of the newest one.

---

## Weight

There are three different actions, with three endpoints:

| | Weigh-in | Correction | Deletion |
|---|---|---|---|
| Endpoint | `POST /user/weight` | `PUT /user/weight/{users_weight_id}` | `DELETE /user/weight/{users_weight_id}` |
| Day | always **today** | any day from the history | any day from the history |
| Limit | **once a day** | none | none |
| When the day already has an entry | `409`, nothing is changed | the entry is updated | the entry is deleted |
| Typical place in the UI | "Update weight" button | Edit icon in the weight history | Delete icon in the weight history |

There is at most **one entry per day**. The day is a **UTC** calendar day. None of the actions changes the goal.

Saving a goal ([`POST /user/goal`](#post-usergoal)) also adds a weigh-in for today with the goal's `weight_kg`, or overwrites today's entry. The weight history therefore has an entry for the day the first goal was set, unless the user deletes it.

### `POST /user/weight`

```json
{ "user_id": 1, "weight_kg": 83.4 }
```

- Saves the weight for today. It works **once a day**: if today already has an entry (from a weigh-in or from saving a goal), the response is `409` and the entry is not changed. To change it, use [`PUT /user/weight/{users_weight_id}`](#put-userweightusers_weight_id). Deleting today's entry makes a new weigh-in possible.
- Works without a profile or a goal. Unknown `user_id` gives `404`.
- **The goal is not changed** and no new calories or macros are calculated.

**Response `201`:**

```json
{
  "id": 3,
  "user_id": 1,
  "weight_kg": 83.4,
  "date": "2026-12-15",
  "created_at": "2026-12-15T07:10:00Z",
  "updated_at": "2026-12-15T07:10:00Z"
}
```

> **Worth considering in the future: a new proposal after a weigh-in.** The backend could recalculate the calories and macros from the new weight (same goal type, target and date) and offer them to the user, who decides whether to accept them. This keeps the plan on schedule when the weight changes faster or slower than expected. It is not done for now, so that a weigh-in never interferes with the current goal period. Until then, a new plan can be requested on demand with `POST /user/goal/proposal`.

### `PUT /user/weight/{users_weight_id}`

Corrects an entry, e.g. a typo. Today's entry can be corrected too. There is no limit on the number of corrections.

```json
{ "weight_kg": 78.6 }
```

**Response `200`:** the corrected entry, the same shape as above. Unknown id gives `404`.

### `DELETE /user/weight/{users_weight_id}`

Deletes an entry from the history. It cannot be undone, so ask the user to confirm first.

- Works for any day, including today. After deleting today's entry, `POST /user/weight` works again on the same day.
- **The goal is not changed**, also when the entry was saved together with a goal: the goal keeps its own `weight_kg`.
- When a goal ends, the automatic switch to `maintain` uses the latest remaining weigh-in made after the goal was set, otherwise the `weight_kg` sent with the goal (see the note under [Goal](#goal)).

**Response `204`:** no body. Unknown id gives `404`.

---

## Progress

### `GET /user/progress?user_id=1`

All goals and weights of the user, oldest first. For the weight chart with the goal changes marked on it.

```json
{
  "users_goals": [ { "id": 7, "goal_type": "lose", "calories": 2286, "valid_from": "…", "valid_to": null, "…": "…" } ],
  "users_weights": [ { "id": 3, "weight_kg": 83.4, "date": "2026-12-15", "…": "…" } ]
}
```

Use `date` for the weight axis. Use `id` for the edit and delete actions in the history list.

A user without any goals or weights, or an unknown `user_id`, gets `200` with two empty lists, not `404`.

---

## Daily summary

### `GET /user/summary?user_id=1&date_from=YYYY-MM-DD&date_to=YYYY-MM-DD`

What the user ate per day, next to the goal of that day.

| Query param | Required | Meaning |
|---|---|---|
| `user_id` | yes | |
| `date_from` | yes | First day. |
| `date_to` | no | Last day, defaults to `date_from`. Not earlier than `date_from`. The range covers at most 366 days, both ends included (e.g. `2026-01-01` to `2027-01-01`). Otherwise `400`. |

One day: `?user_id=1&date_from=2026-12-01`. Last week: `?user_id=1&date_from=2026-11-25&date_to=2026-12-01`.

**Response `200`:**

```json
{
  "days": [
    {
      "date": "2026-12-01",
      "goal": { "calories": 2286, "protein": 170, "fat": 64, "carbs": 258 },
      "eaten": { "calories": 1540.5, "protein": 98.2, "fat": 51.0, "carbs": 170.3 }
    }
  ]
}
```

- **Every day of the range is returned**, also days without meals (`eaten` is all zeros), so charts have no gaps.
- `goal` is the goal valid on that day, the same as `GET /user/goal?date=`. `null` when there was none.
- An unknown `user_id` is not an error: every day has `goal: null` and zeros in `eaten`.
- `eaten` = the sum of `recipe_nutrition × quantity` of all meals of the day. Days are **UTC** days, the same as `GET /user/meals`.

**Suggested UI: a progress bar per nutrient.**

| Colour | Eaten vs goal | Meaning |
|---|---|---|
| 🔵 blue | below 80% | Not enough yet. Neutral, because during the day this is normal. |
| 🟢 green | 80–105% | On target. |
| 🟡 yellow | 105–120% | Slightly over. |
| 🔴 red | above 120% | Clearly over. |

The thresholds are a suggestion and can be adjusted.

```js
function barColor(eaten, goal) {
  if (!goal) return "grey";
  const ratio = eaten / goal;
  if (ratio < 0.8) return "blue";
  if (ratio <= 1.05) return "green";
  if (ratio <= 1.2) return "yellow";
  return "red";
}
```

---

## Translations

The API returns codes, not texts. **The frontend team should keep the texts in its translation file** (e.g. `frontend/src/translations/pl.json`). Suggested meanings:

| Code | Suggested text |
|---|---|
| `goal_type`: `lose` / `maintain` / `gain` | Lose weight / Maintain weight / Gain weight |
| `activity_level`: `sedentary` | Sedentary: desk job, no exercise |
| `activity_level`: `light` | Light: exercise 1–3 times a week |
| `activity_level`: `moderate` | Moderate: exercise 3–5 times a week |
| `activity_level`: `active` | Active: exercise 6–7 times a week |
| `activity_level`: `very_active` | Very active: hard daily training or physical work |
| `gender`: `male` / `female` | Male / Female |
| `warnings` | See the [warnings table](#post-usergoalproposal). |

---

## How it works on the backend

A short description of what happens on the server, for orientation. The frontend does not need it to use the API.

**Fridge** (`POST /user/product`, `POST /user/products`, `DELETE /user/product/…`)
1. Adding: the product is looked up in the catalog (`404` if missing). Without `quantity_measurement`, the product's `average_size` is used. The entry stores `total_measurement = quantity × quantity_measurement`.
2. Listing: one SQL query calculates `quantity`, `shelf_life_left` (shelf life minus days since the entry was added) and the nutrition of the whole amount, then applies the filters and sorting.

**Meals** (`POST /user/meal`, `DELETE /user/meal/…`)
1. Checks that the user has an active goal (`404` otherwise).
2. With `consume_products: true`: loads the recipe ingredients and the user's matching fridge entries, takes the amounts from the oldest entries first, deletes entries that reach zero and records exactly what was taken from which entry.
3. Saves the meal and the records in one transaction.
4. Deleting a meal uses these records to give the products back, recreating deleted entries with their original size and date.

**Profile and goal**
1. The profile is saved as one record per user. Age is never stored, it is calculated from `birth_date`.
2. A proposal is calculated in four steps:
   - **BMR** with the Mifflin-St Jeor formula: `10 × weight + 6.25 × height − 5 × age`, `+5` for men, `−161` for women.
   - **TDEE** = BMR × activity factor (`sedentary` 1.2, `light` 1.375, `moderate` 1.55, `active` 1.725, `very_active` 1.9).
   - **Deficit or surplus** = weight difference × 7700 kcal ÷ days to `target_date`, rounded to 50 kcal. Deficit limits: 100 kcal up to the smaller of 1000 kcal and 1% of body weight per week. Surplus limits: 150–500 kcal.
   - **Macros:** protein per kg of body weight (`lose` 2.0, `maintain` 1.6, `gain` 1.8 g/kg). Fat is 25% of calories (30% for `maintain`), at least 0.6 g/kg. Carbs are the rest. Calories never go below 1200 (women) / 1500 (men).
3. Saving a goal closes the active one, adds a new record and saves `weight_kg` as today's weigh-in (updating today's entry if there is one) in one transaction, so the history is never overwritten and the goal never exists without its starting weight. A unique index on `users_goals` (`id_user` where `valid_to IS NULL`) allows only one active goal per user, also when two requests arrive at once.
4. Before reading goals, the backend checks whether the active goal's `target_date` has passed and, if so, switches it to `maintain` using the last weight the user entered (see the note under [Goal](#goal)).

**Weight**
1. A weigh-in creates today's entry, or is rejected with `409` if there is one. The database allows one entry per user per day, so of two requests arriving at once only one succeeds. Saving a goal is the exception: it creates today's entry or overwrites it with the goal's `weight_kg`.
2. A correction only updates the given entry, and a deletion only removes it. None of the actions touches the goal.

**Daily summary**
1. One SQL query sums the nutrition of the meals per day (recipe totals × meal quantity).
2. The goals that overlap the range are loaded once, and for each day the newest goal valid that day is picked.
3. Days without meals are filled with zeros.
