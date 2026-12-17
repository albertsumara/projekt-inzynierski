import { afterEach, describe, expect, it, vi } from "vitest";
import { calculateAgeUtc, formatDatePl, shiftIsoDate } from "./dates";

describe("shiftIsoDate", () => {
  it("shifts dates forward and backward across month, year, and leap-year boundaries", () => {
    expect(shiftIsoDate("2026-05-10", 0)).toBe("2026-05-10");
    expect(shiftIsoDate("2025-12-30", 5)).toBe("2026-01-04");
    expect(shiftIsoDate("2026-01-02", -3)).toBe("2025-12-30");
    expect(shiftIsoDate("2024-02-28", 1)).toBe("2024-02-29");
    expect(shiftIsoDate("2024-02-28", 2)).toBe("2024-03-01");
  });
});

describe("calculateAgeUtc", () => {
  afterEach(() => {
    vi.useRealTimers();
  });

  it("returns null for empty or invalid birth date", () => {
    expect(calculateAgeUtc("")).toBeNull();
    expect(calculateAgeUtc(null)).toBeNull();
    expect(calculateAgeUtc("invalid")).toBeNull();
  });

  it("calculates age using UTC date before, on, and after birthday", () => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date("2026-06-15T00:30:00Z"));

    expect(calculateAgeUtc("2000-06-14")).toBe(26);
    expect(calculateAgeUtc("2000-06-15")).toBe(26);
    expect(calculateAgeUtc("2000-06-16")).toBe(25);
    expect(calculateAgeUtc("2000-12-01")).toBe(25);
  });
});

describe("formatDatePl", () => {
  it("handles empty and invalid inputs", () => {
    expect(formatDatePl("")).toBe("—");
    expect(formatDatePl(null)).toBe("—");
    expect(formatDatePl("not-a-date")).toBe("not-a-date");
  });

  it("formats ISO dates and timestamps in Polish short-month format", () => {
    expect(formatDatePl("2026-01-05")).toBe("5 sty 2026");
    expect(formatDatePl("2026-01-05T23:45:00Z")).toBe("5 sty 2026");
  });
});
