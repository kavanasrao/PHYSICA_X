import { expect, test } from "@playwright/test";

test("hovering an atom shows physical coordinates, pointer leave hides them", async ({ page }) => {
  await page.goto("/laboratory/crystal");
  const viewer = page.locator(".viewer canvas");
  await expect(viewer).toBeVisible({ timeout: 60000 });
  const box = (await viewer.boundingBox())!;
  const tip = page.getByRole("tooltip");
  let found = false;
  for (let y = 0.2; y < 0.85 && !found; y += 0.03)
    for (let x = 0.2; x < 0.85 && !found; x += 0.03) {
      await page.mouse.move(box.x + box.width * x, box.y + box.height * y);
      found = await tip.isVisible();
    }
  expect(found, "an atom must be hit by raycasting").toBe(true);
  const text = (await tip.textContent())!;
  expect(text).toMatch(/Silicon \(Si\), Z = 14/);
  expect(text).toMatch(/X -?\d+\.\d+ Å/);
  expect(text).toMatch(/Fractional \(/);
  expect(text).toMatch(/Cell translation \[/);
  expect(text).not.toContain("?");
  await page.mouse.move(box.x - 20, box.y - 20);
  await expect(tip).toBeHidden();
});
