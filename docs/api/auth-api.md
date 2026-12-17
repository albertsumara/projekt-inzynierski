# Auth API

Registration, login and the logged-in user. Login returns a JWT token that every `/user/*` and `/recipe` request must send in a header:

```
Authorization: Bearer <access_token>
```

General conventions (filters, sorting, errors) are in [README.md](README.md).

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/auth/register` | Create an account |
| `POST` | `/auth/login` | Log in, get a token |
| `GET` | `/auth/me` | The logged-in user |

The product catalog (`/product`, `/products`) works without login.

---

### `POST /auth/register`

```json
{ "name": "Julia", "password": "secret123" }
```

| Field | Rules |
|---|---|
| `name` | 3–50 characters: Latin letters, digits and `_`, starting with a letter. Spaces around it are trimmed. Stored as typed (`Julia` stays `Julia`), but must be unique **ignoring case**: if `Julia` exists, `julia` is taken. |
| `password` | 6–72 **bytes** in UTF-8. A Polish letter takes 2 bytes, so 40 × `ą` is too long. |

**Response `201`:** `{ "id": 2, "name": "Julia" }`

- `422` for an invalid field. `loc` names the field, so the form can show the error next to it.
- `400` with `"detail": "Password must be at most 72 bytes long."` when the password is longer than 72 bytes. Check it in the form before sending (count UTF-8 bytes, not characters).
- `409` when the name is taken.
- Registration does not log in. Call `POST /auth/login` next.

### `POST /auth/login`

The body is a **form** (`application/x-www-form-urlencoded`), not JSON, as OAuth2 requires:

```
username=Julia&password=secret123
```

The name is matched ignoring case and surrounding spaces.

**Response `200`:**

```json
{ "access_token": "eyJhbGciOi...", "token_type": "bearer" }
```

- Wrong name, wrong password or too long password: always the same `401` with `"detail": "Invalid username or password."`. The response does not say which field is wrong.
- The token is valid for **24 hours**. There is no refresh token: after it expires, the user logs in again.

### `GET /auth/me`

**Response `200`:** `{ "id": 1, "name": "TestUser" }`. Use it on app start to check a saved token.

---

## Invalid or missing token

Every protected endpoint returns `401` with `"detail": "Could not validate credentials."` (or `"Not authenticated"` when the header is missing) and the header `WWW-Authenticate: Bearer` when the token is:

- missing,
- malformed or signed with another key,
- expired,
- issued for a user that no longer exists. The development database is recreated on every backend start, so old tokens can point to a user that is gone.

**Frontend:** on a `401` from any endpoint except `/auth/login`, delete the saved token and show the login screen.

---

## How it works on the backend

1. **Register:** the request is validated (name and password rules above), the password is hashed with bcrypt and the user is saved. A unique index on `lower(name)` in the database rejects a taken name, also when two registrations arrive at the same moment.
2. **Login:** the user is found by name ignoring case, the password is checked against the hash, and a token signed with `JWT_SECRET_KEY` (HS256) is returned. Its `sub` is the user's id.
3. **Every protected request:** the dependency `get_current_user_id` reads the token, checks the signature and expiry, and checks that the user still exists. Its id is passed to the service as a separate argument, and the repositories filter every record by it.
