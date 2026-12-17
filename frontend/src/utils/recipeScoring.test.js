import { describe, expect, it } from "vitest";
import {
  buildFridgeAmountMap,
  evaluateRecipeMatch,
  getIngredientStatus,
} from "./recipeScoring";

describe("buildFridgeAmountMap", () => {
  it("returns an empty object for empty or missing input", () => {
    expect(buildFridgeAmountMap([])).toEqual({});
    expect(buildFridgeAmountMap(null)).toEqual({});
    expect(buildFridgeAmountMap(undefined)).toEqual({});
  });

  it("uses quantity for pcs and total_measurement for weight or volume and sums duplicates", () => {
    const map = buildFridgeAmountMap([
      { product_id: 1, measurement: "pcs", quantity: 2, total_measurement: 100 },
      { product_id: 1, measurement: "pcs", quantity: 3, total_measurement: 150 },
      { product_id: 2, measurement: "g", quantity: 1, total_measurement: 250 },
      { product_id: 2, measurement: "g", quantity: 2, total_measurement: 500 },
      { product_id: 3, measurement: "ml", quantity: 1, total_measurement: 1000 },
    ]);

    expect(map).toEqual({
      1: 5,
      2: 750,
      3: 1000,
    });
  });
});

describe("getIngredientStatus", () => {
  it("returns red when ingredient is missing or zero", () => {
    const ing = { product_id: 1, measurement: "g", quantity: 2, quantity_measurement: 100 };

    expect(getIngredientStatus(ing, {})).toEqual({
      status: "red",
      have: 0,
      required: 200,
    });
    expect(getIngredientStatus(ing, { 1: 0 })).toEqual({
      status: "red",
      have: 0,
      required: 200,
    });
  });

  it("returns yellow when available amount is below required", () => {
    const ing = { product_id: 1, measurement: "ml", quantity: 1, quantity_measurement: 300 };

    expect(getIngredientStatus(ing, { 1: 150 })).toEqual({
      status: "yellow",
      have: 150,
      required: 300,
    });
  });

  it("returns green when available amount meets or exceeds required and scales with portion", () => {
    const pcsIng = { product_id: 1, measurement: "pcs", quantity: 2, quantity_measurement: 1 };
    const gramIng = { product_id: 2, measurement: "g", quantity: 1, quantity_measurement: 100 };

    expect(getIngredientStatus(pcsIng, { 1: 3 }, 1.5)).toEqual({
      status: "green",
      have: 3,
      required: 3,
    });
    expect(getIngredientStatus(gramIng, { 2: 150 }, 2)).toEqual({
      status: "yellow",
      have: 150,
      required: 200,
    });
  });
});

describe("evaluateRecipeMatch", () => {
  const sampleRecipe = {
    recipe: {
      id: 10,
      recipes_products: [
        { product_id: 1, measurement: "g", quantity: 1, quantity_measurement: 100 },
        { product_id: 2, measurement: "pcs", quantity: 2, quantity_measurement: 1 },
      ],
    },
    recipe_nutrition: { calories: 500 },
  };

  it("scores with 70/30 weighting for ingredients and calories", () => {
    const full = evaluateRecipeMatch(sampleRecipe, { 1: 100, 2: 2 }, 500);
    expect(full.score).toBe(100);
    expect(full.ingredientsPercent).toBe(100);
    expect(full.caloriesPercent).toBe(100);
    expect(full.badgeClass).toBe("badge-green");
    expect(full.badgeText).toBe("Masz 2 z 2 składników");
    expect(full.scoreClass).toBe("badge-green");

    const ingredientsOnly = evaluateRecipeMatch(
      { ...sampleRecipe, recipe_nutrition: { calories: 1000 } },
      { 1: 100, 2: 2 },
      500,
    );
    expect(ingredientsOnly.score).toBe(70);
    expect(ingredientsOnly.scoreClass).toBe("badge-blue");

    const caloriesOnly = evaluateRecipeMatch(sampleRecipe, {}, 500);
    expect(caloriesOnly.score).toBe(30);
    expect(caloriesOnly.badgeClass).toBe("badge-neutral");
    expect(caloriesOnly.badgeText).toBe("Masz 0 z 2 składników");
    expect(caloriesOnly.scoreClass).toBe("badge-yellow");
  });

  it("counts full, partial, and missing ingredients and handles empty recipes", () => {
    const threeIngRecipe = {
      recipe: {
        recipes_products: [
          { product_id: 1, measurement: "g", quantity: 1, quantity_measurement: 100 },
          { product_id: 2, measurement: "g", quantity: 1, quantity_measurement: 100 },
          { product_id: 3, measurement: "pcs", quantity: 1, quantity_measurement: 1 },
        ],
      },
      recipe_nutrition: { calories: 500 },
    };

    const partial = evaluateRecipeMatch(threeIngRecipe, { 1: 120, 2: 40 }, 500);
    expect(partial.fullCount).toBe(1);
    expect(partial.partialCount).toBe(1);
    expect(partial.missingCount).toBe(1);
    expect(partial.ownedCount).toBe(2);
    expect(partial.badgeClass).toBe("badge-yellow");
    expect(partial.badgeText).toBe("1/3 w pełni · 1 za mało");

    const empty = evaluateRecipeMatch(
      { recipe: { recipes_products: [] }, recipe_nutrition: { calories: 0 } },
      {},
      500,
    );
    expect(empty.totalCount).toBe(0);
    expect(empty.score).toBe(0);
    expect(empty.badgeClass).toBe("badge-neutral");
    expect(empty.badgeText).toBe("Brak składników");
    expect(empty.scoreClass).toBe("badge-neutral");
  });

  it("scales ingredient requirements and calories by portion", () => {
    const recipe = {
      recipe: {
        recipes_products: [
          { product_id: 1, measurement: "g", quantity: 1, quantity_measurement: 100 },
        ],
      },
      recipe_nutrition: { calories: 200 },
    };

    const single = evaluateRecipeMatch(recipe, { 1: 150 }, 400, 1);
    expect(single.fullCount).toBe(1);
    expect(single.partialCount).toBe(0);
    expect(single.caloriesPercent).toBe(50);
    expect(single.score).toBe(85);

    const doubled = evaluateRecipeMatch(recipe, { 1: 150 }, 400, 2);
    expect(doubled.fullCount).toBe(0);
    expect(doubled.partialCount).toBe(1);
    expect(doubled.caloriesPercent).toBe(100);
    expect(doubled.score).toBe(100);
    expect(doubled.badgeText).toBe("0/1 w pełni · 1 za mało");
  });
});
