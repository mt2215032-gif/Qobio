import { expect, test } from "@playwright/test";
import { register, ORDERS_CSV, SAMPLE_CSV } from "./helpers";

async function workspaceWith(page: import("@playwright/test").Page, file: string, rows: RegExp) {
  await page.goto("/business");
  await page.getByLabel(/Workspace name/).fill("E2E Orders");
  await page.getByRole("button", { name: "Create workspace" }).click();
  await expect(page).toHaveURL(/\/business\/[0-9a-f-]{36}/);
  const ws = page.url().split("?")[0];
  await page.locator('input[type="file"]').setInputFiles(file);
  await expect(page.getByText(rows)).toBeVisible();
  return ws;
}

test("customers, products bought together and a solved reorder plan", async ({ page }) => {
  await register(page, "intel");
  const ws = await workspaceWith(page, ORDERS_CSV, /33,928 rows ready/);

  await page.goto(`${ws}?tab=customers`);
  await page.getByRole("button", { name: "Analyse customers" }).click();
  await expect(page.getByRole("table", { name: "Segments" })).toContainText("Champions");
  await expect(page.getByText("The rule does better than picking customers at random")).toBeVisible();

  await page.goto(`${ws}?tab=pairs`);
  await page.getByRole("button", { name: "Find products bought together" }).click();
  const pairs = page.getByRole("table", { name: "Pairs" });
  await expect(pairs).toContainText("شاي 250 جم");
  await expect(pairs).toContainText("Held up");

  await page.goto(`${ws}?tab=reorder`);
  await page.getByLabel(/Budget/).fill("20000");
  await page.getByRole("button", { name: "Build plan" }).click();
  await expect(page.getByText(/the solver proved no better plan exists/)).toBeVisible();
  await expect(page.getByRole("table", { name: "Suggested order" })).toContainText("زيت عباد الشمس 1 لتر");

  await page.getByLabel(/Minimum for every product/).fill("100");
  await page.getByLabel(/Budget/).fill("100");
  await page.getByRole("button", { name: "Build plan" }).click();
  await expect(page.getByText(/The budget can't pay for the minimum you asked for/)).toBeVisible();
});

test("single-line invoices without customers get honest explanations", async ({ page }) => {
  await register(page, "intel2");
  const ws = await workspaceWith(page, SAMPLE_CSV, /13,355 rows ready/);
  await page.goto(`${ws}?tab=customers`);
  await page.getByRole("button", { name: "Analyse customers" }).click();
  await expect(page.getByText(/no column that identifies the customer/)).toBeVisible();
  await page.goto(`${ws}?tab=pairs`);
  await page.getByRole("button", { name: "Find products bought together" }).click();
  await expect(page.getByText(/there are no baskets to compare/)).toBeVisible();
});
