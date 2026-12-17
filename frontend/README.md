# FitSpiżarnia – Frontend

Aplikacja webowa zbudowana w React i Vite do zarządzania spiżarnią, rejestrowania posiłków, śledzenia celów żywieniowych oraz wyszukiwania przepisów.

## Wymagania i instalacja

```bash
cd frontend
npm install
```

## Struktura katalogów

```text
frontend/
├── public/                 # Statyczne zasoby serwowane bezpośrednio (np. favicon)
├── src/
│   ├── api/                # Klient HTTP i funkcje komunikacji z backendem (/api/v1)
│   ├── components/         # Wielokrotnego użytku komponenty UI (wykresy, modale, nawigacja)
│   ├── config/             # Stałe aplikacji i konfiguracja (np. adres API, limity plików)
│   ├── pages/              # Widoki głównych zakładek aplikacji oraz ekran logowania
│   ├── translations/       # Słowniki tłumaczeń (pl.json)
│   ├── utils/              # Funkcje pomocnicze i testy jednostkowe:
│   │   ├── dates.js        # Operacje na datach UTC i formatowanie dat w języku polskim
│   │   ├── formatters.js   # Formatowanie liczb, ilości składników oraz kolorów pasków
│   │   ├── recipeScoring.js# Mapowanie spiżarni i punktowanie dopasowania przepisów (70/30)
│   │   └── translations.js # Tłumaczenia i mapowania etykiet oraz jednostek
│   ├── App.jsx             # Główny komponent aplikacji i przełączanie widoków
│   ├── index.css           # Globalne style aplikacji
│   └── main.jsx            # Punkt wejścia React
├── eslint.config.js        # Konfiguracja ESLint
├── index.html              # Szablon HTML
├── package.json            # Zależności i skrypty npm
└── vite.config.js          # Konfiguracja Vite
```

## Zmienne środowiskowe

Konfigurację można nadpisać w pliku `frontend/.env`:

| Zmienna | Domyślna wartość | Opis |
| --- | --- | --- |
| `VITE_API_URL` | `http://127.0.0.1:8000` | Bazowy adres backendu FastAPI (bez końcowego ukośnika). |

## Komendy

Uruchamiane z katalogu `frontend/` (lub z katalogu głównego repozytorium z flagą `--prefix frontend`):

- `npm run dev` – uruchamia lokalny serwer deweloperski Vite z HMR.
- `npm run build` – buduje wersję produkcyjną aplikacji do katalogu `dist/`.
- `npm run lint` – sprawdza kod za pomocą ESLint.
- `npm run test` – uruchamia testy jednostkowe (Vitest) w trybie jednorazowym.
