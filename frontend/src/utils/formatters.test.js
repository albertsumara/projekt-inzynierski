import { describe, expect, it } from "vitest";
import { formatFridgeAmount, getBarColor } from "./formatters";

describe("getBarColor", () => {
  it("returns grey when goal is missing or non-positive", () => {
    expect(getBarColor(500, null)).toBe("grey");
    expect(getBarColor(500, 0)).toBe("grey");
    expect(getBarColor(500, -100)).toBe("grey");
  });

  it("returns color matching goal ratio thresholds", () => {
    expect(getBarColor(1599, 2000)).toBe("blue");
    expect(getBarColor(1600, 2000)).toBe("green");
    expect(getBarColor(2000, 2000)).toBe("green");
    expect(getBarColor(2100, 2000)).toBe("green");
    expect(getBarColor(2101, 2000)).toBe("yellow");
    expect(getBarColor(2400, 2000)).toBe("yellow");
    expect(getBarColor(2401, 2000)).toBe("red");
  });
});

describe("formatFridgeAmount", () => {
  it("returns empty string for missing item", () => {
    expect(formatFridgeAmount(null)).toBe("");
    expect(formatFridgeAmount(undefined)).toBe("");
  });

  it("formats countable items in pieces", () => {
    expect(formatFridgeAmount({ measurement: "pcs", quantity: 3 })).toBe("3 szt.");
    expect(formatFridgeAmount({ measurement: "pcs", quantity: 1.5 })).toBe("1,5 szt.");
  });

  it("formats weight and volume items with full packages and remainder", () => {
    expect(
      formatFridgeAmount({
        measurement: "ml",
        quantity: 2,
        quantity_measurement: 500,
        total_measurement: 1000,
      }),
    ).toBe("1000 ml (2 × 500 ml)");

    expect(
      formatFridgeAmount({
        measurement: "g",
        quantity: 1.5,
        quantity_measurement: 500,
        total_measurement: 750,
      }),
    ).toBe("750 g (1 pełne opak. + 250 g)");

    expect(
      formatFridgeAmount({
        measurement: "g",
        quantity: 5.5,
        quantity_measurement: 200,
        total_measurement: 1100,
      }),
    ).toBe("1100 g (5 pełnych opak. + 100 g)");

    expect(
      formatFridgeAmount({
        measurement: "g",
        quantity: 2,
        quantity_measurement: 500,
        total_measurement: 1000.4,
      }),
    ).toBe("1000,4 g (2 × 500 g)");

    expect(
      formatFridgeAmount({
        measurement: "g",
        quantity: 0.4,
        quantity_measurement: 500,
        total_measurement: 200,
      }),
    ).toBe("200 g");
  });
});
