import { useCallback, useEffect, useMemo, useState } from "react";
import { listRecipes } from "../api/recipesApi";
import {
  getUserSummary,
  listUserMeals,
  listUserProducts,
} from "../api/userApi";
import AlertBanner from "../components/AlertBanner";
import LoadingState from "../components/LoadingState";
import MacroProgressBar from "../components/MacroProgressBar";
import MealSplitPanel from "../components/MealSplitPanel";
import { CURRENT_USER_ID } from "../config/constants";
import {
  formatDatePl,
  formatFridgeAmount,
  formatNumber,
  formatShortDatePl,
  formatTimeFromIso,
  getBarColor,
  getUtcToday,
  shiftIsoDate,
  translateProduct,
} from "../utils/translations";

function WeeklyCaloriesChart({ days = [], selectedDate, onSelectDate }) {
  if (!days || days.length === 0) return null;

  const maxVal = Math.max(
    1800,
    ...days.map((d) =>
      Math.max(Number(d.eaten?.calories || 0), Number(d.goal?.calories || 0)),
    ),
  );
  const yMax = Math.ceil(maxVal / 250) * 250;

  const width = 680;
  const height = 210;
  const padLeft = 52;
  const padRight = 18;
  const padTop = 20;
  const padBottom = 34;
  const plotW = width - padLeft - padRight;
  const plotH = height - padTop - padBottom;

  const slotW = plotW / days.length;
  const barW = Math.min(44, slotW * 0.56);

  const colorHex = {
    blue: "#3b82f6",
    green: "#16a34a",
    yellow: "#d97706",
    red: "#dc2626",
    grey: "#94a3b8",
  };

  return (
    <svg
      viewBox={`0 0 ${width} ${height}`}
      className="svg-chart"
      role="img"
      aria-label="Wykres spożycia kalorii z ostatnich 7 dni"
    >
      {[0, 0.5, 1].map((frac, idx) => {
        const val = yMax * frac;
        const y = padTop + plotH - frac * plotH;
        return (
          <g key={idx}>
            <line
              x1={padLeft}
              y1={y}
              x2={width - padRight}
              y2={y}
              stroke="#e2e8f0"
              strokeDasharray="4 4"
            />
            <text
              x={padLeft - 8}
              y={y + 4}
              textAnchor="end"
              fontSize="11"
              fill="#64748b"
            >
              {Math.round(val)}
            </text>
          </g>
        );
      })}

      {days.map((day, idx) => {
        const eatenKcal = Number(day.eaten?.calories || 0);
        const goalKcal = day.goal?.calories ? Number(day.goal.calories) : null;
        const barH = Math.max(2, (eatenKcal / yMax) * plotH);
        const xCenter = padLeft + idx * slotW + slotW / 2;
        const xBar = xCenter - barW / 2;
        const yBar = padTop + plotH - barH;
        const barCol = colorHex[getBarColor(eatenKcal, goalKcal)];
        const isSelected = day.date === selectedDate;

        return (
          <g
            key={day.date}
            style={{ cursor: "pointer" }}
            onClick={() => onSelectDate?.(day.date)}
          >
            {isSelected && (
              <rect
                x={xCenter - slotW * 0.44}
                y={padTop - 4}
                width={slotW * 0.88}
                height={plotH + 8}
                rx="8"
                fill="#f0fdf4"
                stroke="#86efac"
              />
            )}

            <rect
              x={xBar}
              y={yBar}
              width={barW}
              height={barH}
              rx="6"
              fill={barCol}
              opacity={isSelected ? 1 : 0.82}
            />

            {goalKcal && (
              <line
                x1={xBar - 4}
                y1={padTop + plotH - (goalKcal / yMax) * plotH}
                x2={xBar + barW + 4}
                y2={padTop + plotH - (goalKcal / yMax) * plotH}
                stroke="#1e293b"
                strokeWidth="2"
                strokeDasharray="3 2"
              />
            )}

            <text
              x={xCenter}
              y={Math.max(padTop + 10, yBar - 5)}
              textAnchor="middle"
              fontSize="10.5"
              fontWeight={isSelected ? "700" : "500"}
              fill="#334155"
            >
              {Math.round(eatenKcal)}
            </text>

            <text
              x={xCenter}
              y={height - 10}
              textAnchor="middle"
              fontSize="11"
              fontWeight={isSelected ? "700" : "400"}
              fill={isSelected ? "#15803d" : "#64748b"}
            >
              {formatShortDatePl(day.date)}
            </text>
          </g>
        );
      })}
    </svg>
  );
}

