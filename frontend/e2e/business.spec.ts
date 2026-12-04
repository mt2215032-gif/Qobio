import { expect, test } from "@playwright/test";
import { appAlert, register, SAMPLE_CSV } from "./helpers";

test("upload → analysis → forecast → what-if with computed figures", async ({ page }) => {
  await register(page, "biz");
  await page.goto("/business");
  await page.getByLabel(/Workspace name/).fill("E2E Shop");
  await page.getByRole("button", { name: "Create workspace" }).click();
  await expect(page).toHaveURL(/\/business\/[0-9a-f-]{36}/);
  const ws = page.url().split("?")[0];

  await page.locator('input[type="file"]').setInputFiles(SAMPLE_CSV);
  await expect(page.getByText(/13,355 rows ready/)).toBeVisible();

  await page.goto(`${ws}?tab=analysis`);
  await page.getByRole("button", { name: "Run analysis" }).click();
  // Totals of the seeded demo file as computed by the backend (2 rows have unreadable values and are excluded).
  await expect(page.getByText("8,696,411 EGP").first()).toBeVisible();
  await expect(page.getByText("13,352", { exact: true })).toBeVisible();
  await expect(page.getByText(/2 row\(s\) excluded/)).toBeVisible();
  // The file has slow movers, stock-out risks and products sold below cost, so recommendations appear.
  await expect(page.getByRole("button", { name: "Accept" }).first()).toBeVisible();
  await page.getByRole("button", { name: "Accept" }).first().click();
  await expect(page.getByText("Accepted").first()).toBeVisible();
  await expect(page.getByText("Net profit can't be calculated")).toBeVisible();
  await page.getByRole("button", { name: "Show as table" }).first().click();
  await expect(page.getByRole("table").first()).toContainText("2026-11");

  await page.goto(`${ws}?tab=forecast`);
  await page.getByRole("button", { name: "Run forecast" }).click();
  await expect(page.getByText(/Backtest on the last \d+ periods/)).toBeVisible();
  await expect(page.getByText("(chosen)")).toBeVisible();

  await page.goto(`${ws}?tab=scenarios`);
  await page.getByLabel("Price change %").fill("10");
  await page.getByRole("button", { name: "Calculate" }).click();
  await expect(page.getByText(/not a prediction/).last()).toBeVisible();
  await expect(page.getByRole("cell", { name: "Gross profit" })).toBeVisible();
});

test("rejects a file that is not CSV or XLSX", async ({ page }) => {
  await register(page, "upl");
  await page.goto("/business");
  await page.getByLabel(/Workspace name/).fill("Bad Files");
  await page.getByRole("button", { name: "Create workspace" }).click();
  await expect(page).toHaveURL(/\/business\/[0-9a-f-]{36}/);
  await page.locator('input[type="file"]').setInputFiles({ name: "notes.txt", mimeType: "text/plain", buffer: Buffer.from("hello") });
  await expect(appAlert(page)).toContainText("Only .csv and .xlsx");
});

test("another user cannot open my workspace", async ({ page, browser }) => {
  await register(page, "owner");
  await page.goto("/business");
  await page.getByLabel(/Workspace name/).fill("Private Shop");
  await page.getByRole("button", { name: "Create workspace" }).click();
  await expect(page).toHaveURL(/\/business\/[0-9a-f-]{36}/);
  const url = page.url();

  const other = await browser.newContext();
  const page2 = await other.newPage();
  await register(page2, "intruder");
  await page2.goto(url);
  await expect(appAlert(page2)).toContainText(/doesn't exist|access/);
  await expect(page2.getByText("Private Shop")).toHaveCount(0);
  await other.close();
});
