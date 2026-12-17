# Backend API – frontend guide

This folder describes the backend endpoints that are available today and how to use them from the frontend.

| File | What it covers |
|---|---|
| [auth-api.md](auth-api.md) | Registration, login, token |
| [product-api.md](product-api.md) | Product catalog, photo recognition |
| [user-api.md](user-api.md) | The user's fridge, eaten meals, profile, nutrition goal, weight and daily summary |
| [recipe-api.md](recipe-api.md) | Recipe list, filters, matching recipes to the fridge |

## Basics

- **Running the backend locally:** see [backend/README.md](../../backend/README.md). With the default settings the API is at `http://localhost:8000/api/v1` and Swagger at `http://localhost:8000/docs`.
- **Base URL:** `http://<host>/api/v1`. All paths in these docs are relative to it.
- **Interactive docs:** `http://<host>/docs` (Swagger UI). Every endpoint can be tried from there, and the request/response schemas are always up to date.
- **Health checks:** `GET /health` returns `{"status": "ok"}`. `GET /health/db` returns `{"database": "connected"}`. Both are outside `/api/v1`.
- **Authentication:** `/user/*` and `/recipe` require a token from `POST /auth/login`, sent as `Authorization: Bearer <token>`. The user always comes from the token, so requests never contain `user_id`. See [auth-api.md](auth-api.md).
- **Test data:** the development database contains one user, **`TestUser` with password `test1234`**, together with products in their fridge and meals from the last 7 days.
- **No profile or goal in test data:** TestUser starts **without a profile and without a goal**, so the onboarding can be tested every time. Logging a meal (`POST /user/meal`) returns `404` until a goal is set. After every backend restart, create them again: `PUT /user/profile`, then `POST /user/goal` (see [Getting started](user-api.md#getting-started-profile-and-goal)).
- **Data reset:** the development backend recreates the database and loads the seed data on every start. Anything created through the API disappears after a restart, including registered accounts. A saved token can then point to a user that no longer exists, so it gives `401` and the user must log in again.

## Conventions

### List requests are `POST` with a JSON body

Lists that support filtering and sorting (`POST /products`, `POST /user/products`, `POST /recipe`) take the criteria in the body:

```json
{
  "filters": { "calories": { "operator": "less", "value": 300 } },
  "sort": { "field": "calories", "order": "desc" }
}
```

- `filters` and `sort` are optional. An empty body `{}` returns everything.
- Several filters are combined with **AND**.
- Unknown fields are ignored, so a typo in a filter name silently does nothing. Check the field names against these docs or Swagger.

### Number filters

Every numeric filter has the same shape:

```json
{ "operator": "more", "value": 10 }
```

| `operator` | meaning |
|---|---|
| `more` | greater than (`>`) |
| `less` | less than (`<`) |
| `equals` | equal to (`=`) |

`more` and `less` are strict. For "at least 10" use `{ "operator": "more", "value": 9.99 }`. Avoid `equals` on decimal values such as calories, since rounding makes exact matches unreliable.

### Sorting

```json
{ "field": "<field name>", "order": "asc" }
```

- `order` is `asc` (default) or `desc`.
- When two items have the same value, they are ordered by `id`, so the order is stable between requests.
- **Without `sort`, the order is not guaranteed.** Always send a `sort` when the order matters on screen. Each API file lists recommended defaults.

### Units

Amounts use the `MeasurementUnit` values:

| value | meaning | used for products of type |
|---|---|---|
| `pcs` | pieces | `countable` (eggs, apples) |
| `g` | grams | `weight` (flour, cheese) |
| `ml` | millilitres | `volume` (milk, oil) |

Nutrition values (`calories`, `protein`, `carbs`, `fat`) on products are **per 100 g / 100 ml**. Recipes return them already calculated for the whole recipe. Fridge nutrition filters and sorting use the whole amount in the entry.

All amounts are stored in grams or millilitres. For countable products, the weight of one piece is used to turn pieces into grams (e.g. 2 eggs × 60 g = 120 g).

### Errors

- **`422 Unprocessable Entity`**: the request did not pass validation (missing field, wrong type, value out of range). The body has FastAPI's standard format, so the field that failed is in `loc`:
  ```json
  { "detail": [ { "loc": ["body", "quantity"], "msg": "Input should be greater than 0", "type": "greater_than" } ] }
  ```
- **`400 Bad Request`**: the request is valid but cannot be handled, e.g. the photo is not a valid image or the date range is too long.
- **`401 Unauthorized`**: missing, invalid or expired token, or wrong login data. See [auth-api.md](auth-api.md).
- **`404 Not Found`**: something the request points to does not exist, or belongs to another user (product, recipe, fridge entry, meal or weight entry), or the user has **no profile or goal yet**.
- **`409 Conflict`**: the username is taken (`POST /auth/register`), a product with the same name or `id_ml` already exists (`POST /product`), the goal was changed by another request at the same moment (`POST /user/goal`), or today's weight is already saved (`POST /user/weight`).

`400`, `401`, `404` and `409` have a short message in `detail`:

```json
{ "detail": "User's goal not found. Set a goal before adding meals." }
```

Use the status code for the logic (e.g. `404` from `GET /user/goal` means "show the onboarding") and `detail` only for logs. The texts can change.
