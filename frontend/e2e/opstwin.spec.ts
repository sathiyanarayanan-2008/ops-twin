import { expect, test } from "@playwright/test";
import path from "path";

const SCREENSHOT_DIR = path.resolve(__dirname, "../../evidence/screenshots");

test.describe("OpsTwin AI Full-Stack E2E Audit & Screenshot Capture", () => {
  test("landing page and login flow work without console/page errors", async ({ page }) => {
    const errors: string[] = [];
    page.on("pageerror", (err) => errors.push(`pageerror: ${err.message}`));
    page.on("console", (msg) => {
      if (msg.type() === "error") errors.push(`console.error: ${msg.text()}`);
    });

    await page.goto("/");
    await expect(page.getByText("OpsTwin AI")).toBeVisible();
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, "01-landing.png"), fullPage: true });

    await page.getByRole("link", { name: "Sign In" }).click();
    await expect(page).toHaveURL(/\/login/);
    await page.getByRole("button", { name: "Demo Operator" }).click();
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, "02-login.png") });
    await page.locator("form").getByRole("button", { name: "Sign In" }).click();
    await expect(page).toHaveURL(/\/dashboard/);
    await expect(page.getByRole("heading", { name: "Reliability Command Center" })).toBeVisible();
    await page.waitForTimeout(600);
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, "03-dashboard.png") });

    expect(errors).toEqual([]);
  });

  test("all command center pages, filters, theme toggle, notifications & mobile nav work", async ({ page }) => {
    const errors: string[] = [];
    page.on("pageerror", (err) => errors.push(`pageerror: ${err.message}`));

    await page.goto("/login");
    await page.getByRole("button", { name: "Demo Operator" }).click();
    await page.locator("form").getByRole("button", { name: "Sign In" }).click();
    await expect(page).toHaveURL(/\/dashboard/);

    // Trigger live telemetry poll button
    const pollBtn = page.getByRole("button", { name: /Poll Live Telemetry/i });
    await pollBtn.click();
    await page.waitForTimeout(800);

    // Toggle light/dark theme and back
    await page.getByRole("button", { name: "Toggle color theme" }).click();
    await expect(page.locator("html")).not.toHaveClass(/dark/);
    await page.getByRole("button", { name: "Toggle color theme" }).click();
    await expect(page.locator("html")).toHaveClass(/dark/);

    // Open and close Notification Center
    await page.getByRole("button", { name: "Notifications" }).click();
    await expect(page.getByText("Notification Center")).toBeVisible();
    await page.getByRole("button", { name: "Close" }).click();

    const routes: Array<[string, string, string]> = [
      ["Digital Twin", "Infrastructure Digital Twin", "04-digital-twin.png"],
      ["Live Monitoring", "Live Infrastructure Monitoring", "05-monitoring.png"],
      ["Incidents", "Incident Management & Anomaly Detection", "06-incidents.png"],
      ["AI Investigation", "Multi-Agent AI Investigation Workspace", "07-investigations.png"],
      ["Simulation Lab", "Controlled Failure Simulation Lab", "08-simulations.png"],
      ["Recovery Center", "Human-Approved Recovery Center", "09-recovery.png"],
      ["Cost & Perf", "Cost & Performance Analytics", "10-analytics.png"],
      ["Evidence Center", "Operational Evidence Center", "11-evidence.png"],
      ["Settings", "Platform Settings & Security Audit", "12-settings.png"],
    ];

    for (const [navLabel, heading, file] of routes) {
      await page.getByRole("link", { name: navLabel }).click();
      await expect(page.getByRole("heading", { name: heading })).toBeVisible();
      await page.waitForTimeout(500);
      await page.screenshot({ path: path.join(SCREENSHOT_DIR, file) });
    }

    // Verify 3D Digital Twin toggle works
    await page.getByRole("link", { name: "Digital Twin" }).click();
    await page.getByRole("button", { name: /3D Twin/i }).click();
    await expect(page.getByText(/Interactive 3D Digital Twin/i)).toBeVisible();
    await page.waitForTimeout(400);
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, "04b-digital-twin-3d.png") });

    // Verify mobile viewport navigation drawer
    await page.setViewportSize({ width: 390, height: 844 });
    await page.getByRole("button", { name: "Open menu" }).click();
    await expect(page.getByRole("button", { name: "Close navigation" })).toBeVisible();
    await page.getByRole("button", { name: "Close navigation" }).click();

    expect(errors).toEqual([]);
  });
});
