import { expect, type Page } from "@playwright/test";
import path from "node:path";

// Synthetic, seeded demo data with Arabic headers (backend/demo/generate_demo_sales.py). Not real business data.
export const SAMPLE_CSV = path.resolve(__dirname, "../../backend/demo/demo_sales_synthetic.csv");
export const ORDERS_CSV = path.resolve(__dirname, "../../backend/demo/demo_orders_synthetic.csv");
export const BASE_URL = process.env.E2E_BASE_URL ?? "http://127.0.0.1:3000";
export const PASSWORD = "e2e-pass-12345";

export function uniqueEmail(tag: string) {
  return `e2e-${tag}-${Date.now()}-${Math.floor(Math.random() * 1e6)}@example.com`;
}

/** Registers a fresh account in English and lands on the dashboard. */
export async function register(page: Page, tag: string, name = "Test User") {
  const email = uniqueEmail(tag);
  await page.context().addCookies([{ name: "qubico_locale", value: "en", url: BASE_URL }]);
  await page.goto("/register");
  await page.getByLabel(/Full name/).fill(name);
  await page.getByLabel(/Email/).fill(email);
  await page.getByLabel(/^Password/).fill(PASSWORD);
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page).toHaveURL(/\/dashboard/);
  return email;
}

/** App alerts, excluding Next.js's own (empty) route announcer. */
export const appAlert = (page: Page) => page.locator('[role="alert"]:not(#__next-route-announcer__)');
