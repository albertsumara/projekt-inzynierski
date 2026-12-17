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
