import { formatNumber } from "../utils/translations";

const MEAL_COUNT_OPTIONS = [
  { value: 3, label: "3 posiłki" },
  { value: 4, label: "4 posiłki" },
  { value: 5, label: "5 posiłków" },
];

export default function MealSplitPanel({
  mealsPerDay,
  onChangeMealsPerDay,
  goal,
  eaten,
  eatenMealsCount = 0,
}) {
  const remainingMeals = Math.max(0, mealsPerDay - eatenMealsCount);
  const remainingKcal = goal ? Math.max(0, goal.calories - (eaten?.calories || 0)) : 0;
  const remainingPerMealKcal =
    goal && remainingMeals > 0 ? Math.round(remainingKcal / remainingMeals) : null;

  return (
    <div className="card-subtle stack-sm">
      <div className="row-between">
        <div className="row" style={{ gap: 10 }}>
          <strong className="small">Planowany podział dnia:</strong>
          <div className="row" style={{ gap: 6 }}>
            {MEAL_COUNT_OPTIONS.map((opt) => (
              <button
                key={opt.value}
                type="button"
                className={`chip${mealsPerDay === opt.value ? " active" : ""}`}
                onClick={() => onChangeMealsPerDay(opt.value)}
                style={{ padding: "4px 10px", fontSize: "0.82rem" }}
              >
                {opt.label}
              </button>
            ))}
          </div>
        </div>

        <span
          className={`badge ${
            eatenMealsCount >= mealsPerDay ? "badge-green" : "badge-blue"
          }`}
        >
          Zjedzono: {eatenMealsCount} z {mealsPerDay}
        </span>
      </div>

      {goal ? (
        <div className="row-between small" style={{ gap: 12 }}>
          <div>
            <span className="muted">Sugerowana pula na 1 posiłek: </span>
            <strong>{formatNumber(goal.calories / mealsPerDay, 0)} kcal</strong>
            <span className="muted">
              {" "}
              (B: {formatNumber(goal.protein / mealsPerDay, 1)} g · W:{" "}
              {formatNumber(goal.carbs / mealsPerDay, 1)} g · T:{" "}
              {formatNumber(goal.fat / mealsPerDay, 1)} g)
            </span>
          </div>

          {remainingPerMealKcal !== null && (
            <div className="muted">
              Średnio na pozostałe ({remainingMeals}):{" "}
              <strong style={{ color: "var(--text)" }}>
                {formatNumber(remainingPerMealKcal, 0)} kcal/posiłek
              </strong>
            </div>
          )}
        </div>
      ) : (
        <div className="small muted">
          Ustaw dzienny cel żywieniowy, aby zobaczyć sugerowaną pulę kalorii i makroskładników na jeden posiłek.
        </div>
      )}
    </div>
  );
}
