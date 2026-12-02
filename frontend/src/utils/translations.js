import pl from "../translations/pl.json";

const lowerProductMap = Object.entries(pl).reduce((acc, [key, value]) => {
  if (typeof value === "string") {
    acc[key.toLowerCase()] = value;
  }
  return acc;
}, {});

export function translateProduct(rawName) {
  if (!rawName) return "";
  if (typeof pl[rawName] === "string") return pl[rawName];
  const lower = rawName.toLowerCase().trim();
  if (lowerProductMap[lower]) return lowerProductMap[lower];
  const normalized = lower.replace(/\s+/g, "_");
  if (lowerProductMap[normalized]) return lowerProductMap[normalized];
  const readable = rawName.replace(/_/g, " ");
  return readable.charAt(0).toUpperCase() + readable.slice(1);
}

export function translateGoalType(code) {
  return pl.goal_type?.[code] || code || "—";
}

export function translateActivityLevel(code, short = false) {
  if (short) {
    return pl.activity_level_short?.[code] || pl.activity_level?.[code] || code || "—";
  }
  return pl.activity_level?.[code] || code || "—";
}

export function translateGender(code) {
  return pl.gender?.[code] || code || "—";
}

export function translateDifficulty(code) {
  return pl.difficulty?.[code] || code || "—";
}

export function translateUnit(code) {
  return pl.units?.[code] || code || "";
}

export function translateMeasurementType(code) {
  return pl.measurement_type?.[code] || code || "";
}

export function translateWarning(code) {
  return pl.warnings?.[code] || "Propozycja została dostosowana do bezpiecznych parametrów.";
}

export function getUnitForMeasurementType(measurementType) {
  if (measurementType === "countable") return "pcs";
  if (measurementType === "volume") return "ml";
  return "g";
}

export function formatNumber(value, maxDecimals = 1) {
  const num = Number(value);
  if (!Number.isFinite(num)) return "0";
  return new Intl.NumberFormat("pl-PL", {
    maximumFractionDigits: maxDecimals,
  }).format(num);
}

export function formatFridgeAmount(item) {
  if (!item) return "";
  if (item.measurement === "pcs") {
    return `${formatNumber(item.quantity, 2)} ${translateUnit("pcs")}`;
  }
  const unit = translateUnit(item.measurement);
  const total = `${formatNumber(item.total_measurement, 1)} ${unit}`;
  const fullPackages = Math.floor(item.quantity);
  const remainder = Number(
    (item.total_measurement - fullPackages * item.quantity_measurement).toFixed(1),
  );

  if (item.quantity_measurement > 0 && fullPackages >= 1) {
    const pkgWord =
      fullPackages === 1 ? "pełne opak." : fullPackages < 5 ? "pełne opak." : "pełnych opak.";
    if (remainder > 0.5) {
      return `${total} (${fullPackages} ${pkgWord} + ${formatNumber(remainder, 0)} ${unit})`;
    }
    return `${total} (${fullPackages} × ${formatNumber(item.quantity_measurement, 0)} ${unit})`;
  }
  return total;
}

export function formatRecipeIngredientAmount(ingredient, portion = 1) {
  if (!ingredient) return "";
  if (ingredient.measurement === "pcs") {
    const qty = ingredient.quantity * portion;
    return `${formatNumber(qty, 2)} ${translateUnit("pcs")}`;
  }
  const total = ingredient.quantity * ingredient.quantity_measurement * portion;
  return `${formatNumber(total, 1)} ${translateUnit(ingredient.measurement)}`;
}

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

export function getBarColor(eaten, goal) {
  if (!goal || goal <= 0) return "grey";
  const ratio = eaten / goal;
  if (ratio < 0.8) return "blue";
  if (ratio <= 1.05) return "green";
  if (ratio <= 1.2) return "yellow";
  return "red";
}

export function getUtcToday() {
  const now = new Date();
  const y = now.getUTCFullYear();
  const m = String(now.getUTCMonth() + 1).padStart(2, "0");
  const d = String(now.getUTCDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

export function shiftIsoDate(dateStr, deltaDays) {
  const [y, m, d] = dateStr.split("-").map(Number);
  const dt = new Date(Date.UTC(y, m - 1, d + deltaDays));
  const yy = dt.getUTCFullYear();
  const mm = String(dt.getUTCMonth() + 1).padStart(2, "0");
  const dd = String(dt.getUTCDate()).padStart(2, "0");
  return `${yy}-${mm}-${dd}`;
}

export function formatDatePl(dateStr) {
  if (!dateStr) return "—";
  const clean = String(dateStr).slice(0, 10);
  const [y, m, d] = clean.split("-").map(Number);
  if (!y || !m || !d) return dateStr;
  const dt = new Date(Date.UTC(y, m - 1, d));
  return new Intl.DateTimeFormat("pl-PL", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  }).format(dt);
}

export function formatShortDatePl(dateStr) {
  if (!dateStr) return "";
  const clean = String(dateStr).slice(0, 10);
  const [y, m, d] = clean.split("-").map(Number);
  if (!y || !m || !d) return dateStr;
  const dt = new Date(Date.UTC(y, m - 1, d));
  return new Intl.DateTimeFormat("pl-PL", {
    day: "2-digit",
    month: "2-digit",
    timeZone: "UTC",
  }).format(dt);
}

export function formatTimeFromIso(isoStr) {
  if (!isoStr) return "";
  const dt = new Date(isoStr);
  if (Number.isNaN(dt.getTime())) return "";
  return dt.toLocaleTimeString("pl-PL", {
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function calculateAgeUtc(birthDateStr) {
  if (!birthDateStr) return null;
  const [y, m, d] = birthDateStr.split("-").map(Number);
  if (!y || !m || !d) return null;
  const now = new Date();
  const todayY = now.getUTCFullYear();
  const todayM = now.getUTCMonth() + 1;
  const todayD = now.getUTCDate();
  let age = todayY - y;
  if (todayM < m || (todayM === m && todayD < d)) {
    age -= 1;
  }
  return age;
}
