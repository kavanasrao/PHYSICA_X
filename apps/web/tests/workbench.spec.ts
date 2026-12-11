import { expect, test } from "@playwright/test";
import { mkdirSync } from "node:fs";

test("observatory renders WebGL and switches both themes", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "no-preference", colorScheme: "light" });
  const errors: string[] = [];
  page.on("pageerror", error => errors.push(error.message));
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Making the invisible physics visible." })).toBeVisible();
  const canvas = page.locator(".orbit-canvas canvas");
  await expect(canvas).toBeVisible();
  await expect(page.getByRole("button", { name: "Pause orbit" })).toBeVisible();
  const movingFrame = await canvas.screenshot();
  await expect.poll(async () => (await canvas.screenshot()).equals(movingFrame), { timeout: 20000 }).toBe(false);
  const appearance = page.getByRole("switch", { name: "Dark theme" });
  mkdirSync("artifacts", { recursive: true });
  await page.getByRole("button", { name: "Pause orbit" }).click();
  await expect(page.getByRole("button", { name: "Resume orbit" })).toBeVisible();
  if ((await appearance.getAttribute("aria-checked")) === "true") await appearance.click();
  await appearance.click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.screenshot({ path: "artifacts/observatory-dark.png", fullPage: true });
  const initial = await canvas.screenshot();
  await canvas.hover({ position: { x: 220, y: 180 } });
  const box = await canvas.boundingBox();
  if (!box) throw new Error("Missing canvas bounds");
  const x = box.x + 220;
  const y = box.y + 180;
  await page.mouse.down();
  await page.mouse.move(x + 130, y + 35, { steps: 8 });
  await page.mouse.up();
  await expect.poll(async () => (await canvas.screenshot()).equals(initial), { timeout: 15000 }).toBe(false);
  const draggedFrame = await canvas.screenshot();
  await page.getByRole("button", { name: "Reset view" }).click();
  await expect.poll(async () => (await canvas.screenshot()).equals(draggedFrame)).toBe(false);
  const resetFrame = await canvas.screenshot();
  await canvas.hover({ position: { x: box.width * .53, y: box.height * .45 } });
  await page.mouse.wheel(0, -250);
  await expect.poll(async () => (await canvas.screenshot()).equals(resetFrame)).toBe(false);
  await page.getByRole("button", { name: "Reset view" }).click();
  await page.getByRole("link", { name: /01 Crystal/ }).focus();
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/laboratory\/crystal$/);
  await page.getByRole("link",{name:"Observatory",exact:true}).click();
  await page.getByRole("link", { name: /04 Metrology/ }).click();
  await expect(page).toHaveURL(/laboratory\/metrology$/);
  await page.getByRole("link",{name:"Observatory",exact:true}).click();
  await page.getByRole("button", { name: /00 Overview/ }).click();
  await appearance.click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  await expect.poll(async () => (await canvas.screenshot()).equals(initial)).toBe(false);
  await page.screenshot({ path: "artifacts/observatory-light.png", fullPage: true });
  await page.reload();
  await expect(appearance).toHaveAttribute("aria-checked", "false");
  await page.getByRole("link", { name: "Account" }).click();
  await expect(page).toHaveURL(/\/account$/);
  await expect(page.getByRole("main")).toBeVisible();
  expect(errors).toEqual([]);
});

