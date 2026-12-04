import { describe, expect, it } from "vitest";
import { niceTicks } from "@/components/charts";
import { fmtBytes, fmtCompact, fmtMoney, fmtNumber, fmtPct } from "@/lib/format";

const strip = (s: string) => s.replace(/[⁦⁩]/g, "");

describe("number formatting", () => {
  it("uses Latin digits in Arabic and isolates direction", () => {
    const s = fmtNumber(12345, "ar");
    expect(s.startsWith("⁦") && s.endsWith("⁩")).toBe(true);
    expect(strip(s)).toBe("12,345");
    expect(fmtNumber(12345, "en")).toBe("12,345");
  });
  it("handles missing values", () => {
    expect(fmtNumber(null, "en")).toBe("—");
    expect(fmtNumber(Number.NaN, "en")).toBe("—");
    expect(fmtMoney(undefined, "EGP", "en")).toBe("—");
    expect(fmtPct(null, "en")).toBe("—");
  });
  it("formats money with a localized currency label", () => {
    expect(fmtMoney(1500, "EGP", "en")).toBe("1,500 EGP");
    expect(strip(fmtMoney(1500, "EGP", "ar"))).toBe("1,500 ج.م");
  });
  it("signs percentages only when asked, keeping sign before number in Arabic", () => {
    expect(fmtPct(4.53, "en", true)).toBe("+4.5%");
    expect(fmtPct(-2, "en", true)).toBe("-2%");
    expect(fmtPct(4.5, "en")).toBe("4.5%");
    expect(strip(fmtPct(4.5, "ar", true))).toBe("+4.5%");
  });
  it("compacts only large numbers", () => {
    expect(fmtCompact(9999, "en")).toBe("9,999");
    expect(fmtCompact(12900, "en")).toBe("12.9k");
  });
  it("formats file sizes", () => {
    expect(fmtBytes(512, "en")).toBe("512 B");
    expect(fmtBytes(140_000, "en")).toBe("137 KB");
    expect(fmtBytes(3 * 1024 * 1024, "en")).toBe("3 MB");
  });
});

describe("niceTicks", () => {
  it("covers the maximum with round steps", () => {
    const ticks = niceTicks(52_300);
    expect(ticks[0]).toBe(0);
    expect(ticks[ticks.length - 1]).toBeGreaterThanOrEqual(52_300);
    const step = ticks[1] - ticks[0];
    expect([1, 2, 2.5, 5].some((m) => step / 10 ** Math.floor(Math.log10(step)) === m)).toBe(true);
  });
  it("is safe for zero", () => {
    expect(niceTicks(0).length).toBeGreaterThan(0);
  });
});
