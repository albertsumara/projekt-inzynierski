# User API

Everything that belongs to a single user: the products in their **fridge** and the **meals** they have eaten.

General conventions (filters, sorting, errors) are in [README.md](README.md). Until the user system exists, the user is identified by `user_id` sent in each request (temporary). In the development database use `1`.

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/user/product` | Add a product to the fridge |
| `POST` | `/user/products` | List the fridge |
| `DELETE` | `/user/product/{users_product_id}` | Remove a product from the fridge |
| `POST` | `/user/meal` | Log an eaten meal (optionally using up fridge products) |
| `GET` | `/user/meals?user_id=1&date=YYYY-MM-DD` | Meals eaten by the user on a given day |
| `DELETE` | `/user/meal/{users_meal_id}` | Remove a meal (and give the products back) |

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

**Daily summary on the frontend:** for each meal take the recipe's `recipe_nutrition` and multiply it by the meal's `quantity`, then sum per day.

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