export default function DailySummaryPage({
  onNavigate,
  hasGoal,
  mealsPerDay = 4,
  onChangeMealsPerDay,
}) {
  const todayUtc = getUtcToday();
  const [selectedDate, setSelectedDate] = useState(todayUtc);
  const [chartEndDate, setChartEndDate] = useState(todayUtc);
  const [days, setDays] = useState([]);
  const [selectedDaySummary, setSelectedDaySummary] = useState(null);
  const [meals, setMeals] = useState([]);
  const [recipesById, setRecipesById] = useState({});
  const [expiringSoon, setExpiringSoon] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const [reloadTick, setReloadTick] = useState(0);

  const chartStartDate = shiftIsoDate(chartEndDate, -6);

  const loadData = useCallback(() => {
    setLoading(true);
    setReloadTick((t) => t + 1);
  }, []);

  const handleTopDateChange = useCallback(
    (newDate) => {
      if (!newDate) return;
      setSelectedDate(newDate);
      if (newDate < chartStartDate) {
        const shifted = shiftIsoDate(newDate, 6);
        setChartEndDate(shifted < todayUtc ? shifted : todayUtc);
      } else if (newDate > chartEndDate) {
        setChartEndDate(newDate);
      }
    },
    [chartStartDate, chartEndDate, todayUtc],
  );

  const handlePrevWindow = () => {
    setChartEndDate((d) => shiftIsoDate(d, -7));
  };

  const handleNextWindow = () => {
    setChartEndDate((d) => {
      const next = shiftIsoDate(d, 7);
      return next > todayUtc ? todayUtc : next;
    });
  };

  const handleResetToRecentWindow = () => {
    setChartEndDate(todayUtc);
    setSelectedDate(todayUtc);
  };

  useEffect(() => {
    let active = true;
    getUserSummary({
      user_id: CURRENT_USER_ID,
      date_from: chartStartDate,
      date_to: chartEndDate,
    })
      .then((summaryRes) => {
        if (!active) return;
        setError(null);
        setDays(summaryRes?.days || []);
      })
      .catch((err) => {
        if (!active) return;
        setError(err.message || "Nie udało się pobrać wykresu kalorii.");
      });

    return () => {
      active = false;
    };
  }, [chartStartDate, chartEndDate, reloadTick]);

  useEffect(() => {
    let active = true;
    Promise.all([
      getUserSummary({
        user_id: CURRENT_USER_ID,
        date_from: selectedDate,
      }),
      listUserMeals(CURRENT_USER_ID, selectedDate),
      listRecipes({
        user_id: CURRENT_USER_ID,
        sort: { field: "name", order: "asc" },
      }),
      listUserProducts({
        user_id: CURRENT_USER_ID,
        filters: { shelf_life_left: { operator: "less", value: 3 } },
        sort: { field: "shelf_life_left", order: "asc" },
      }),
    ])
      .then(([daySummaryRes, mealsRes, recipesRes, fridgeRes]) => {
        if (!active) return;
        setError(null);
        setSelectedDaySummary(daySummaryRes?.days?.[0] || null);
        setMeals(mealsRes?.users_meals || []);

        const map = {};
        for (const item of recipesRes?.recipes || []) {
          map[item.recipe.id] = item;
        }
        setRecipesById(map);
        setExpiringSoon(fridgeRes?.users_products || []);
      })
      .catch((err) => {
        if (!active) return;
        setError(err.message || "Nie udało się pobrać podsumowania dnia.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [selectedDate, reloadTick]);

  const currentDay = useMemo(() => {
    if (selectedDaySummary && selectedDaySummary.date === selectedDate) {
      return selectedDaySummary;
    }
    const fromChart = days.find((d) => d.date === selectedDate);
    return (
      fromChart || {
        date: selectedDate,
        goal: null,
        eaten: { calories: 0, protein: 0, fat: 0, carbs: 0 },
      }
    );
  }, [days, selectedDate, selectedDaySummary]);

  const eaten = currentDay.eaten || { calories: 0, protein: 0, fat: 0, carbs: 0 };
  const goal = currentDay.goal;

  return (
    <div className="stack-lg">
      <div className="page-header">
        <div>
          <h1 className="page-title">Podsumowanie dnia</h1>
          <p className="page-subtitle">
            Przegląd spożytych kalorii, makroskładników i realizacji dziennego celu ({formatDatePl(selectedDate)}).
          </p>
        </div>

        <div className="date-switcher">
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={() => handleTopDateChange(shiftIsoDate(selectedDate, -1))}
            title="Poprzedni dzień"
          >
            ←
          </button>
          <input
            type="date"
            value={selectedDate}
            onChange={(e) => handleTopDateChange(e.target.value)}
            aria-label="Wybierz datę podsumowania"
          />
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={() => handleTopDateChange(shiftIsoDate(selectedDate, 1))}
            title="Następny dzień"
          >
            →
          </button>
          {selectedDate !== todayUtc && (
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => handleTopDateChange(todayUtc)}
            >
              Dzisiaj
            </button>
          )}
        </div>
      </div>

      {error && (
        <AlertBanner
          type="error"
          title="Problem z pobraniem danych"
          message={error}
          action={
            <button type="button" className="btn btn-secondary btn-sm" onClick={loadData}>
              Spróbuj ponownie
            </button>
          }
        />
      )}

      {!loading && !goal && (
        <AlertBanner
          type="warning"
          title={
            hasGoal === false
              ? "Nie ustawiono jeszcze celu żywieniowego"
              : "Brak aktywnego celu w wybranym dniu"
          }
          message={
            hasGoal === false
              ? "Aby wyświetlać paski postępu i rejestrować nowe posiłki, utwórz swój profil i oblicz dzienny cel kaloryczny."
              : "W tym dniu nie obowiązywał żaden zapisany cel żywieniowy. Pokazujemy wyłącznie sumę zjedzonych wartości."
          }
          action={
            hasGoal === false ? (
              <button
                type="button"
                className="btn btn-primary btn-sm"
                onClick={() => onNavigate("profile")}
              >
                Skonfiguruj profil i cel
              </button>
            ) : null
          }
        />
      )}

      {loading ? (
        <LoadingState message="Pobieranie podsumowania dnia..." />
      ) : (
        <>
          <div className="grid-4">
            <div className="stat-card">
              <span className="stat-label">Kalorie</span>
              <span className="stat-value">
                {formatNumber(eaten.calories, 0)}{" "}
                <span className="small muted" style={{ fontWeight: 500 }}>
                  kcal
                </span>
              </span>
              <span className="stat-sub">
                {goal ? `Cel: ${formatNumber(goal.calories, 0)} kcal` : "Cel nieustawiony"}
              </span>
            </div>

            <div className="stat-card">
              <span className="stat-label">Białko</span>
              <span className="stat-value">
                {formatNumber(eaten.protein, 1)}{" "}
                <span className="small muted" style={{ fontWeight: 500 }}>
                  g
                </span>
              </span>
              <span className="stat-sub">
                {goal ? `Cel: ${formatNumber(goal.protein, 0)} g` : "Cel nieustawiony"}
              </span>
            </div>

            <div className="stat-card">
              <span className="stat-label">Węglowodany</span>
              <span className="stat-value">
                {formatNumber(eaten.carbs, 1)}{" "}
                <span className="small muted" style={{ fontWeight: 500 }}>
                  g
                </span>
              </span>
              <span className="stat-sub">
                {goal ? `Cel: ${formatNumber(goal.carbs, 0)} g` : "Cel nieustawiony"}
              </span>
            </div>

            <div className="stat-card">
              <span className="stat-label">Tłuszcze</span>
              <span className="stat-value">
                {formatNumber(eaten.fat, 1)}{" "}
                <span className="small muted" style={{ fontWeight: 500 }}>
                  g
                </span>
              </span>
              <span className="stat-sub">
                {goal ? `Cel: ${formatNumber(goal.fat, 0)} g` : "Cel nieustawiony"}
              </span>
            </div>
          </div>

          <section className="card stack-md">
            <div className="row-between">
              <h2 className="card-title">Realizacja celu dziennego</h2>
              <div className="row" style={{ gap: 8 }}>
                <button
                  type="button"
                  className="btn btn-outline-primary btn-sm"
                  onClick={() => onNavigate("recipes")}
                >
                  🍳 Znajdź przepis
                </button>
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  onClick={() => onNavigate("meals")}
                >
                  + Zarejestruj posiłek
                </button>
              </div>
            </div>

            <MacroProgressBar
              label="Energia (kalorie)"
              eaten={eaten.calories}
              goal={goal?.calories}
              unit="kcal"
              large
            />

            <div className="grid-3">
              <MacroProgressBar
                label="Białko"
                eaten={eaten.protein}
                goal={goal?.protein}
                unit="g"
              />
              <MacroProgressBar
                label="Węglowodany"
                eaten={eaten.carbs}
                goal={goal?.carbs}
                unit="g"
              />
              <MacroProgressBar
                label="Tłuszcze"
                eaten={eaten.fat}
                goal={goal?.fat}
                unit="g"
              />
            </div>

            <MealSplitPanel
              mealsPerDay={mealsPerDay}
              onChangeMealsPerDay={onChangeMealsPerDay}
              goal={goal}
              eaten={eaten}
              eatenMealsCount={meals.length}
            />
          </section>

          <section className="card stack-sm">
            <div className="row-between">
              <div>
                <h2 className="card-title">
                  {chartEndDate === todayUtc
                    ? "Ostatnie 7 dni (kalorie)"
                    : `Kalorie (${formatShortDatePl(chartStartDate)} – ${formatShortDatePl(chartEndDate)})`}
                </h2>
                <p className="small muted">
                  Kliknij dowolny słupek, aby przejść do wybranego dnia. Przerywana linia oznacza dzienny cel.
                </p>
              </div>
              <div className="row" style={{ gap: 12 }}>
                <div className="row small muted" style={{ gap: 10 }}>
                  <span className="row" style={{ gap: 5 }}>
                    <span className="status-dot" style={{ background: "var(--blue)" }} />
                    &lt;80%
                  </span>
                  <span className="row" style={{ gap: 5 }}>
                    <span className="status-dot green" />
                    80–105%
                  </span>
                  <span className="row" style={{ gap: 5 }}>
                    <span className="status-dot yellow" />
                    105–120%
                  </span>
                  <span className="row" style={{ gap: 5 }}>
                    <span className="status-dot red" />
                    &gt;120%
                  </span>
                </div>

                <div className="date-switcher">
                  <button
                    type="button"
                    className="btn btn-ghost btn-sm"
                    onClick={handlePrevWindow}
                    title="Poprzednie 7 dni"
                  >
                    ←
                  </button>
                  <button
                    type="button"
                    className="btn btn-ghost btn-sm"
                    onClick={handleNextWindow}
                    disabled={chartEndDate >= todayUtc}
                    title="Kolejne 7 dni"
                  >
                    →
                  </button>
                  {chartEndDate !== todayUtc && (
                    <button
                      type="button"
                      className="btn btn-secondary btn-sm"
                      onClick={handleResetToRecentWindow}
                    >
                      Ostatnie 7 dni
                    </button>
                  )}
                </div>
              </div>
            </div>

            <WeeklyCaloriesChart
              days={days}
              selectedDate={selectedDate}
              onSelectDate={setSelectedDate}
            />
          </section>

          <div className="grid-2">
            <section className="card stack-sm">
              <div className="row-between">
                <h2 className="card-title">
                  Posiłki w dniu {formatShortDatePl(selectedDate)} ({meals.length})
                </h2>
                <button
                  type="button"
                  className="btn btn-ghost btn-sm"
                  onClick={() => onNavigate("meals")}
                >
                  Pełny dziennik →
                </button>
              </div>

              {meals.length === 0 ? (
                <div className="empty-state" style={{ padding: "20px 10px" }}>
                  <div>Brak zarejestrowanych posiłków w tym dniu.</div>
                </div>
              ) : (
                <div className="stack-sm">
                  {meals.map((meal, idx) => {
                    const recItem = recipesById[meal.recipe_id];
                    const recName =
                      recItem?.recipe?.name || `Przepis #${meal.recipe_id}`;
                    const mealKcal = recItem
                      ? recItem.recipe_nutrition.calories * meal.quantity
                      : null;
                    const mealNumber = idx + 1;
                    const isExtra = mealNumber > mealsPerDay;
                    return (
                      <div key={meal.id} className="card-subtle row-between">
                        <div className="stack-sm" style={{ gap: 4 }}>
                          <div className="row" style={{ gap: 8 }}>
                            <span
                              className={`badge ${
                                isExtra ? "badge-yellow" : "badge-blue"
                              }`}
                            >
                              {isExtra
                                ? `Posiłek ${mealNumber} (dodatkowy)`
                                : `Posiłek ${mealNumber} z ${mealsPerDay}`}
                            </span>
                            <span style={{ fontWeight: 600 }}>{recName}</span>
                          </div>
                          <div className="small muted">
                            Porcja: {formatNumber(meal.quantity, 2)}× ·{" "}
                            {formatTimeFromIso(meal.created_at)}
                          </div>
                        </div>
                        {mealKcal !== null && (
                          <span className="badge badge-green">
                            {formatNumber(mealKcal, 0)} kcal
                          </span>
                        )}
                      </div>
                    );
                  })}
                </div>
              )}
            </section>

            <section className="card stack-sm">
              <div className="row-between">
                <h2 className="card-title">Zużyj wkrótce ({expiringSoon.length})</h2>
                <button
                  type="button"
                  className="btn btn-ghost btn-sm"
                  onClick={() => onNavigate("pantry")}
                >
                  Otwórz spiżarnię →
                </button>
              </div>

              {expiringSoon.length === 0 ? (
                <div className="empty-state" style={{ padding: "20px 10px" }}>
                  <div>Wszystkie produkty w spiżarni mają jeszcze zapas świeżości.</div>
                </div>
              ) : (
                <div className="stack-sm">
                  {expiringSoon.slice(0, 6).map((item) => (
                    <div key={item.id} className="card-subtle row-between">
                      <div>
                        <div style={{ fontWeight: 600 }}>
                          {translateProduct(item.product_name)}
                        </div>
                        <div className="small muted">
                          {formatFridgeAmount(item)}
                        </div>
                      </div>
                      <span
                        className={`badge ${
                          item.shelf_life_left === 0 ? "badge-red" : "badge-yellow"
                        }`}
                      >
                        {item.shelf_life_left === 0
                          ? "Wygasa dziś"
                          : `${item.shelf_life_left} dni`}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </section>
          </div>
        </>
      )}
    </div>
  );
}
