import { useMemo, useState } from "react";
import { addUserMeal } from "../api/userApi";
import { CURRENT_USER_ID } from "../config/constants";
import {
  formatNumber,
  formatRecipeIngredientAmount,
} from "../utils/formatters";
import { getIngredientStatus } from "../utils/recipeScoring";
import { translateProduct, translateUnit } from "../utils/translations";
import AlertBanner from "./AlertBanner";

const PORTION_PRESETS = [0.5, 1, 1.5, 2];

export default function LogMealModal({
  recipeItem,
  fridgeMap = {},
  hasGoal = true,
  onClose,
  onSuccess,
  onGoToProfile,
}) {
  const [quantity, setQuantity] = useState("1");
  const [consumeProducts, setConsumeProducts] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState(null);
  const [savedMeal, setSavedMeal] = useState(null);

  const parsedQty = Number(quantity);
  const validQty = Number.isFinite(parsedQty) && parsedQty > 0;

  const recipe = recipeItem?.recipe;
  const nutrition = recipeItem?.recipe_nutrition;

  const productNamesById = useMemo(() => {
    const map = {};
    for (const ing of recipe?.recipes_products || []) {
      map[ing.product_id] = translateProduct(ing.product_name);
    }
    return map;
  }, [recipe]);

  const ingredientChecks = useMemo(() => {
    const mult = validQty ? parsedQty : 1;
    return (recipe?.recipes_products || []).map((ing) => ({
      ...ing,
      ...getIngredientStatus(ing, fridgeMap, mult),
    }));
  }, [recipe, fridgeMap, parsedQty, validQty]);

  const missingOrShortCount = ingredientChecks.filter(
    (ing) => ing.status !== "green",
  ).length;

  const scaledNutrition = useMemo(() => {
    const mult = validQty ? parsedQty : 0;
    return {
      calories: (nutrition?.calories || 0) * mult,
      protein: (nutrition?.protein || 0) * mult,
      carbs: (nutrition?.carbs || 0) * mult,
      fat: (nutrition?.fat || 0) * mult,
    };
  }, [nutrition, parsedQty, validQty]);

  if (!recipeItem) return null;

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!validQty) {
      setError("Podaj poprawną porcję większą od zera (maks. 2 miejsca po przecinku).");
      return;
    }

    const roundedQty = Math.round(parsedQty * 100) / 100;
    setIsSaving(true);
    setError(null);

    try {
      const created = await addUserMeal({
        user_id: CURRENT_USER_ID,
        recipe_id: recipe.id,
        quantity: roundedQty,
        consume_products: consumeProducts,
      });
      setSavedMeal(created);
      onSuccess?.(created);
    } catch (err) {
      setError(err.message || "Nie udało się zapisać posiłku.");
    } finally {
      setIsSaving(false);
    }
  };

  const shortfalls = (savedMeal?.consumed_products || []).filter(
    (item) => item.missing_amount > 0,
  );

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="log-meal-title">
      <div className="modal-panel">
        <div className="row-between">
          <div>
            <h2 id="log-meal-title" className="card-title">
              Zarejestruj zjedzony posiłek
            </h2>
            <p className="small muted">{recipe.name}</p>
          </div>
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={onClose}
            aria-label="Zamknij okno"
          >
            ✕
          </button>
        </div>

        {!hasGoal ? (
          <AlertBanner
            type="warning"
            title="Wymagany cel żywieniowy"
            message="Aby rejestrować zjedzone posiłki, najpierw utwórz profil i zapisz swój dzienny cel żywieniowy."
            action={
              <button
                type="button"
                className="btn btn-primary btn-sm"
                onClick={() => {
                  onClose();
                  onGoToProfile?.();
                }}
              >
                Przejdź do Profilu i Celów
              </button>
            }
          />
        ) : savedMeal ? (
          <div className="stack-md">
            <AlertBanner
              type="success"
              title="Posiłek został zapisany w dzienniku!"
              message={`Zarejestrowano ${formatNumber(savedMeal.quantity, 2)} porcji dania „${recipe.name}” (${formatNumber(scaledNutrition.calories, 0)} kcal).`}
            />

            {consumeProducts && shortfalls.length > 0 && (
              <div className="card-subtle stack-sm">
                <strong style={{ color: "var(--yellow)" }}>
                  Brakujące ilości w spiżarni:
                </strong>
                <p className="small muted">
                  Posiłek został zapisany, a dostępne składniki odjęto ze spiżarni. Zabrakło:
                </p>
                <ul style={{ margin: 0, paddingLeft: 18 }} className="small">
                  {shortfalls.map((item) => (
                    <li key={item.product_id}>
                      <strong>
                        {productNamesById[item.product_id] || `Produkt #${item.product_id}`}
                      </strong>
                      : zabrakło {formatNumber(item.missing_amount, 1)}{" "}
                      {translateUnit(item.unit)}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {consumeProducts && shortfalls.length === 0 && (
              <p className="small muted">
                Wszystkie potrzebne składniki zostały automatycznie odjęte ze spiżarni.
              </p>
            )}

            <div className="row" style={{ justifyContent: "flex-end" }}>
              <button type="button" className="btn btn-primary" onClick={onClose}>
                Gotowe
              </button>
            </div>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="stack-md">
            {error && (
              <AlertBanner
                type="error"
                message={error}
                onClose={() => setError(null)}
              />
            )}

            <div className="field">
              <label className="field-label" htmlFor="meal-portion-input">
                Wielkość porcji (1 = cały przepis)
              </label>
              <div className="row">
                {PORTION_PRESETS.map((preset) => (
                  <button
                    key={preset}
                    type="button"
                    className={`chip${Number(quantity) === preset ? " active" : ""}`}
                    onClick={() => setQuantity(String(preset))}
                  >
                    {formatNumber(preset, 1)}×
                  </button>
                ))}
                <input
                  id="meal-portion-input"
                  type="number"
                  min="0.05"
                  max="20"
                  step="0.05"
                  value={quantity}
                  onChange={(e) => setQuantity(e.target.value)}
                  className="input"
                  style={{ width: 110 }}
                />
              </div>
            </div>

            <div className="card-subtle">
              <div className="small muted" style={{ marginBottom: 8 }}>
                Wartości odżywcze dla wybranej porcji:
              </div>
              <div className="grid-4">
                <div>
                  <div className="small muted">Kalorie</div>
                  <strong>{formatNumber(scaledNutrition.calories, 0)} kcal</strong>
                </div>
                <div>
                  <div className="small muted">Białko</div>
                  <strong>{formatNumber(scaledNutrition.protein, 1)} g</strong>
                </div>
                <div>
                  <div className="small muted">Węglowodany</div>
                  <strong>{formatNumber(scaledNutrition.carbs, 1)} g</strong>
                </div>
                <div>
                  <div className="small muted">Tłuszcze</div>
                  <strong>{formatNumber(scaledNutrition.fat, 1)} g</strong>
                </div>
              </div>
            </div>

            <label className="checkbox-row">
              <input
                type="checkbox"
                checked={consumeProducts}
                onChange={(e) => setConsumeProducts(e.target.checked)}
              />
              <span>Odejmij zużyte składniki ze spiżarni</span>
            </label>

            {consumeProducts && missingOrShortCount > 0 && (
              <AlertBanner
                type="warning"
                title="Nie masz pełnej ilości wszystkich składników"
                message={`W spiżarni brakuje lub jest za mało ${missingOrShortCount} z ${ingredientChecks.length} składników. Nadal możesz zapisać posiłek — dostępne produkty zostaną odjęte.`}
              />
            )}

            {consumeProducts && ingredientChecks.length > 0 && (
              <div className="stack-sm" style={{ gap: 6 }}>
                <span className="small muted">Składniki dla tej porcji:</span>
                {ingredientChecks.map((ing) => (
                  <div key={ing.product_id} className="row-between small">
                    <span className="row" style={{ gap: 8 }}>
                      <span className={`status-dot ${ing.status}`} />
                      <span>{translateProduct(ing.product_name)}</span>
                    </span>
                    <span className="muted">
                      wymagane: {formatRecipeIngredientAmount(ing, validQty ? parsedQty : 1)}
                    </span>
                  </div>
                ))}
              </div>
            )}

            <div className="row" style={{ justifyContent: "flex-end", marginTop: 4 }}>
              <button
                type="button"
                className="btn btn-secondary"
                onClick={onClose}
                disabled={isSaving}
              >
                Anuluj
              </button>
              <button
                type="submit"
                className="btn btn-primary"
                disabled={isSaving || !validQty}
              >
                {isSaving ? "Zapisywanie..." : "Zapisz posiłek"}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}
