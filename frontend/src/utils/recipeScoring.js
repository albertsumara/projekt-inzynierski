export function buildFridgeAmountMap(fridgeItems) {
  const map = {};
  for (const item of fridgeItems || []) {
    const amount = item.measurement === "pcs" ? item.quantity : item.total_measurement;
    map[item.product_id] = (map[item.product_id] ?? 0) + amount;
  }
  return map;
}

export function getIngredientStatus(ingredient, fridgeMap, portion = 1) {
  const required =
    (ingredient.measurement === "pcs"
      ? ingredient.quantity
      : ingredient.quantity * ingredient.quantity_measurement) * portion;
  const have = fridgeMap[ingredient.product_id] ?? 0;
  if (have <= 0) return { status: "red", have: 0, required };
  return {
    status: have >= required ? "green" : "yellow",
    have,
    required,
  };
}

export function evaluateRecipeMatch(
  recipeItem,
  fridgeMap = {},
  targetMealKcal = 500,
  portion = 1,
) {
  const recipe = recipeItem?.recipe || recipeItem;
  const ingredients = recipe?.recipes_products || [];
  const totalCount = ingredients.length;

  let fullCount = 0;
  let partialCount = 0;
  let missingCount = 0;

  for (const ing of ingredients) {
    const check = getIngredientStatus(ing, fridgeMap, portion);
    if (check.status === "green") {
      fullCount += 1;
    } else if (check.status === "yellow") {
      partialCount += 1;
    } else {
      missingCount += 1;
    }
  }

  const ownedCount = fullCount + partialCount;
  const sSkl = totalCount > 0 ? ownedCount / totalCount : 0;

  const recipeKcal = Number(recipeItem?.recipe_nutrition?.calories || 0) * portion;
  const safeTarget = Number(targetMealKcal) > 0 ? Number(targetMealKcal) : 500;
  const sKcal = Math.max(
    0,
    1 - Math.abs(recipeKcal - safeTarget) / Math.max(safeTarget, 300),
  );

  const score = Math.round((0.7 * sSkl + 0.3 * sKcal) * 100);
  const ingredientsPercent = Math.round(sSkl * 100);
  const caloriesPercent = Math.round(sKcal * 100);

  let badgeClass = "badge-neutral";
  let badgeText =
    totalCount === 0
      ? "Brak składników"
      : `Masz 0 z ${totalCount} składników`;

  if (totalCount > 0) {
    if (fullCount === totalCount) {
      badgeClass = "badge-green";
      badgeText = `Masz ${fullCount} z ${totalCount} składników`;
    } else if (partialCount > 0) {
      badgeClass = "badge-yellow";
      badgeText = `${fullCount}/${totalCount} w pełni · ${partialCount} za mało`;
    } else if (fullCount > 0) {
      badgeClass = "badge-yellow";
      badgeText = `Masz ${fullCount} z ${totalCount} składników`;
    }
  }

  const scoreClass =
    score >= 80
      ? "badge-green"
      : score >= 55
        ? "badge-blue"
        : score > 0
          ? "badge-yellow"
          : "badge-neutral";

  return {
    totalCount,
    ownedCount,
    fullCount,
    partialCount,
    missingCount,
    sSkl,
    sKcal,
    ingredientsPercent,
    caloriesPercent,
    score,
    badgeClass,
    badgeText,
    scoreClass,
  };
}
