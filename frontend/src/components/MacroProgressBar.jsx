import { formatNumber, getBarColor } from "../utils/translations";

const STATUS_LABEL = {
  blue: "Poniżej celu",
  green: "W normie",
  yellow: "Lekko ponad cel",
  red: "Przekroczono cel",
  grey: "Brak celu",
};

const BADGE_CLASS = {
  blue: "badge-blue",
  green: "badge-green",
  yellow: "badge-yellow",
  red: "badge-red",
  grey: "badge-neutral",
};

export default function MacroProgressBar({
  label,
  eaten = 0,
  goal = null,
  unit = "g",
  large = false,
}) {
  const safeEaten = Number(eaten) || 0;
  const hasGoal = goal !== null && goal !== undefined && Number(goal) > 0;
  const safeGoal = hasGoal ? Number(goal) : 0;
  const color = getBarColor(safeEaten, safeGoal);
  const percent = hasGoal ? Math.round((safeEaten / safeGoal) * 100) : 0;
  const widthPercent = hasGoal ? Math.min(100, Math.max(0, percent)) : 0;
  const diff = hasGoal ? safeGoal - safeEaten : 0;
  const decimals = unit === "kcal" ? 0 : 1;

  return (
    <div className="progress-item">
      <div className="progress-header">
        <span className="progress-label">{label}</span>
        {hasGoal ? (
          <span className={`badge progress-badge ${BADGE_CLASS[color]}`}>
            {percent}% · {STATUS_LABEL[color]}
          </span>
        ) : (
          <span className="badge progress-badge badge-neutral">Brak celu</span>
        )}
      </div>

      <div className="progress-values">
        <strong>{formatNumber(safeEaten, decimals)}</strong>
        {hasGoal ? (
          <span className="muted">
            {" "}
            / {formatNumber(safeGoal, 0)} {unit}
          </span>
        ) : (
          <span className="muted"> {unit}</span>
        )}
      </div>

      <div className={`progress-track${large ? " lg" : ""}`}>
        <div
          className={`progress-fill ${color}`}
          style={{ width: `${widthPercent}%` }}
        />
      </div>

      <div className="small muted progress-footer">
        {hasGoal
          ? diff >= 0
            ? `Pozostało: ${formatNumber(diff, decimals)} ${unit}`
            : `Przekroczono o: ${formatNumber(Math.abs(diff), decimals)} ${unit}`
          : "Ustaw cel, aby śledzić limit"}
      </div>
    </div>
  );
}
