import { expect, test } from "@playwright/test";

test("research studio runs an investigation and flags stale models after a parameter change", async ({ page }) => {
  await page.goto("/research");
  await page.getByRole("button", { name: "Run investigation" }).click();
  await expect(page.getByText("Silicon (diamond cubic, Fd-3m) (deformed, unrelaxed)")).toBeVisible({ timeout: 30000 });
  await expect(page.getByText(/Monte Carlo at 1 % ± 0.05 %: 2θ = 28\.\d+°/)).toBeVisible();
  await expect(page.getByText("None. Computed results match the current specimen.")).toBeVisible();
  await page.getByLabel("Isotropic strain (%)").fill("0.5");
  await expect(page.locator("code", { hasText: "crystal-geometry" })).toBeVisible();
  await expect(page.locator("li", { hasText: "kinematic-powder-v1" })).toContainText("strain_percent");
  await page.getByLabel("Temperature (K)").fill("400");
  await expect(page.locator("li", { hasText: "defect-thermodynamics" })).toContainText("not yet implemented");
  await expect(page.getByRole("link", { name: "Export Markdown report" })).toHaveAttribute("download", "SPEC-001-report.md");
  await page.getByRole("switch", { name: /theme/i }).click();
});
