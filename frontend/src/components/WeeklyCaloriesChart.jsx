import { formatShortDatePl } from "../utils/dates";
import { getBarColor } from "../utils/formatters";

export default function WeeklyCaloriesChart({
  days = [],
  selectedDate,
  onSelectDate,
}) {
  if (!days || days.length === 0) return null;

  const maxVal = Math.max(
    1800,
    ...days.map((d) =>
      Math.max(Number(d.eaten?.calories || 0), Number(d.goal?.calories || 0)),
    ),
  );
  const yMax = Math.ceil(maxVal / 250) * 250;

  const width = 680;
  const height = 210;
  const padLeft = 52;
  const padRight = 18;
  const padTop = 20;
  const padBottom = 34;
  const plotW = width - padLeft - padRight;
  const plotH = height - padTop - padBottom;

  const slotW = plotW / days.length;
  const barW = Math.min(44, slotW * 0.56);

  const colorHex = {
    blue: "#3b82f6",
    green: "#16a34a",
    yellow: "#d97706",
    red: "#dc2626",
    grey: "#94a3b8",
  };

  return (
    <svg
      viewBox={`0 0 ${width} ${height}`}
      className="svg-chart"
      role="img"
      aria-label="Wykres spożycia kalorii z ostatnich 7 dni"
    >
      {[0, 0.5, 1].map((frac, idx) => {
        const val = yMax * frac;
        const y = padTop + plotH - frac * plotH;
        return (
          <g key={idx}>
            <line
              x1={padLeft}
              y1={y}
              x2={width - padRight}
              y2={y}
              stroke="#e2e8f0"
              strokeDasharray="4 4"
            />
            <text
              x={padLeft - 8}
              y={y + 4}
              textAnchor="end"
              fontSize="11"
              fill="#64748b"
            >
              {Math.round(val)}
            </text>
          </g>
        );
      })}

      {days.map((day, idx) => {
        const eatenKcal = Number(day.eaten?.calories || 0);
        const goalKcal = day.goal?.calories ? Number(day.goal.calories) : null;
        const barH = Math.max(2, (eatenKcal / yMax) * plotH);
        const xCenter = padLeft + idx * slotW + slotW / 2;
        const xBar = xCenter - barW / 2;
        const yBar = padTop + plotH - barH;
        const barCol = colorHex[getBarColor(eatenKcal, goalKcal)];
        const isSelected = day.date === selectedDate;

        return (
          <g
            key={day.date}
            style={{ cursor: "pointer" }}
            onClick={() => onSelectDate?.(day.date)}
          >
            {isSelected && (
              <rect
                x={xCenter - slotW * 0.44}
                y={padTop - 4}
                width={slotW * 0.88}
                height={plotH + 8}
                rx="8"
                fill="#f0fdf4"
                stroke="#86efac"
              />
            )}

            <rect
              x={xBar}
              y={yBar}
              width={barW}
              height={barH}
              rx="6"
              fill={barCol}
              opacity={isSelected ? 1 : 0.82}
            />

            {goalKcal && (
              <line
                x1={xBar - 4}
                y1={padTop + plotH - (goalKcal / yMax) * plotH}
                x2={xBar + barW + 4}
                y2={padTop + plotH - (goalKcal / yMax) * plotH}
                stroke="#1e293b"
                strokeWidth="2"
                strokeDasharray="3 2"
              />
            )}

            <text
              x={xCenter}
              y={Math.max(padTop + 10, yBar - 5)}
              textAnchor="middle"
              fontSize="10.5"
              fontWeight={isSelected ? "700" : "500"}
              fill="#334155"
            >
              {Math.round(eatenKcal)}
            </text>

            <text
              x={xCenter}
              y={height - 10}
              textAnchor="middle"
              fontSize="11"
              fontWeight={isSelected ? "700" : "400"}
              fill={isSelected ? "#15803d" : "#64748b"}
            >
              {formatShortDatePl(day.date)}
            </text>
          </g>
        );
      })}
    </svg>
  );
}
