import { useCallback, useEffect, useMemo, useState } from "react";
import { listRecipes } from "../api/recipesApi";
import {
  addUserMeal,
  getUserSummary,
  listUserMeals,
  listUserProducts,
  removeUserMeal,
} from "../api/userApi";
import AlertBanner from "../components/AlertBanner";
import LoadingState from "../components/LoadingState";
import MacroProgressBar from "../components/MacroProgressBar";
import MealSplitPanel from "../components/MealSplitPanel";
import { CURRENT_USER_ID } from "../config/constants";
import {
  formatDatePl,
  formatTimeFromIso,
  getUtcToday,
  shiftIsoDate,
} from "../utils/dates";
import { formatNumber } from "../utils/formatters";
import {
  buildFridgeAmountMap,
  evaluateRecipeMatch,
  getIngredientStatus,
} from "../utils/recipeScoring";
import { translateProduct, translateUnit } from "../utils/translations";

export default function MealLogPage({
  hasGoal,
  onNavigate,
  mealsPerDay = 4,
  onChangeMealsPerDay,
}) {
  const todayUtc = getUtcToday();
  const [selectedDate, setSelectedDate] = useState(todayUtc);

  const [meals, setMeals] = useState([]);
  const [daySummary, setDaySummary] = useState(null);
  const [recipes, setRecipes] = useState([]);
  const [fridge, setFridge] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [feedback, setFeedback] = useState(null);

  const [recipeSearch, setRecipeSearch] = useState("");
  const [selectedRecipeId, setSelectedRecipeId] = useState("");
  const [portion, setPortion] = useState("1");
  const [consumeProducts, setConsumeProducts] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [shortfallReport, setShortfallReport] = useState(null);

  const [restoreOnDelete, setRestoreOnDelete] = useState(true);
  const [deletingMealId, setDeletingMealId] = useState(null);

  const [reloadTick, setReloadTick] = useState(0);

  const loadData = useCallback(() => {
    setLoading(true);
    setReloadTick((t) => t + 1);
  }, []);

  useEffect(() => {
    let active = true;
    Promise.all([
      listUserMeals(CURRENT_USER_ID, selectedDate),
      getUserSummary({
        user_id: CURRENT_USER_ID,
        date_from: selectedDate,
      }),
      listRecipes({
        user_id: CURRENT_USER_ID,
        sort: { field: "owned_products_count", order: "desc" },
      }),
      listUserProducts({
        user_id: CURRENT_USER_ID,
        sort: { field: "shelf_life_left", order: "asc" },
      }),
    ])
      .then(([mealsRes, summaryRes, recipesRes, fridgeRes]) => {
        if (!active) return;
        setError(null);
        setMeals(mealsRes?.users_meals || []);
        setDaySummary(summaryRes?.days?.[0] || null);
        setRecipes(recipesRes?.recipes || []);
        setFridge(fridgeRes?.users_products || []);
      })
      .catch((err) => {
        if (!active) return;
        setError(err.message || "Nie udało się załadować dziennika posiłków.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [selectedDate, reloadTick]);

  const recipesById = useMemo(() => {
    const map = {};
    for (const item of recipes) {
      map[item.recipe.id] = item;
    }
    return map;
  }, [recipes]);

  const fridgeMap = useMemo(() => buildFridgeAmountMap(fridge), [fridge]);

  const targetMealKcal = (daySummary?.goal?.calories || 2000) / mealsPerDay;

  const filteredRecipes = useMemo(() => {
    const q = recipeSearch.trim().toLowerCase();
    const list = q
      ? recipes.filter((item) => item.recipe.name.toLowerCase().includes(q))
      : recipes;

    return list
      .map((item) => ({
        item,
        match: evaluateRecipeMatch(item, fridgeMap, targetMealKcal, 1),
      }))
      .sort((a, b) => {
        if (b.match.score !== a.match.score) {
          return b.match.score - a.match.score;
        }
        if (b.match.fullCount !== a.match.fullCount) {
          return b.match.fullCount - a.match.fullCount;
        }
        if (b.match.sKcal !== a.match.sKcal) {
          return b.match.sKcal - a.match.sKcal;
        }
        return a.item.recipe.id - b.item.recipe.id;
      });
  }, [recipes, recipeSearch, fridgeMap, targetMealKcal]);

  const selectedRecipeItem = useMemo(
    () => recipes.find((r) => String(r.recipe.id) === String(selectedRecipeId)) || null,
    [recipes, selectedRecipeId],
  );

  const parsedPortion = Number(portion);
  const validPortion = Number.isFinite(parsedPortion) && parsedPortion > 0;

  const selectedMissingCount = useMemo(() => {
    if (!selectedRecipeItem || !validPortion) return 0;
    return selectedRecipeItem.recipe.recipes_products.filter(
      (ing) => getIngredientStatus(ing, fridgeMap, parsedPortion).status !== "green",
    ).length;
  }, [selectedRecipeItem, fridgeMap, parsedPortion, validPortion]);

  const handleAddMeal = async (e) => {
    e.preventDefault();
    if (!selectedRecipeItem) {
      setError("Wybierz przepis z listy.");
      return;
    }
    if (!validPortion) {
      setError("Podaj poprawną porcję większą od zera.");
      return;
    }

    const roundedPortion = Math.round(parsedPortion * 100) / 100;
    setIsSaving(true);
    setError(null);
    setShortfallReport(null);

    try {
      const created = await addUserMeal({
        user_id: CURRENT_USER_ID,
        recipe_id: selectedRecipeItem.recipe.id,
        quantity: roundedPortion,
        consume_products: consumeProducts,
      });

      const productNames = {};
      for (const ing of selectedRecipeItem.recipe.recipes_products) {
        productNames[ing.product_id] = translateProduct(ing.product_name);
      }

      const missing = (created?.consumed_products || [])
        .filter((item) => item.missing_amount > 0)
        .map((item) => ({
          ...item,
          name: productNames[item.product_id] || `Produkt #${item.product_id}`,
        }));

      if (missing.length > 0) {
        setShortfallReport(missing);
      }

      setFeedback(
        `Dodano posiłek „${selectedRecipeItem.recipe.name}” (${formatNumber(roundedPortion, 2)}×).`,
      );
      setSelectedRecipeId("");
      setPortion("1");

      // backend zapisuje posilki po dacie UTC
      if (selectedDate !== todayUtc) {
        setSelectedDate(todayUtc);
      } else {
        loadData();
      }
    } catch (err) {
      setError(err.message || "Nie udało się zarejestrować posiłku.");
    } finally {
      setIsSaving(false);
    }
  };

  const handleDeleteMeal = async (meal) => {
    setDeletingMealId(meal.id);
    setError(null);
    try {
      await removeUserMeal(meal.id, restoreOnDelete);
      const recName =
        recipesById[meal.recipe_id]?.recipe?.name || `Przepis #${meal.recipe_id}`;
      setFeedback(
        restoreOnDelete
          ? `Usunięto posiłek „${recName}” i zwrócono zużyte produkty do spiżarni.`
          : `Usunięto posiłek „${recName}” (bez zwracania produktów do spiżarni).`,
      );
      loadData();
    } catch (err) {
      setError(err.message || "Nie udało się usunąć posiłku.");
    } finally {
      setDeletingMealId(null);
    }
  };

  const eaten = daySummary?.eaten || { calories: 0, protein: 0, carbs: 0, fat: 0 };
  const goal = daySummary?.goal || null;

  return (
    <div className="stack-lg">
      <div className="page-header">
        <div>
          <h1 className="page-title">Dziennik posiłków</h1>
          <p className="page-subtitle">
            Rejestruj zjedzone potrawy i przeglądaj historię posiłków dla dnia {formatDatePl(selectedDate)}.
          </p>
        </div>

        <div className="date-switcher">
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={() => setSelectedDate((d) => shiftIsoDate(d, -1))}
            title="Poprzedni dzień"
          >
            ←
          </button>
          <input
            type="date"
            value={selectedDate}
            onChange={(e) => e.target.value && setSelectedDate(e.target.value)}
            aria-label="Wybierz datę dziennika"
          />
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={() => setSelectedDate((d) => shiftIsoDate(d, 1))}
            title="Następny dzień"
          >
            →
          </button>
          {selectedDate !== todayUtc && (
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => setSelectedDate(todayUtc)}
            >
              Dzisiaj
            </button>
          )}
        </div>
      </div>

      {hasGoal === false && (
        <AlertBanner
          type="warning"
          title="Dodawanie posiłków jest zablokowane do czasu ustawienia celu"
          message="Utwórz profil użytkownika i zapisz dzienny cel żywieniowy, aby móc rejestrować nowe posiłki."
          action={
            <button
              type="button"
              className="btn btn-primary btn-sm"
              onClick={() => onNavigate("profile")}
            >
              Ustaw profil i cel
            </button>
          }
        />
      )}

      {feedback && (
        <AlertBanner
          type="success"
          message={feedback}
          onClose={() => setFeedback(null)}
        />
      )}

      {shortfallReport && shortfallReport.length > 0 && (
        <AlertBanner
          type="warning"
          title="Część składników nie wystarczyła w spiżarni"
          message={
            <ul style={{ margin: "4px 0 0", paddingLeft: 18 }}>
              {shortfallReport.map((item) => (
                <li key={item.product_id}>
                  <strong>{item.name}</strong>: zabrakło{" "}
                  {formatNumber(item.missing_amount, 1)} {translateUnit(item.unit)}
                </li>
              ))}
            </ul>
          }
          onClose={() => setShortfallReport(null)}
        />
      )}

      {error && (
        <AlertBanner
          type="error"
          message={error}
          onClose={() => setError(null)}
        />
      )}

      <section className="card stack-md">
        <div className="row-between">
          <h2 className="card-title">Bilans dnia ({formatDatePl(selectedDate)})</h2>
          <span className="small muted">
            {goal ? `Dzienny limit: ${formatNumber(goal.calories, 0)} kcal` : "Brak celu na ten dzień"}
          </span>
        </div>
        <div className="grid-4">
          <MacroProgressBar
            label="Kalorie"
            eaten={eaten.calories}
            goal={goal?.calories}
            unit="kcal"
          />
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

      <div className="grid-2" style={{ alignItems: "start" }}>
        <section className="card stack-md">
          <h2 className="card-title">➕ Zarejestruj nowy posiłek</h2>
          <p className="small muted">
            Nowy posiłek zapisuje się z bieżącą datą ({formatDatePl(todayUtc)}).
          </p>

          <form onSubmit={handleAddMeal} className="stack-md">
            <div className="field">
              <label className="field-label" htmlFor="meal-recipe-search">
                Filtruj przepisy
              </label>
              <input
                id="meal-recipe-search"
                type="text"
                className="input"
                placeholder="Wpisz nazwę potrawy..."
                value={recipeSearch}
                onChange={(e) => setRecipeSearch(e.target.value)}
                disabled={hasGoal === false}
              />
            </div>

            <div className="field">
              <label className="field-label" htmlFor="meal-recipe-select">
                Wybierz przepis
              </label>
              <select
                id="meal-recipe-select"
                className="select"
                value={selectedRecipeId}
                onChange={(e) => setSelectedRecipeId(e.target.value)}
                disabled={hasGoal === false}
                required
              >
                <option value="">— Wybierz danie —</option>
                {filteredRecipes.map(({ item, match }) => (
                  <option key={item.recipe.id} value={item.recipe.id}>
                    {item.recipe.name} — {formatNumber(item.recipe_nutrition.calories, 0)} kcal · Dopasowanie: {match.score}%
                  </option>
                ))}
              </select>
            </div>

            <div className="field">
              <label className="field-label" htmlFor="meal-qty">
                Porcja (1 = cały przepis)
              </label>
              <div className="row" style={{ gap: 6 }}>
                {[0.5, 1, 1.5, 2].map((p) => (
                  <button
                    key={p}
                    type="button"
                    className={`chip${Number(portion) === p ? " active" : ""}`}
                    onClick={() => setPortion(String(p))}
                    disabled={hasGoal === false}
                  >
                    {formatNumber(p, 1)}×
                  </button>
                ))}
                <input
                  id="meal-qty"
                  type="number"
                  min="0.05"
                  max="20"
                  step="0.05"
                  value={portion}
                  onChange={(e) => setPortion(e.target.value)}
                  className="input"
                  style={{ width: 95 }}
                  disabled={hasGoal === false}
                />
              </div>
            </div>

            {selectedRecipeItem && validPortion && (
              <div className="card-subtle stack-sm">
                <div className="small muted">Wartości dla tej porcji:</div>
                <div className="grid-4">
                  <div>
                    <div className="small muted">Kalorie</div>
                    <strong>
                      {formatNumber(
                        selectedRecipeItem.recipe_nutrition.calories * parsedPortion,
                        0,
                      )}{" "}
                      kcal
                    </strong>
                  </div>
                  <div>
                    <div className="small muted">Białko</div>
                    <strong>
                      {formatNumber(
                        selectedRecipeItem.recipe_nutrition.protein * parsedPortion,
                        1,
                      )}{" "}
                      g
                    </strong>
                  </div>
                  <div>
                    <div className="small muted">Węgl.</div>
                    <strong>
                      {formatNumber(
                        selectedRecipeItem.recipe_nutrition.carbs * parsedPortion,
                        1,
                      )}{" "}
                      g
                    </strong>
                  </div>
                  <div>
                    <div className="small muted">Tłuszcze</div>
                    <strong>
                      {formatNumber(
                        selectedRecipeItem.recipe_nutrition.fat * parsedPortion,
                        1,
                      )}{" "}
                      g
                    </strong>
                  </div>
                </div>
              </div>
            )}

            <label className="checkbox-row">
              <input
                type="checkbox"
                checked={consumeProducts}
                onChange={(e) => setConsumeProducts(e.target.checked)}
                disabled={hasGoal === false}
              />
              <span>Odejmij zużyte składniki ze spiżarni</span>
            </label>

            {consumeProducts && selectedMissingCount > 0 && (
              <AlertBanner
                type="warning"
                message={`Brakuje pełnej ilości dla ${selectedMissingCount} składników w spiżarni — dostępne produkty zostaną zużyte, a posiłek zostanie zapisany.`}
              />
            )}

            <button
              type="submit"
              className="btn btn-primary"
              disabled={
                hasGoal === false || !selectedRecipeItem || !validPortion || isSaving
              }
            >
              {isSaving ? "Zapisywanie..." : "🍽️ Dodaj posiłek do dziennika"}
            </button>
          </form>
        </section>

        <section className="card stack-md">
          <div className="row-between">
            <h2 className="card-title">
              📋 Zjedzone posiłki ({meals.length})
            </h2>
            <label className="checkbox-row small">
              <input
                type="checkbox"
                checked={restoreOnDelete}
                onChange={(e) => setRestoreOnDelete(e.target.checked)}
              />
              <span>Przy usuwaniu zwróć składniki do spiżarni</span>
            </label>
          </div>

          {loading ? (
            <LoadingState message="Ładowanie posiłków..." />
          ) : meals.length === 0 ? (
            <div className="empty-state">
              <span className="empty-state-icon" aria-hidden="true">
                🍽️
              </span>
              <div>Brak zapisanych posiłków w dniu {formatDatePl(selectedDate)}.</div>
              <div className="small muted">
                Dodaj posiłek w formularzu obok lub przejdź do zakładki Przepisy.
              </div>
            </div>
          ) : (
            <div className="stack-sm">
              {meals.map((meal, idx) => {
                const recItem = recipesById[meal.recipe_id];
                const recName =
                  recItem?.recipe?.name || `Przepis #${meal.recipe_id}`;
                const nut = recItem?.recipe_nutrition;
                const kcal = nut ? nut.calories * meal.quantity : null;
                const protein = nut ? nut.protein * meal.quantity : null;
                const carbs = nut ? nut.carbs * meal.quantity : null;
                const fat = nut ? nut.fat * meal.quantity : null;
                const mealNumber = idx + 1;
                const isExtra = mealNumber > mealsPerDay;

                return (
                  <div key={meal.id} className="card-subtle stack-sm">
                    <div className="row-between" style={{ alignItems: "flex-start" }}>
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
                          <strong style={{ fontSize: "0.98rem" }}>{recName}</strong>
                        </div>
                        <div className="small muted">
                          Porcja: <strong>{formatNumber(meal.quantity, 2)}×</strong> · Godzina:{" "}
                          {formatTimeFromIso(meal.created_at)}
                        </div>
                      </div>
                      <button
                        type="button"
                        className="btn btn-danger btn-sm"
                        disabled={deletingMealId === meal.id}
                        onClick={() => handleDeleteMeal(meal)}
                      >
                        {deletingMealId === meal.id ? "Usuwanie..." : "🗑 Usuń"}
                      </button>
                    </div>

                    {nut && (
                      <div className="row small" style={{ gap: 10 }}>
                        <span className="badge badge-green">
                          {formatNumber(kcal, 0)} kcal
                        </span>
                        <span className="muted">
                          B: {formatNumber(protein, 1)} g · W:{" "}
                          {formatNumber(carbs, 1)} g · T: {formatNumber(fat, 1)} g
                        </span>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
