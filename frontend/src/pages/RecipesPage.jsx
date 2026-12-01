import { useCallback, useEffect, useMemo, useState } from "react";
import { listRecipes } from "../api/recipesApi";
import { getUserGoal, listUserProducts } from "../api/userApi";
import AlertBanner from "../components/AlertBanner";
import LoadingState from "../components/LoadingState";
import LogMealModal from "../components/LogMealModal";
import { CURRENT_USER_ID } from "../config/constants";
import {
  buildFridgeAmountMap,
  evaluateRecipeMatch,
  formatNumber,
  formatRecipeIngredientAmount,
  getIngredientStatus,
  translateDifficulty,
  translateProduct,
  translateUnit,
} from "../utils/translations";

const FALLBACK_DAILY_KCAL = 2000;

const MEAL_COUNT_OPTIONS = [
  { value: 3, label: "3 posiłki" },
  { value: 4, label: "4 posiłki" },
  { value: 5, label: "5 posiłków" },
];

const SORT_OPTIONS = [
  {
    value: "score:desc",
    label: "Najwyższe dopasowanie (70/30)",
  },
  {
    value: "owned_products_count:desc",
    label: "Najwięcej posiadanych składników",
  },
  { value: "time:asc", label: "Najszybsze (czas rosnąco)" },
  { value: "calories:asc", label: "Najmniej kaloryczne (kcal rosnąco)" },
  { value: "calories:desc", label: "Najbardziej kaloryczne (kcal malejąco)" },
  { value: "protein:desc", label: "Najwięcej białka (malejąco)" },
  { value: "difficulty:asc", label: "Poziom trudności (od najłatwiejszych)" },
  { value: "products_count:asc", label: "Najmniej składników" },
  { value: "name:asc", label: "Alfabetycznie (A–Z)" },
];

const DIFFICULTIES = ["easy", "medium", "hard"];

