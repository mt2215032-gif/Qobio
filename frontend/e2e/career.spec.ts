import { expect, test } from "@playwright/test";
import { register } from "./helpers";

test("target role → self-rated skills → gap → plan", async ({ page }) => {
  await register(page, "career");
  await page.goto("/career?tab=profile");
  const role = page.getByLabel(/Target role/);
  await role.selectOption({ index: 1 });
  await page.getByRole("button", { name: "Save" }).click();
  await expect(page.getByText("Saved")).toBeVisible();

  await page.goto("/career?tab=skills");
  const groups = page.getByRole("radiogroup");
  await expect(groups.first()).toBeVisible();
  // The radios are visually hidden inside their labels, so click the visible label.
  for (let i = 0; i < 3; i++) await groups.nth(i).getByText("Working", { exact: true }).click();
  await page.getByRole("button", { name: "Save skills" }).click();
  await expect(page.getByText("Readiness").first()).toBeVisible();

  await page.goto("/career?tab=plan");
  await page.getByRole("button", { name: "Create plan" }).click();
  await expect(page.getByText(/0 of \d+ steps done/).first()).toBeVisible();
  const firstItem = page.locator("li select").first();
  await firstItem.selectOption("done");
  await expect(page.getByText(/1 of \d+ steps done/).first()).toBeVisible();
});

test("opportunities are only what the user adds, with a source link", async ({ page }) => {
  await register(page, "opps");
  await page.goto("/career?tab=opportunities");
  await expect(page.getByText("Nothing tracked yet.")).toBeVisible();
  await page.getByRole("button", { name: "Add opportunity" }).click();
  await page.getByLabel(/^Title/).fill("Junior Data Analyst");
  await page.getByLabel(/Organisation/).fill("Example Co");
  await page.getByLabel(/Official link/).fill("https://example.com/jobs/1");
  await page.getByRole("button", { name: "Save" }).click();
  await expect(page.getByRole("link", { name: /Junior Data Analyst/ })).toHaveAttribute("href", "https://example.com/jobs/1");
});
