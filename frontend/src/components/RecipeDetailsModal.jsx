import {
  formatNumber,
  formatRecipeIngredientAmount,
} from "../utils/formatters";
import { getIngredientStatus } from "../utils/recipeScoring";
import {
  translateDifficulty,
  translateProduct,
  translateUnit,
} from "../utils/translations";

export default function RecipeDetailsModal({
  recipeItem,
  match,
  fridgeMap = {},
  targetMealKcal,
  onClose,
  onLogMeal,
}) {
  if (!recipeItem || !match) return null;

  const { recipe, recipe_nutrition: nutrition } = recipeItem;

  return (
    <div
      className="modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-labelledby="recipe-details-title"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose?.();
      }}
    >
      <div className="modal-panel" style={{ maxWidth: 640 }}>
        <div className="row-between" style={{ alignItems: "flex-start" }}>
          <div className="stack-sm" style={{ gap: 6, flex: 1 }}>
            <h2 id="recipe-details-title" className="card-title">
              {recipe.name}
            </h2>
            <div className="row" style={{ gap: 6 }}>
              <span className={`badge ${match.scoreClass}`}>
                Dopasowanie: {match.score}%
              </span>
              <span className={`badge ${match.badgeClass}`}>
                {match.badgeText}
              </span>
              <span className="badge badge-neutral">⏱ {recipe.time} min</span>
              <span className="badge badge-blue">
                {translateDifficulty(recipe.difficulty)}
              </span>
              {recipe.is_vegetarian && (
                <span className="badge badge-green">Wege</span>
              )}
              {recipe.is_gluten_free && (
                <span className="badge badge-green">Bez glutenu</span>
              )}
            </div>
          </div>
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={onClose}
            aria-label="Zamknij szczegóły przepisu"
          >
            ✕
          </button>
        </div>

        <div className="card-subtle stack-sm" style={{ gap: 6 }}>
          <div className="row-between small">
            <strong>Składowe wyniku dopasowania (70/30):</strong>
            <span className="muted">
              Cel na 1 posiłek: {formatNumber(Math.round(targetMealKcal), 0)} kcal
            </span>
          </div>
          <div className="small muted">
            Składniki:{" "}
            <strong style={{ color: "var(--text)" }}>
              {match.ingredientsPercent}%
            </strong>{" "}
            (70%) · Kalorie:{" "}
            <strong style={{ color: "var(--text)" }}>
              {match.caloriesPercent}%
            </strong>{" "}
            (30%)
          </div>
        </div>

        <div className="card-subtle">
          <div className="grid-4">
            <div>
              <div className="small muted">Kalorie</div>
              <strong>{formatNumber(nutrition.calories, 0)} kcal</strong>
            </div>
            <div>
              <div className="small muted">Białko</div>
              <strong>{formatNumber(nutrition.protein, 1)} g</strong>
            </div>
            <div>
              <div className="small muted">Węglowodany</div>
              <strong>{formatNumber(nutrition.carbs, 1)} g</strong>
            </div>
            <div>
              <div className="small muted">Tłuszcze</div>
              <strong>{formatNumber(nutrition.fat, 1)} g</strong>
            </div>
          </div>
        </div>

        <div className="stack-sm">
          <strong className="small">Składniki vs stan spiżarni:</strong>
          <div className="stack-sm" style={{ gap: 6 }}>
            {recipe.recipes_products.map((ing) => {
              const check = getIngredientStatus(ing, fridgeMap, 1);
              return (
                <div key={ing.product_id} className="row-between small">
                  <span className="row" style={{ gap: 8 }}>
                    <span className={`status-dot ${check.status}`} />
                    <span>{translateProduct(ing.product_name)}</span>
                  </span>
                  <span className="muted">
                    potrzeba {formatRecipeIngredientAmount(ing, 1)} · masz{" "}
                    <strong style={{ color: "var(--text)" }}>
                      {formatNumber(check.have, 1)}{" "}
                      {translateUnit(ing.measurement)}
                    </strong>
                  </span>
                </div>
              );
            })}
          </div>
        </div>

        <div className="stack-sm">
          <strong className="small">Sposób przygotowania:</strong>
          <p className="small muted" style={{ lineHeight: 1.6 }}>
            {recipe.instruction || "Brak opisu przygotowania."}
          </p>
        </div>

        <div className="row" style={{ justifyContent: "flex-end" }}>
          <button type="button" className="btn btn-secondary" onClick={onClose}>
            Zamknij
          </button>
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => onLogMeal?.(recipeItem)}
          >
            🍽️ Zarejestruj posiłek
          </button>
        </div>
      </div>
    </div>
  );
}
