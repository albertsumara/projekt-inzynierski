# Product API

The product catalog: every product the app knows about, with its nutrition values and shelf life. Products in a user's fridge and in recipes always point to a product from this catalog by `product_id`.

General conventions (filters, sorting, errors) are in [README.md](README.md).

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/product/recognize` | Recognize products in a photo |
| `POST` | `/products` | List products with filters and sorting |
| `GET` | `/product/{product_id}` | Get a single product |
| `POST` | `/product` | Add a product to the catalog |

## The product object

```json
{
  "id": 3,
  "id_ml": 1000,
  "name": "apple",
  "measurement_type": "countable",
  "ingredients": {
    "calories": 52.0,
    "protein": 0.26,
    "carbs": 11.41,
    "fat": 0.17,
    "average_size": 182.0,
    "shelf_life": 30
  }
}
```

| Field | Meaning |
|---|---|
| `id` | Product id. Use this everywhere else in the API (`product_id`). |
| `id_ml` | Class id used by the image recognition model. Not needed by the frontend except for debugging. |
| `measurement_type` | `countable`, `weight` or `volume`. Decides the unit: `pcs`, `g` or `ml`. |
| `ingredients.calories` / `protein` / `carbs` / `fat` | Per 100 g / 100 ml. |
| `ingredients.average_size` | Typical size in g / ml as the product is bought:<br>• **countable**: weight of one piece (apple 182 g, egg 60 g);<br>• **weight / volume**: typical store package (flour 1000 g, butter 200 g, milk 1000 ml).<br>Used as the piece / package size when the user adds the product to the fridge without giving one. |
| `ingredients.shelf_life` | How many days the product stays fresh after it is added to the fridge. |

## `POST /product/recognize`

Sends a photo and returns the catalog products the model recognised on it.

**Request:** `multipart/form-data` with the image in the field `file`.

```js
const form = new FormData();
form.append("file", imageFile);
const response = await fetch(`${API}/product/recognize`, { method: "POST", body: form });
```

**Response `200`:**

```json
{
  "filename": "fridge.jpg",
  "recognitions": [
    { "id": 3, "name": "Apple", "confidence": 0.76 },
    { "id": 8, "name": "Pear", "confidence": 0.24 }
  ]
}
```

- `id` is the catalog product id. Pass it as `product_id` when adding the product to the fridge.
- `confidence` is between `0` and `1`. The confidences in one response add up to at most `1` (apart from rounding), see [Confidence scaling](#confidence-scaling).
- If the file is not a valid image, the response is `400`.

**Suggested UI:** show the recognised products as a checklist, sorted by `confidence` descending. Pre-select the first one when it clearly beats the second (e.g. by at least `0.15`) and let the user untick mistakes and add missing products by hand (see `POST /products` below). Then add the accepted ones to the fridge with `POST /user/product`, one request per product.

## `POST /products`

Lists the catalog.

**Request:**

```json
{
  "filters": {
    "calories": { "operator": "less", "value": 100 },
    "shelf_life": { "operator": "more", "value": 7 }
  },
  "sort": { "field": "name", "order": "asc" }
}
```

**Filters:**

| Field | Type | Matches |
|---|---|---|
| `id` | int | exact product id |
| `id_ml` | int | exact model class id |
| `calories`, `protein`, `carbs`, `fat` | number filter | per-100 g values |
| `average_size` | number filter | typical piece / package size |
| `shelf_life` | number filter | shelf life in days |

**Sort fields:** `name`, `calories`, `protein`, `carbs`, `fat`, `shelf_life`.

**Response `200`:**

```json
{ "products": [ { "id": 3, "id_ml": 7, "name": "Apple", "measurement_type": "weight", "ingredients": { "...": "..." } } ] }
```

**Recommended default sort:** `{ "field": "name", "order": "asc" }`. An alphabetical list is the easiest to scan when the user picks a product by hand.

There is no filter by name yet, so for a search box load the list once and filter it on the client.

## `GET /product/{product_id}`

Returns one product. The response has the same shape as the list, with one item, or an empty list if the id does not exist:

```json
{ "products": [ { "id": 3, "name": "Apple", "...": "..." } ] }
```

## `POST /product`

Adds a product to the catalog. Mostly for admin and testing use. Regular users pick products from the existing catalog.

**Request:**

```json
{
  "product": {
    "id_ml": 50,
    "name": "Kiwi",
    "measurement_type": "countable",
    "ingredients": {
      "calories": 61, "protein": 1.1, "carbs": 15, "fat": 0.5,
      "average_size": 75, "shelf_life": 10
    }
  }
}
```

- `measurement_type` is optional and defaults to `weight`.
- `name` and `id_ml` must be unique. A duplicate of either gives `409`.

**Response `200`:** the created product object.

---

## How it works on the backend

A short description of what happens on the server, for orientation. The frontend does not need it to use the API.

**Photo recognition** (`POST /product/recognize`)
1. The file is checked: not empty, at most 8 MB, an allowed type (JPEG, including `.jfif` files, PNG, WEBP) and readable as an image. Otherwise `400`.
2. The image is converted to RGB and passed to the image model. The model has two outputs: general ImageNet classes and the project's own product classes. ImageNet classes are mapped to the project's classes.
3. The 3 results with the highest confidence are kept and, if needed, scaled (see [Confidence scaling](#confidence-scaling)).
4. Each result has a model class id (`id_ml`). The backend looks up the catalog product with that `id_ml` and returns its `id` and name. Results without a matching product are skipped.

### Confidence scaling

The two model outputs are separate softmaxes. Each of them adds up to 100% on its own, so the 3 best results taken from both can add up to more than 100%, e.g. 100% and 100%. The results are then scaled so that they add up to 100%:

```
sum = p1 + p2 + p3
if sum <= 1: no change

γ  = 1 + k × (sum − 1),  k = 2
p' = p^γ / (p1^γ + p2^γ + p3^γ)
```

The more the sum exceeds 100%, the higher `γ` and the more is taken from the weaker results, so a clear advantage of the best result is kept.

| Before | Sum | After | Comment |
|---|---|---|---|
| 90 / 5 / 5 | 100 | 90 / 5 / 5 | not above 100%, no change |
| 40 / 20 / 10 | 70 | 40 / 20 / 10 | a low sum is never scaled up |
| 95 / 10 / 5 | 110 | 91 / 6 / 3 | small correction |
| 100 / 60 / 10 | 170 | 77 / 23 / 0 | the advantage is kept (plain division by the sum gives 59 / 35 / 6) |
| 100 / 100 / 0 | 200 | 50 / 50 / 0 | a tie stays a tie |
| 40 / 40 / 40 | 120 | 33 / 33 / 33 | a tie stays a tie |

- The order of the results never changes and there is no jump at 100%: for a sum just above it, `γ` is close to 1.
- `k` (`CONFIDENCE_SHARPENING` in `models/image_classifier.py`) sets how strongly the advantage is kept. With `k = 0` it is plain division by the sum. Values above about 2.1 can raise the best result above its original confidence.
- The scaling happens before results without a matching product are skipped, so the returned values can add up to less than 100%.
- It is a heuristic for showing the results, not a calibrated probability, and it does not correct wrong recognitions.

**Catalog** (`POST /products`, `GET /product/{id}`, `POST /product`)
1. Listing: the filters and sorting from the request are turned into one SQL query on products joined with their nutrition values.
2. Adding: the product and its nutrition values are saved in one transaction. A duplicate name or `id_ml` is reported as `409`.
