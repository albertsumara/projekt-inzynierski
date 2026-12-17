import { useState } from "react";
import { formatDatePl, formatShortDatePl } from "../utils/dates";
import { formatNumber } from "../utils/formatters";
import { translateGoalType } from "../utils/translations";

export default function WeightChart({ weights = [], goals = [] }) {
  const [hoveredIdx, setHoveredIdx] = useState(null);

  if (!weights || weights.length === 0) {
    return (
      <div className="empty-state">
        <span className="empty-state-icon" aria-hidden="true">
          📈
        </span>
        <div>Brak zapisanych pomiarów wagi do wyświetlenia na wykresie.</div>
        <div className="small muted">
          Dodaj dzisiejsze ważenie powyżej lub ustaw cel, aby rozpocząć śledzenie postępów.
        </div>
      </div>
    );
  }

  const sorted = [...weights].sort((a, b) => a.date.localeCompare(b.date));
  const activeGoal = goals.find((g) => g.valid_to === null) || null;
  const targetWeight = activeGoal?.target_weight_kg ?? null;

  const allValues = sorted.map((w) => Number(w.weight_kg));
  if (targetWeight !== null) {
    allValues.push(Number(targetWeight));
  }

  const rawMin = Math.min(...allValues);
  const rawMax = Math.max(...allValues);
  const paddingVal = Math.max(1, (rawMax - rawMin) * 0.2);
  const minY = Math.floor((rawMin - paddingVal) * 2) / 2;
  const maxY = Math.ceil((rawMax + paddingVal) * 2) / 2;
  const ySpan = Math.max(1, maxY - minY);

  const width = 760;
  const height = 270;
  const padLeft = 56;
  const padRight = 24;
  const padTop = 24;
  const padBottom = 42;
  const plotW = width - padLeft - padRight;
  const plotH = height - padTop - padBottom;

  const getX = (index) => {
    if (sorted.length === 1) return padLeft + plotW / 2;
    return padLeft + (index / (sorted.length - 1)) * plotW;
  };

  const getY = (val) => {
    const ratio = (val - minY) / ySpan;
    return padTop + plotH - ratio * plotH;
  };

  const points = sorted.map((w, idx) => ({
    ...w,
    x: getX(idx),
    y: getY(Number(w.weight_kg)),
  }));

  const polylinePoints = points.map((p) => `${p.x},${p.y}`).join(" ");
  const areaPoints =
    points.length > 1
      ? `${points[0].x},${padTop + plotH} ${polylinePoints} ${points[points.length - 1].x},${padTop + plotH}`
      : null;

  const gridTicks = 4;
  const yTicks = Array.from({ length: gridTicks + 1 }, (_, i) => {
    const val = minY + (ySpan * i) / gridTicks;
    return { val, y: getY(val) };
  });

  const goalDates = new Map();
  for (const g of goals) {
    const dayKey = String(g.valid_from || "").slice(0, 10);
    if (dayKey) {
      goalDates.set(dayKey, g);
    }
  }

  const labelStep = Math.max(1, Math.ceil(points.length / 7));

  const hovered = hoveredIdx !== null ? points[hoveredIdx] : null;

  return (
    <div className="stack-sm">
      <div style={{ position: "relative" }}>
        <svg
          viewBox={`0 0 ${width} ${height}`}
          className="svg-chart"
          role="img"
          aria-label="Wykres historii wagi"
        >
          <defs>
            <linearGradient id="weightAreaGrad" x1="0" x2="0" y1="0" y2="1">
              <stop offset="0%" stopColor="#16a34a" stopOpacity="0.22" />
              <stop offset="100%" stopColor="#16a34a" stopOpacity="0.01" />
            </linearGradient>
          </defs>

          {yTicks.map((tick, i) => (
            <g key={i}>
              <line
                x1={padLeft}
                y1={tick.y}
                x2={width - padRight}
                y2={tick.y}
                stroke="#e2e8f0"
                strokeDasharray="4 4"
              />
              <text
                x={padLeft - 10}
                y={tick.y + 4}
                textAnchor="end"
                fontSize="11.5"
                fill="#64748b"
              >
                {formatNumber(tick.val, 1)} kg
              </text>
            </g>
          ))}

          {targetWeight !== null && (
            <g>
              <line
                x1={padLeft}
                y1={getY(targetWeight)}
                x2={width - padRight}
                y2={getY(targetWeight)}
                stroke="#d97706"
                strokeWidth="1.75"
                strokeDasharray="6 4"
              />
              <text
                x={width - padRight}
                y={getY(targetWeight) - 6}
                textAnchor="end"
                fontSize="11"
                fontWeight="600"
                fill="#b45309"
              >
                Cel: {formatNumber(targetWeight, 1)} kg
              </text>
            </g>
          )}

          {areaPoints && <polygon points={areaPoints} fill="url(#weightAreaGrad)" />}

          {points.length > 1 && (
            <polyline
              fill="none"
              stroke="#15803d"
              strokeWidth="2.8"
              strokeLinejoin="round"
              strokeLinecap="round"
              points={polylinePoints}
            />
          )}

          {points.map((pt, idx) => {
            const goalStarted = goalDates.get(pt.date);
            const isHovered = hoveredIdx === idx;
            return (
              <g key={pt.id}>
                {goalStarted && (
                  <line
                    x1={pt.x}
                    y1={padTop}
                    x2={pt.x}
                    y2={padTop + plotH}
                    stroke="#2563eb"
                    strokeOpacity="0.35"
                    strokeDasharray="3 3"
                  />
                )}
                <circle
                  cx={pt.x}
                  cy={pt.y}
                  r={isHovered ? 7 : goalStarted ? 5.5 : 4.5}
                  fill={goalStarted ? "#2563eb" : "#15803d"}
                  stroke="#ffffff"
                  strokeWidth="2"
                  style={{ cursor: "pointer" }}
                  onMouseEnter={() => setHoveredIdx(idx)}
                  onMouseLeave={() => setHoveredIdx(null)}
                />
                {(idx % labelStep === 0 || idx === points.length - 1) && (
                  <text
                    x={pt.x}
                    y={height - 14}
                    textAnchor="middle"
                    fontSize="11"
                    fill="#64748b"
                  >
                    {formatShortDatePl(pt.date)}
                  </text>
                )}
              </g>
            );
          })}
        </svg>
      </div>

      <div className="row-between small muted">
        <div className="row" style={{ gap: 16 }}>
          <span className="row" style={{ gap: 6 }}>
            <span className="status-dot green" />
            Pomiar wagi
          </span>
          {goals.length > 0 && (
            <span className="row" style={{ gap: 6 }}>
              <span
                className="status-dot"
                style={{ background: "var(--blue)" }}
              />
              Zmiana celu
            </span>
          )}
          {targetWeight !== null && (
            <span className="row" style={{ gap: 6 }}>
              <span
                style={{
                  width: 14,
                  borderTop: "2px dashed #d97706",
                  display: "inline-block",
                }}
              />
              Waga docelowa ({formatNumber(targetWeight, 1)} kg)
            </span>
          )}
        </div>

        {hovered && (
          <div style={{ fontWeight: 600, color: "var(--text)" }}>
            {formatDatePl(hovered.date)}: {formatNumber(hovered.weight_kg, 2)} kg
            {goalDates.get(hovered.date)
              ? ` · Nowy cel: ${translateGoalType(goalDates.get(hovered.date).goal_type)}`
              : ""}
          </div>
        )}
      </div>
    </div>
  );
}
