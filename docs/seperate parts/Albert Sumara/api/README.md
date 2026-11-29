# Backend API – frontend guide

This folder describes the backend endpoints that are available today and how to use them from the frontend.

| File | What it covers |
|---|---|
| [product-api-overview.md](product-api-overview.md) | Product catalog, photo recognition |
| [user-api-overview.md](user-api-overview.md) | The user's fridge and eaten meals |
| [recipe-api-overview.md](recipe-api-overview.md) | Recipe list, filters, matching recipes to the fridge |

## Basics

- **Running the backend locally:** see [backend/README.md](../../../../backend/README.md). With the default settings the API is at `http://localhost:8000/api/v1` and Swagger at `http://localhost:8000/docs`.
- **Base URL:** `http://<host>/api/v1`. All paths in these docs are relative to it.
- **Interactive docs:** `http://<host>/docs` (Swagger UI). Every endpoint can be tried from there, and the request/response schemas are always up to date.
- **Health checks:** `GET /health` returns `{"status": "ok"}`. `GET /health/db` returns `{"database": "connected"}`. Both are outside `/api/v1`.
- **Users (temporary):** there is no user system or login yet, so every user-related endpoint takes `user_id` directly in the request. This is a temporary solution. Once authentication is added, the user will come from the session or token and `user_id` will disappear from requests. Keep it in one place in the frontend code (e.g. a `currentUserId` constant or context) so it is easy to replace later.
- **Test data:** the development database contains one user, **"Test User" with `id = 1`**, together with products in their fridge and meals from the last 7 days.
- **Data reset:** the development backend recreates the database and loads the seed data on every start. Anything created through the API disappears after a restart.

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
- **`400 Bad Request`**: currently only from photo recognition, when the uploaded file is not a valid image.