test("guest CRYSTAL/XRD workflow computes, fits and exports", async ({ page }) => {
  await page.goto("/lab");
  await page.getByRole("button", { name: "Powder reflections" }).click();
  await expect(page.getByRole("heading", { name: "Calculated powder reflections" })).toBeVisible();
  await page.getByRole("button", { name: "Unit cell" }).click();
  await expect(page.locator(".viewer canvas")).toBeVisible();
  const strain = page.getByRole("slider", { name: /Isotropic strain/ });
  await strain.focus();
  await page.keyboard.press("Home");
  await expect(strain).toHaveValue("-3");
  await page.getByRole("button", { name: "Calculate diffraction" }).click();
  await expect(page.getByText("-3% applied strain")).toBeVisible();

  const cif = [
    "data_Si", "_cell_length_a 5.431", "_cell_length_b 5.431", "_cell_length_c 5.431",
    "_cell_angle_alpha 90", "_cell_angle_beta 90", "_cell_angle_gamma 90", "_space_group_IT_number 1",
    "loop_", "_atom_site_type_symbol", "_atom_site_fract_x", "_atom_site_fract_y",
    "_atom_site_fract_z", "Si 0 0 0",
  ].join("\n");
  await page.getByLabel("CIF structure").setInputFiles({ name: "analytic.cif", mimeType: "text/plain", buffer: Buffer.from(cif) });
  await expect(page.getByText("CIF selected")).toBeVisible();
  await page.getByRole("button", { name: "Calculate diffraction" }).click();
  await expect(page.getByText(/User-supplied CIF/)).toBeVisible();

  const scan = Array.from({ length: 301 }, (_, i) => {
    const x = 27 + i * .01;
    return [x, 15 + 650 * Math.exp(-4 * Math.log(2) * ((x - 28.48) / .17) ** 2)].join(",");
  }).join("\n");
  await page.getByLabel("Scan file").setInputFiles({ name: "synthetic.csv", mimeType: "text/csv", buffer: Buffer.from(scan) });
  await page.getByLabel("Data source").selectOption("synthetic");
  await page.getByLabel(/Initial peak centers/).fill("28.45");
  await page.getByRole("button", { name: "Fit peaks" }).click();
  await expect(page.getByText(/synthetic scan · converged/)).toBeVisible();
  await expect(page.getByRole("cell", { name: "28.48000" })).toBeVisible();
  await expect(page.getByRole("cell", { name: "0.17000" })).toBeVisible();
  const fitPlot = page.locator("figure").filter({ hasText: "Observed scan and fit" });
  await fitPlot.getByRole("button", { name: "Zoom in" }).click();
  await expect(fitPlot.getByRole("button", { name: "Reset plot" })).toBeEnabled();
  await fitPlot.getByRole("button", { name: "Pan right" }).click();
  await fitPlot.getByRole("button", { name: "Reset plot" }).click();
  await page.getByText("Scientific investigation & logs", { exact: true }).click();
  await page.getByRole("button", { name: "Run investigation" }).click();
  const graph = page.getByRole("list", { name: "Executed workflow" });
  await expect(graph.getByRole("listitem")).toHaveCount(5);
  await expect(graph.getByText("Independent Scientific Validation Agent")).toBeVisible();
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Export analysis JSON" }).click();
  expect((await download).suggestedFilename()).toBe("physica-x-analysis.json");
});

test("compact account and workbench fit desktop, tablet and phone", async ({ page }) => {
  for (const width of [1440, 900, 390]) {
    await page.setViewportSize({ width, height: 900 });
    await page.goto("/account");
    await expect(page.getByRole("link", { name: "Continue as guest" })).toBeVisible();
    expect(await page.locator("h1").evaluate(el => parseFloat(getComputedStyle(el).fontSize))).toBeLessThanOrEqual(36);
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    if (width === 1440) await page.screenshot({ path: "artifacts/account-desktop.png", fullPage: true });
    await page.getByRole("link", { name: "Continue as guest" }).click();
    await expect(page.getByRole("heading", { name: "Crystal & Diffraction" })).toBeVisible();
    await expect(page.getByRole("button", { name: "Reset cell view" })).toBeVisible();
    expect(await page.locator("h1").evaluate(el => parseFloat(getComputedStyle(el).fontSize))).toBeLessThanOrEqual(32);
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    if (width !== 900) await page.screenshot({ path: "artifacts/workbench-" + width + ".png", fullPage: true });
    const inputs = page.getByText("Crystal inputs", { exact: true });
    await inputs.click();
    await expect(page.getByRole("slider", { name: /Isotropic strain/ })).toBeHidden();
    await inputs.click();
    await expect(page.getByRole("slider", { name: /Isotropic strain/ })).toBeVisible();
  }
});
