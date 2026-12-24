import { test, expect } from "@playwright/test";

test("HackerGPT login and registration screens render cleanly", async ({ page }) => {
  await page.goto("/login");
  await expect(page.getByText("Authorized Security Assessment Console")).toBeVisible();
  await expect(page.getByRole("button", { name: "Sign In" })).toBeVisible();

  await page.getByRole("link", { name: "Create workspace" }).click();
  await expect(page).toHaveURL(/\/register/);
  await expect(page.getByRole("button", { name: "Create Workspace" })).toBeVisible();
});
