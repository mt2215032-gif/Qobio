import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { ar } from "@/lib/i18n/ar";
import { hasKey, pick, translate } from "@/lib/i18n/core";
import { en } from "@/lib/i18n/en";

const placeholders = (s: string) => [...s.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort();

function walk(dir: string, out: string[] = []): string[] {
  for (const name of readdirSync(dir)) {
    const p = join(dir, name);
    if (statSync(p).isDirectory()) {
      if (name !== "__pycache__") walk(p, out);
    } else if (/\.(py|tsx?)$/.test(name)) out.push(p);
  }
  return out;
}

describe("dictionaries", () => {
  it("Arabic has exactly the English keys, none empty", () => {
    expect(Object.keys(ar).sort()).toEqual(Object.keys(en).sort());
    for (const [k, v] of Object.entries(ar)) expect(v.trim(), k).not.toBe("");
  });

  it("placeholders match between languages", () => {
    for (const key of Object.keys(en) as (keyof typeof en)[]) {
      expect(placeholders(ar[key]), key).toEqual(placeholders(en[key]));
    }
  });

  it("every backend error code has a message (or is a *_not_found code)", () => {
    const backend = join(__dirname, "../../../backend/app");
    const codes = new Set<string>();
    for (const file of walk(backend)) for (const m of readFileSync(file, "utf8").matchAll(/code="([a-z_]+)"/g)) codes.add(m[1]);
    expect(codes.size).toBeGreaterThan(10);
    const missing = [...codes].filter((c) => !hasKey(`error.${c}`) && !c.endsWith("_not_found"));
    expect(missing).toEqual([]);
  });

  it("every translation key used in source exists", () => {
    const src = join(__dirname, "..");
    const used = new Set<string>();
    for (const file of walk(src)) {
      if (file.includes("/test/") || file.includes("/i18n/")) continue;
      for (const m of readFileSync(file, "utf8").matchAll(/\bt\("([a-z_]+\.[a-z0-9_]+)"/g)) used.add(m[1]);
    }
    expect(used.size).toBeGreaterThan(100);
    expect([...used].filter((k) => !hasKey(k))).toEqual([]);
  });
});

describe("translate / pick", () => {
  it("fills variables and leaves unknown ones visible", () => {
    expect(translate("en", "biz.rows_cols", { rows: 5, cols: 2 })).toBe("5 rows · 2 columns");
    expect(translate("en", "biz.rows_cols", { rows: 5 })).toBe("5 rows · {cols} columns");
  });
  it("picks the locale field and falls back to English", () => {
    expect(pick({ title_en: "Analyst", title_ar: "محلل" }, "title", "ar")).toBe("محلل");
    expect(pick({ title_en: "Analyst" }, "title", "ar")).toBe("Analyst");
    expect(pick({}, "title", "en")).toBe("");
  });
});
