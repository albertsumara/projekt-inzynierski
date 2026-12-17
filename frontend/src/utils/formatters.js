import { translateUnit } from "./translations";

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

export function getBarColor(eaten, goal) {
  if (!goal || goal <= 0) return "grey";
  const ratio = eaten / goal;
  if (ratio < 0.8) return "blue";
  if (ratio <= 1.05) return "green";
  if (ratio <= 1.2) return "yellow";
  return "red";
}
