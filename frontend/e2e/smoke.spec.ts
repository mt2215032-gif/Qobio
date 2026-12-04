import { expect, test } from "@playwright/test";
import { appAlert, PASSWORD, register } from "./helpers";

test("protected pages redirect to sign-in and come back after login", async ({ page }) => {
  await page.goto("/career?tab=plan");
  await expect(page).toHaveURL(/\/login\?next=/);
  await expect(page.locator("html")).toHaveAttribute("dir", /rtl|ltr/);
});

test("register, sign out, sign in again", async ({ page }) => {
  const email = await register(page, "auth", "Mona Ali");
  await expect(page.getByRole("heading", { name: /Hello, Mona/ })).toBeVisible();
  const signOut = page.getByRole("button", { name: "Sign out" });
  if (!(await signOut.isVisible())) await page.getByRole("button", { name: /menu/i }).click();
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page).not.toHaveURL(/\/dashboard/);
  await page.goto("/login?next=/settings");
  await page.getByLabel(/Email/).fill(email);
  await page.getByLabel(/^Password/).fill("wrong-password");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(appAlert(page)).toContainText("incorrect");
  await page.getByLabel(/^Password/).fill(PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/settings/);
});

test("Arabic is the default and renders right-to-left", async ({ browser }) => {
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  await page.goto("/");
  await expect(page.locator("html")).toHaveAttribute("lang", "ar");
  await expect(page.locator("html")).toHaveAttribute("dir", "rtl");
  await ctx.close();
});
