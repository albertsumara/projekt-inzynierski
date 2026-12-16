import { API_BASE_URL } from "../config/constants";

const API_PREFIX = "/api/v1";
const AUTH_TOKEN_KEY = "auth_token";
const LOGIN_PATH = "/auth/login";
export const AUTH_LOGOUT_EVENT = "auth:logout";

export function getAuthToken() {
  return localStorage.getItem(AUTH_TOKEN_KEY);
}

export function setAuthToken(token) {
  localStorage.setItem(AUTH_TOKEN_KEY, token);
}

export function clearAuthToken() {
  localStorage.removeItem(AUTH_TOKEN_KEY);
}

const FIELD_LABELS_PL = {
  birth_date: "Data urodzenia",
  height_cm: "Wzrost",
  gender: "Płeć",
  weight_kg: "Waga",
  target_weight_kg: "Waga docelowa",
  target_date: "Data docelowa",
  activity_level: "Poziom aktywności",
  goal_type: "Typ celu",
  calories: "Kalorie",
  protein: "Białko",
  fat: "Tłuszcze",
  carbs: "Węglowodany",
  quantity: "Ilość",
  quantity_measurement: "Rozmiar opakowania / sztuki",
  product_id: "Produkt",
  recipe_id: "Przepis",
  date: "Data",
  date_from: "Data początkowa",
  date_to: "Data końcowa",
  name: "Nazwa użytkownika",
  password: "Hasło",
};

export class ApiError extends Error {
  constructor(message, { status = 0, detail = null } = {}) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

function formatValidationErrors(detail) {
  if (!Array.isArray(detail) || detail.length === 0) {
    return "Wprowadzone dane są nieprawidłowe. Sprawdź pola formularza i spróbuj ponownie.";
  }

  const first = detail[0];
  const loc = Array.isArray(first?.loc) ? first.loc : [];
  const rawField = loc[loc.length - 1];
  const fieldLabel = FIELD_LABELS_PL[rawField];

  if (fieldLabel) {
    return `Nieprawidłowa wartość w polu „${fieldLabel}”. Sprawdź poprawność wpisanych danych.`;
  }
  return "Niektóre dane w formularzu są nieprawidłowe. Sprawdź wartości i spróbuj ponownie.";
}

function buildFriendlyErrorMessage(status, detail) {
  if (status === 401) {
    if (typeof detail === "string" && detail.toLowerCase().includes("invalid")) {
      return "Nieprawidłowa nazwa użytkownika lub hasło.";
    }
    return "Sesja wygasła lub brak autoryzacji. Zaloguj się ponownie.";
  }
  if (status === 422) {
    return formatValidationErrors(detail);
  }
  if (status === 400) {
    if (typeof detail === "string") {
      const lower = detail.toLowerCase();
      if (lower.includes("image") || lower.includes("file") || lower.includes("format") || lower.includes("size")) {
        return "Przesłany plik nie jest prawidłowym obrazem (obsługiwane: JPEG, PNG, WEBP do 8 MB).";
      }
      if (lower.includes("range") || lower.includes("date")) {
        return "Wybrany zakres dat jest nieprawidłowy (maksymalnie 366 dni).";
      }
    }
    return "Nie można przetworzyć tego żądania. Sprawdź wprowadzone dane.";
  }
  if (status === 404) {
    if (typeof detail === "string" && detail.toLowerCase().includes("goal")) {
      return "Nie ustawiono jeszcze celu żywieniowego. Przejdź do zakładki Profil, Cele i Waga.";
    }
    if (typeof detail === "string" && detail.toLowerCase().includes("profile")) {
      return "Profil użytkownika nie został jeszcze utworzony.";
    }
    return "Nie znaleziono żądanego zasobu w bazie danych.";
  }
  if (status === 409) {
    if (typeof detail === "string" && detail.toLowerCase().includes("username")) {
      return "Użytkownik o takiej nazwie już istnieje. Wybierz inną nazwę.";
    }
    if (typeof detail === "string" && detail.toLowerCase().includes("weight")) {
      return "Dzisiejsza waga jest już zapisana. Odśwież stronę i użyj „Popraw” w historii, aby ją zmienić.";
    }
    return "Wystąpił konflikt podczas zapisu danych (np. równoczesna zmiana lub duplikat). Spróbuj ponownie.";
  }
  if (status >= 500) {
    return "Wystąpił błąd po stronie serwera. Spróbuj ponownie za chwilę.";
  }
  return "Wystąpił nieoczekiwany błąd komunikacji z serwerem.";
}

export async function apiRequest(
  path,
  { method = "GET", body, isFormData = false, query = null, rawPath = false } = {},
) {
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  let url = `${API_BASE_URL}${rawPath ? "" : API_PREFIX}${normalizedPath}`;

  if (query) {
    const params = new URLSearchParams();
    Object.entries(query).forEach(([key, value]) => {
      if (value !== undefined && value !== null && value !== "") {
        params.append(key, String(value));
      }
    });
    const qs = params.toString();
    if (qs) {
      url += `?${qs}`;
    }
  }

  const headers = {};
  const token = getAuthToken();
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  let fetchBody;

  if (body !== undefined) {
    if (isFormData) {
      fetchBody = body;
    } else {
      headers["Content-Type"] = "application/json";
      fetchBody = JSON.stringify(body);
    }
  }

  let response;
  try {
    response = await fetch(url, {
      method,
      headers,
      body: fetchBody,
    });
  } catch {
    throw new ApiError(
      "Nie udało się połączyć z serwerem API. Upewnij się, że backend FastAPI jest uruchomiony.",
      { status: 0 },
    );
  }

  if (response.status === 204) {
    return null;
  }

  let data = null;
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    data = await response.json().catch(() => null);
  }

  // An expired or invalid token logs the user out. A 401 from login itself only
  // means wrong credentials, so the login form shows it as a normal error.
  if (response.status === 401 && normalizedPath !== LOGIN_PATH) {
    clearAuthToken();
    window.dispatchEvent(new Event(AUTH_LOGOUT_EVENT));
  }

  if (!response.ok) {
    const detail = data?.detail ?? null;
    const message = buildFriendlyErrorMessage(response.status, detail);
    throw new ApiError(message, { status: response.status, detail });
  }

  return data;
}