export default function RecipesPage({
  hasGoal,
  onNavigate,
  mealsPerDay = 4,
  onChangeMealsPerDay,
}) {
  const [recipes, setRecipes] = useState([]);
  const [fridge, setFridge] = useState([]);
  const [activeGoal, setActiveGoal] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const [searchName, setSearchName] = useState("");
  const [isVegetarian, setIsVegetarian] = useState(false);
  const [isGlutenFree, setIsGlutenFree] = useState(false);
  const [hideZeroOwned, setHideZeroOwned] = useState(true);
  const [selectedDifficulties, setSelectedDifficulties] = useState([]);
  const [maxTime, setMaxTime] = useState("");
  const [maxCalories, setMaxCalories] = useState("");
  const [sortValue, setSortValue] = useState("score:desc");

  const [detailsEntry, setDetailsEntry] = useState(null);
  const [mealModalItem, setMealModalItem] = useState(null);

  const [reloadTick, setReloadTick] = useState(0);

  const loadData = useCallback(() => {
    setLoading(true);
    setReloadTick((t) => t + 1);
  }, []);

  useEffect(() => {
    let active = true;
    const timer = setTimeout(() => {
      const [rawField, rawOrder] = sortValue.split(":");
      const apiSort =
        rawField === "score"
          ? { field: "owned_products_count", order: "desc" }
          : { field: rawField, order: rawOrder };

      const filters = {};
      if (searchName.trim()) {
        filters.name = searchName.trim();
      }
      if (isVegetarian) {
        filters.is_vegetarian = true;
      }
      if (isGlutenFree) {
        filters.is_gluten_free = true;
      }
      if (selectedDifficulties.length > 0) {
        filters.difficulty = selectedDifficulties;
      }
      if (maxTime !== "" && Number(maxTime) > 0) {
        filters.time = { operator: "less", value: Math.floor(Number(maxTime)) + 1 };
      }
      if (maxCalories !== "" && Number(maxCalories) > 0) {
        filters.calories = { operator: "less", value: Number(maxCalories) + 0.01 };
      }

      Promise.all([
        listRecipes({
          user_id: CURRENT_USER_ID,
          filters: Object.keys(filters).length > 0 ? filters : undefined,
          sort: apiSort,
        }),
        listUserProducts({
          user_id: CURRENT_USER_ID,
          sort: { field: "shelf_life_left", order: "asc" },
        }),
        getUserGoal(CURRENT_USER_ID),
      ])
        .then(([recipesRes, fridgeRes, goalData]) => {
          if (!active) return;
          setError(null);
          setRecipes(recipesRes?.recipes || []);
          setFridge(fridgeRes?.users_products || []);
          setActiveGoal(goalData);
        })
        .catch((err) => {
          if (!active) return;
          setError(err.message || "Nie udało się pobrać listy przepisów.");
        })
        .finally(() => {
          if (active) setLoading(false);
        });
    }, 150);

    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [
    sortValue,
    searchName,
    isVegetarian,
    isGlutenFree,
    selectedDifficulties,
    maxTime,
    maxCalories,
    reloadTick,
  ]);

  const fridgeMap = useMemo(() => buildFridgeAmountMap(fridge), [fridge]);

  const dailyGoalKcal = activeGoal?.calories || FALLBACK_DAILY_KCAL;
  const targetMealKcal = dailyGoalKcal / mealsPerDay;

  const scoredRecipes = useMemo(() => {
    const filteredAndScored = [];

    for (const item of recipes) {
      const { recipe } = item;
      if (isVegetarian && !recipe.is_vegetarian) continue;
      if (isGlutenFree && !recipe.is_gluten_free) continue;

      const match = evaluateRecipeMatch(item, fridgeMap, targetMealKcal, 1);

      if (hideZeroOwned && match.ownedCount === 0) continue;

      filteredAndScored.push({ item, match });
    }

    if (sortValue === "score:desc") {
      filteredAndScored.sort((a, b) => {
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
    }

    return filteredAndScored;
  }, [
    recipes,
    fridgeMap,
    targetMealKcal,
    isVegetarian,
    isGlutenFree,
    hideZeroOwned,
    sortValue,
  ]);

  const activeDetailsEntry = useMemo(() => {
    if (!detailsEntry) return null;
    const found = scoredRecipes.find(
      (entry) => entry.item.recipe.id === detailsEntry.item.recipe.id,
    );
    if (found) return found;
    return {
      item: detailsEntry.item,
      match: evaluateRecipeMatch(detailsEntry.item, fridgeMap, targetMealKcal, 1),
    };
  }, [detailsEntry, scoredRecipes, fridgeMap, targetMealKcal]);

  const toggleDifficulty = (diff) => {
    setSelectedDifficulties((prev) =>
      prev.includes(diff) ? prev.filter((d) => d !== diff) : [...prev, diff],
    );
  };

  const resetFilters = () => {
    setSearchName("");
    setIsVegetarian(false);
    setIsGlutenFree(false);
    setHideZeroOwned(true);
    setSelectedDifficulties([]);
    setMaxTime("");
    setMaxCalories("");
    setSortValue("score:desc");
  };

  const hasActiveFilters =
    searchName.trim() !== "" ||
    isVegetarian ||
    isGlutenFree ||
    !hideZeroOwned ||
    selectedDifficulties.length > 0 ||
    maxTime !== "" ||
    maxCalories !== "";

  return (
    <div className="stack-lg">
      <div className="page-header">
        <div>
          <h1 className="page-title">Przepisy</h1>
          <p className="page-subtitle">
            Ranking przepisów oparty o pokrycie spiżarni (70%) i dopasowanie kaloryczne do 1 posiłku (30%).
          </p>
        </div>

        <div className="row small muted" style={{ gap: 14 }}>
          <span className="row" style={{ gap: 6 }}>
            <span className="status-dot green" /> Masz wystarczająco
          </span>
          <span className="row" style={{ gap: 6 }}>
            <span className="status-dot yellow" /> Masz za mało
          </span>
          <span className="row" style={{ gap: 6 }}>
            <span className="status-dot red" /> Brak w spiżarni
          </span>
        </div>
      </div>

      <section className="card-subtle row-between" style={{ padding: "12px 16px" }}>
        <div className="row" style={{ gap: 10 }}>
          <strong className="small">Liczba posiłków dziennie:</strong>
          <div className="row" style={{ gap: 6 }}>
            {MEAL_COUNT_OPTIONS.map((opt) => (
              <button
                key={opt.value}
                type="button"
                className={`chip${mealsPerDay === opt.value ? " active" : ""}`}
                onClick={() => onChangeMealsPerDay?.(opt.value)}
                style={{ padding: "4px 10px", fontSize: "0.82rem" }}
              >
                {opt.label}
              </button>
            ))}
          </div>
        </div>

        <div className="row" style={{ gap: 10 }}>
          <span className="badge badge-green" style={{ fontSize: "0.84rem" }}>
            Cel na 1 posiłek: {formatNumber(Math.round(targetMealKcal), 0)} kcal
          </span>
          <span className="small muted">
            ({formatNumber(dailyGoalKcal, 0)} kcal/dzień
            {activeGoal ? "" : " · domyślny cel"})
          </span>
        </div>
      </section>

      <section className="card stack-md">
        <div className="form-grid">
          <div className="field">
            <label className="field-label" htmlFor="recipe-search">
              Szukaj po nazwie
            </label>
            <input
              id="recipe-search"
              type="text"
              className="input"
              placeholder="np. naleśniki, kurczak, zupa..."
              value={searchName}
              onChange={(e) => setSearchName(e.target.value)}
            />
          </div>

          <div className="field">
            <label className="field-label" htmlFor="recipe-sort">
              Sortowanie
            </label>
            <select
              id="recipe-sort"
              className="select"
              value={sortValue}
              onChange={(e) => setSortValue(e.target.value)}
            >
              {SORT_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          <div className="field">
            <label className="field-label" htmlFor="recipe-max-time">
              Maks. czas (min)
            </label>
            <input
              id="recipe-max-time"
              type="number"
              min="5"
              step="5"
              className="input"
              placeholder="np. 30"
              value={maxTime}
              onChange={(e) => setMaxTime(e.target.value)}
            />
          </div>

          <div className="field">
            <label className="field-label" htmlFor="recipe-max-kcal">
              Maks. kalorie (kcal)
            </label>
            <input
              id="recipe-max-kcal"
              type="number"
              min="50"
              step="50"
              className="input"
              placeholder="np. 600"
              value={maxCalories}
              onChange={(e) => setMaxCalories(e.target.value)}
            />
          </div>
        </div>

        <div className="row-between">
          <div className="row" style={{ gap: 14 }}>
            <div className="row" style={{ gap: 6 }}>
              <span className="small muted" style={{ fontWeight: 600 }}>
                Trudność:
              </span>
              {DIFFICULTIES.map((diff) => (
                <button
                  key={diff}
                  type="button"
                  className={`chip${
                    selectedDifficulties.includes(diff) ? " active" : ""
                  }`}
                  onClick={() => toggleDifficulty(diff)}
                >
                  {translateDifficulty(diff)}
                </button>
              ))}
            </div>

            <label className="checkbox-row">
              <input
                type="checkbox"
                checked={isVegetarian}
                onChange={(e) => setIsVegetarian(e.target.checked)}
              />
              <span>Wegetariańskie</span>
            </label>

            <label className="checkbox-row">
              <input
                type="checkbox"
                checked={isGlutenFree}
                onChange={(e) => setIsGlutenFree(e.target.checked)}
              />
              <span>Bez glutenu</span>
            </label>

            <label className="checkbox-row">
              <input
                type="checkbox"
                checked={hideZeroOwned}
                onChange={(e) => setHideZeroOwned(e.target.checked)}
              />
              <span>Ukryj przepisy bez żadnego składnika w spiżarni</span>
            </label>
          </div>

          {hasActiveFilters && (
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              onClick={resetFilters}
            >
              Wyczyść filtry
            </button>
          )}
        </div>
      </section>

      {error && (
        <AlertBanner
          type="error"
          message={error}
          action={
            <button type="button" className="btn btn-secondary btn-sm" onClick={loadData}>
              Spróbuj ponownie
            </button>
          }
        />
      )}

      {loading ? (
        <LoadingState message="Wyszukiwanie i punktowanie przepisów..." />
      ) : scoredRecipes.length === 0 ? (
        <div className="card empty-state">
          <span className="empty-state-icon" aria-hidden="true">
            🍲
          </span>
          <div>
            {hideZeroOwned && recipes.length > 0
              ? "Żaden z przepisów nie pasuje do obecnych składników w Twojej spiżarni."
              : "Nie znaleziono przepisów spełniających podane kryteria."}
          </div>
          <div className="row" style={{ gap: 8 }}>
            {hideZeroOwned && recipes.length > 0 && (
              <button
                type="button"
                className="btn btn-outline-primary btn-sm"
                onClick={() => setHideZeroOwned(false)}
              >
                Pokaż również przepisy z 0 składników ({recipes.length})
              </button>
            )}
            {hasActiveFilters && (
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={resetFilters}
              >
                Wyczyść filtry
              </button>
            )}
          </div>
        </div>
      ) : (
        <div className="grid-2">
          {scoredRecipes.map(({ item, match }) => {
            const { recipe, recipe_nutrition: nut } = item;

            return (
              <article key={recipe.id} className="card stack-md">
                <div className="stack-sm" style={{ gap: 8 }}>
                  <div className="row-between" style={{ alignItems: "flex-start" }}>
                    <h2 className="card-title" style={{ flex: 1 }}>
                      {recipe.name}
                    </h2>
                    <div className="row" style={{ gap: 6, justifyContent: "flex-end" }}>
                      <span
                        className={`badge ${match.scoreClass}`}
                        title="Wynik ważony: 70% pokrycie składników + 30% bliskość kaloryczna"
                      >
                        Dopasowanie: {match.score}%
                      </span>
                      <span
                        className={`badge ${match.badgeClass}`}
                        title={
                          match.missingCount > 0 && match.partialCount > 0
                            ? `${match.fullCount} w pełni, ${match.partialCount} za mało, ${match.missingCount} brak w spiżarni`
                            : undefined
                        }
                      >
                        {match.badgeText}
                      </span>
                    </div>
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

                  <div className="row" style={{ gap: 6 }}>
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

                <div className="card-subtle">
                  <div className="grid-4">
                    <div>
                      <div className="small muted">Kalorie</div>
                      <strong>{formatNumber(nut.calories, 0)} kcal</strong>
                    </div>
                    <div>
                      <div className="small muted">Białko</div>
                      <strong>{formatNumber(nut.protein, 1)} g</strong>
                    </div>
                    <div>
                      <div className="small muted">Węgl.</div>
                      <strong>{formatNumber(nut.carbs, 1)} g</strong>
                    </div>
                    <div>
                      <div className="small muted">Tłuszcz</div>
                      <strong>{formatNumber(nut.fat, 1)} g</strong>
                    </div>
                  </div>
                </div>

                <div className="stack-sm" style={{ gap: 6 }}>
                  <span className="small muted" style={{ fontWeight: 600 }}>
                    Składniki:
                  </span>
                  <div className="row" style={{ gap: 6 }}>
                    {recipe.recipes_products.map((ing) => {
                      const check = getIngredientStatus(ing, fridgeMap, 1);
                      return (
                        <span
                          key={ing.product_id}
                          className="badge badge-neutral"
                          title={
                            check.status === "green"
                              ? "Masz wystarczającą ilość w spiżarni"
                              : check.status === "yellow"
                                ? `W spiżarni: ${formatNumber(check.have, 1)} ${translateUnit(ing.measurement)} z wymaganych ${formatNumber(check.required, 1)} ${translateUnit(ing.measurement)}`
                                : "Brak produktu w spiżarni"
                          }
                        >
                          <span className={`status-dot ${check.status}`} />
                          {translateProduct(ing.product_name)} (
                          {formatRecipeIngredientAmount(ing, 1)})
                        </span>
                      );
                    })}
                  </div>
                </div>

                <div className="row-between" style={{ marginTop: "auto" }}>
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    onClick={() => setDetailsEntry({ item, match })}
                  >
                    Szczegóły i instrukcja
                  </button>

                  <button
                    type="button"
                    className="btn btn-primary btn-sm"
                    onClick={() => setMealModalItem(item)}
                  >
                    🍽️ Zarejestruj posiłek
                  </button>
                </div>
              </article>
            );
          })}
        </div>
      )}

      {activeDetailsEntry && (
        <div
          className="modal-backdrop"
          role="dialog"
          aria-modal="true"
          aria-labelledby="recipe-details-title"
          onClick={(e) => {
            if (e.target === e.currentTarget) setDetailsEntry(null);
          }}
        >
          <div className="modal-panel" style={{ maxWidth: 640 }}>
            <div className="row-between" style={{ alignItems: "flex-start" }}>
              <div className="stack-sm" style={{ gap: 6, flex: 1 }}>
                <h2 id="recipe-details-title" className="card-title">
                  {activeDetailsEntry.item.recipe.name}
                </h2>
                <div className="row" style={{ gap: 6 }}>
                  <span className={`badge ${activeDetailsEntry.match.scoreClass}`}>
                    Dopasowanie: {activeDetailsEntry.match.score}%
                  </span>
                  <span className={`badge ${activeDetailsEntry.match.badgeClass}`}>
                    {activeDetailsEntry.match.badgeText}
                  </span>
                  <span className="badge badge-neutral">
                    ⏱ {activeDetailsEntry.item.recipe.time} min
                  </span>
                  <span className="badge badge-blue">
                    {translateDifficulty(activeDetailsEntry.item.recipe.difficulty)}
                  </span>
                  {activeDetailsEntry.item.recipe.is_vegetarian && (
                    <span className="badge badge-green">Wege</span>
                  )}
                  {activeDetailsEntry.item.recipe.is_gluten_free && (
                    <span className="badge badge-green">Bez glutenu</span>
                  )}
                </div>
              </div>
              <button
                type="button"
                className="btn btn-ghost btn-sm"
                onClick={() => setDetailsEntry(null)}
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
                  {activeDetailsEntry.match.ingredientsPercent}%
                </strong>{" "}
                (70%) · Kalorie:{" "}
                <strong style={{ color: "var(--text)" }}>
                  {activeDetailsEntry.match.caloriesPercent}%
                </strong>{" "}
                (30%)
              </div>
            </div>

            <div className="card-subtle">
              <div className="grid-4">
                <div>
                  <div className="small muted">Kalorie</div>
                  <strong>
                    {formatNumber(
                      activeDetailsEntry.item.recipe_nutrition.calories,
                      0,
                    )}{" "}
                    kcal
                  </strong>
                </div>
                <div>
                  <div className="small muted">Białko</div>
                  <strong>
                    {formatNumber(
                      activeDetailsEntry.item.recipe_nutrition.protein,
                      1,
                    )}{" "}
                    g
                  </strong>
                </div>
                <div>
                  <div className="small muted">Węglowodany</div>
                  <strong>
                    {formatNumber(
                      activeDetailsEntry.item.recipe_nutrition.carbs,
                      1,
                    )}{" "}
                    g
                  </strong>
                </div>
                <div>
                  <div className="small muted">Tłuszcze</div>
                  <strong>
                    {formatNumber(
                      activeDetailsEntry.item.recipe_nutrition.fat,
                      1,
                    )}{" "}
                    g
                  </strong>
                </div>
              </div>
            </div>

            <div className="stack-sm">
              <strong className="small">Składniki vs stan spiżarni:</strong>
              <div className="stack-sm" style={{ gap: 6 }}>
                {activeDetailsEntry.item.recipe.recipes_products.map((ing) => {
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
                {activeDetailsEntry.item.recipe.instruction ||
                  "Brak opisu przygotowania."}
              </p>
            </div>

            <div className="row" style={{ justifyContent: "flex-end" }}>
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => setDetailsEntry(null)}
              >
                Zamknij
              </button>
              <button
                type="button"
                className="btn btn-primary"
                onClick={() => {
                  const chosen = activeDetailsEntry.item;
                  setDetailsEntry(null);
                  setMealModalItem(chosen);
                }}
              >
                🍽️ Zarejestruj posiłek
              </button>
            </div>
          </div>
        </div>
      )}

      {mealModalItem && (
        <LogMealModal
          recipeItem={mealModalItem}
          fridgeMap={fridgeMap}
          hasGoal={hasGoal}
          onClose={() => setMealModalItem(null)}
          onSuccess={() => {
            loadData();
          }}
          onGoToProfile={() => onNavigate("profile")}
        />
      )}
    </div>
  );
}
