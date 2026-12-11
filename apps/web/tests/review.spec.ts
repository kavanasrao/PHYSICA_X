import { expect, test } from "@playwright/test";

for (const [width, height] of [[1920, 1080], [1440, 900], [1366, 768], [390, 844]]) {
  test(`review routes at ${width} × ${height}`, async ({ page, browser }) => {
    await page.setViewportSize({ width, height });
    await page.emulateMedia({ colorScheme: "dark", reducedMotion: "reduce" });
    for (const [route, name] of [["/", "landing"], ["/account", "authentication"], ["/lab", "workbench"]]) {
      await page.goto(route);
      const toggle = page.getByRole("switch", { name: "Dark theme" });
      await expect(toggle).toBeVisible();
      if (route === "/lab") await expect(page.locator(".viewer canvas")).toBeVisible();
      if (route === "/") {
        await expect(page.locator(".orbit-canvas canvas")).toBeVisible();
        await expect(page.getByRole("button", { name: "Reset view" })).toBeInViewport({ ratio: 1 });
      }
      for (const theme of ["dark", "light"]) {
        const checked = theme === "dark" ? "true" : "false";
        if (await toggle.getAttribute("aria-checked") !== checked) {
          await toggle.focus();
          await page.keyboard.press("Space");
        }
        await expect(toggle).toHaveAttribute("aria-checked", checked);
        expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
        const outside = await page.locator("input:visible:not([type=file]), select:visible, textarea:visible").evaluateAll(fields =>
          fields.filter(field => {
            const rect = field.getBoundingClientRect();
            const panel = field.closest(".panel")?.getBoundingClientRect();
            return rect.left < 0 || rect.right > innerWidth + 1 || (panel && (rect.left < panel.left || rect.right > panel.right + 1));
          }).map(field => field.outerHTML));
        expect(outside).toEqual([]);
        if (width === 1440 || (width === 390 && theme === "dark")) {
          await page.screenshot({ path: `artifacts/${name}-${theme}-${width}.png` });
        }
      }
    }
    // A fresh context restores only the saved browser storage, with the OS preferring dark.
    const restored = await browser.newContext({ storageState: await page.context().storageState(), colorScheme: "dark" });
    try {
      const reopened = await restored.newPage();
      await reopened.goto(new URL("/account", page.url()).href);
      await expect(reopened.locator("html")).toHaveAttribute("data-theme", "light");
    } finally {
      await restored.close();
    }
  });
}
