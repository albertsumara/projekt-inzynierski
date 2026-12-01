# Recipe API

Recipes with their ingredients and nutrition. When a `user_id` is given, it also tells which ingredients the user already has in the fridge.

General conventions (filters, sorting, errors) are in [README.md](README.md).

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/recipe` | List recipes with filters, sorting and fridge matching |

A single recipe is fetched with the same endpoint and `filters.id`:

```json
{ "user_id": 1, "filters": { "id": 5 } }
```

## `POST /recipe`

**Request:**

```json
{
  "user_id": 1,
  "filters": {
    "is_vegetarian": true,
    "difficulty": ["easy", "medium"],
    "time": { "operator": "less", "value": 31 },
    "calories": { "operator": "less", "value": 600 }
  },
  "sort": { "field": "owned_products_count", "order": "desc" }
}
```

All fields are optional. An empty body `{}` returns every recipe.

**Response `200`:**

```json
{
  "recipes": [
    {
      "recipe": {
        "id": 1,
        "name": "Klasyczne naleśniki z jabłkami",
        "time": 25,
        "difficulty": "easy",
        "is_vegetarian": true,
        "is_gluten_free": false,
        "instruction": "…",
        "recipes_products": [
          { "product_id": 3, "product_name": "apple", "quantity": 2, "quantity_measurement": 182.0, "measurement": "pcs" },
          { "product_id": 4, "product_name": "flour", "quantity": 1, "quantity_measurement": 76.0, "measurement": "g" },
          { "product_id": 5, "product_name": "milk", "quantity": 1, "quantity_measurement": 200.0, "measurement": "ml" }
        ]
      },
      "recipe_nutrition": { "calories": 540.2, "protein": 14.1, "carbs": 80.3, "fat": 12.0 },
      "owned_product_ids": [3]
    }
  ]
}
```

### The recipe object

| Field | Meaning |
|---|---|
| `time` | Preparation time in minutes. |
| `difficulty` | `easy`, `medium` or `hard`. |
| `instruction` | Preparation steps as text. Can be `null`. |
| `recipes_products` | Ingredients, see below. |
| `recipe_nutrition` | Totals for the **whole recipe** (one full portion). For a meal of `quantity: 0.5`, multiply by `0.5`. |
| `owned_product_ids` | Ingredients the user has in the fridge. Only present when `user_id` is sent, otherwise `null`. `[]` means the user has none of them. |

### Ingredients (`recipes_products`)

| Field | Meaning |
|---|---|
| `product_id` | Catalog product. |
| `product_name` | Ready to display. |
| `quantity` | Number of pieces for countable products, usually `1` for the others. |
| `quantity_measurement` | Countable: weight of one piece in g. Weight / volume: the amount in g / ml. |
| `measurement` | Unit of the product: `pcs`, `g` or `ml`. |

The amount the recipe needs is always `quantity × quantity_measurement` in g / ml. How to display it:
- **`pcs`**: show only `quantity`, e.g. "2 apples". `quantity_measurement` is the weight of one piece, used for nutrition, and should not be shown as the amount.
- **`g` / `ml`**: show `quantity × quantity_measurement`, e.g. "76 g", "200 ml".

### Showing what the user has

`owned_product_ids` lists ingredient ids that are in the user's fridge:

```js
const owned = new Set(item.owned_product_ids ?? []);
const ingredients = item.recipe.recipes_products.map(p => ({ ...p, owned: owned.has(p.product_id) }));
const ownedCount = ingredients.filter(p => p.owned).length;
// "You have 3 of 5 ingredients"
```

An ingredient counts as owned when the product is in the fridge **in any amount**. Owning 100 g of flour still marks a recipe needing 500 g as owned, and it is counted in `owned_products_count` for sorting. The real shortfall is reported when the meal is logged (see `consume_products` in [user-api-overview.md](user-api-overview.md)).

#### Suggested ingredient colours

| Colour | Meaning | How to detect |
|---|---|---|
| 🟢 green | owned in the full amount | owned, and the fridge amount ≥ the required amount |
| 🟡 yellow | owned, but not enough | owned, and the fridge amount < the required amount |
| 🔴 red | not owned | `product_id` not in `owned_product_ids` |

For now **yellow counts as owned**: it is included in `owned_product_ids` and in `owned_products_count`. Only red means missing.

Green and yellow can be told apart by comparing with the fridge list (`POST /user/products`), summing all entries of the same `product_id`:

```js
// fridge: users_products from POST /user/products
const inFridge = {};
for (const p of fridge) {
  const amount = p.measurement === "pcs" ? p.quantity : p.total_measurement;
  inFridge[p.product_id] = (inFridge[p.product_id] ?? 0) + amount;
}

function ingredientStatus(ingredient, portion = 1) {
  const required = (ingredient.measurement === "pcs"
    ? ingredient.quantity
    : ingredient.quantity * ingredient.quantity_measurement) * portion;
  const have = inFridge[ingredient.product_id] ?? 0;
  if (have === 0) return "red";
  return have >= required ? "green" : "yellow";
}
```

### Filters

| Field | Type | Matches |
|---|---|---|
| `id` | int | one recipe |
| `name` | string | part of the recipe name, case-insensitive |
| `time` | number filter | preparation time in minutes |
| `difficulty` | list of `easy` / `medium` / `hard` | any of the given levels |
| `is_vegetarian` | bool | |
| `is_gluten_free` | bool | |
| `products_count` | number filter | number of ingredients |
| `calories`, `protein`, `carbs`, `fat` | number filter | totals for the whole recipe |
| `product_ids` | list of ints | recipes that contain the given products, see below |
| `match_all_products` | bool, default `false` | how `product_ids` is matched |

`product_ids` with `match_all_products`:
- `false`: the recipe contains **at least one** of the products;
- `true`: the recipe contains **all** of them.

Useful for "recipes with chicken" or "recipes using both of these".

### Sort fields

`name`, `time`, `difficulty`, `products_count`, `calories`, `protein`, `carbs`, `fat`, `total_weight`, `owned_products_count`.

- `total_weight` is the summed weight of all ingredients in g / ml.
- `owned_products_count` is the number of ingredients the user has. It **requires `user_id`**: sorting by it without `user_id` gives `400`.

### Recommended defaults

| Screen | Request |
|---|---|
| **"What can I cook"** (main list) | `user_id` + `{ "field": "owned_products_count", "order": "desc" }`. The recipes the user can make with the least shopping come first. |
| **Quick meals** | `{ "field": "time", "order": "asc" }`, optionally with `time` less than 31 |
| **Light meals** | `{ "field": "calories", "order": "asc" }` |
| **High protein** | `{ "field": "protein", "order": "desc" }` |
| **Browse all** (no user context) | `{ "field": "name", "order": "asc" }` |

Send `user_id` whenever the user is known, even when sorting by something else. It costs nothing extra and lets you show the owned / missing ingredients on every card.

---

## How it works on the backend

A short description of what happens on the server, for orientation. The frontend does not need it to use the API.

1. If the sort is `owned_products_count` and there is no `user_id`, the request is rejected with `400`.
2. Nutrition and counts are calculated in the database for every recipe: for each ingredient `quantity × quantity_measurement` grams, multiplied by the product's values per 100 g, then summed.
3. With `user_id`, a second calculation checks which recipe ingredients are in the user's fridge (in any amount) and gives `owned_product_ids` and `owned_products_count`.
4. The filters and sorting are applied to these values in the same SQL query, so filtering by calories or sorting by owned products does not load all recipes into memory.
5. Ingredients are loaded together with their products and returned with the recipe.
