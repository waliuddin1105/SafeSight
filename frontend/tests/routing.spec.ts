import { mkdirSync } from "node:fs";
import { expect, test, type Page } from "@playwright/test";

const incident = { id: "i1", slug: "fire_smoke", subtype: "fire", location_id: "l1", source_id: "s1", score: 0.83, review_status: "pending", start_at: "2026-12-07T10:00:00Z", start_offset: 1, end_offset: 3, uncertain: false, evaluation_only: false, evidence: [{ id: "e1", kind: "frame", state: "ready", url: "/api/v1/evidence/e1" }], reviews: [] };
const alert = { id: "a1", incident_id: "i1", location_id: "l1", title: "Fire detected", kind: "incident", severity: "critical", active: true, read: false, acknowledged_at: null, details: { location: "Workshop" }, created_at: "2026-12-07T10:00:00Z" };
const source = { id: "s1", name: "North camera", location_id: "l1", kind: "browser", enabled_models: ["fire_smoke"], active: true, generation: 1, last_sequence: 10, health: { status: "running", dropped_frames: 0 } };
const location = { id: "l1", name: "Workshop", timezone: "Asia/Karachi" };
async function mock(page: Page, role: "admin" | "reviewer" = "admin") {
  await page.route("**/api/v1/**", async route => {
    const pathname = new URL(route.request().url()).pathname;
    if (pathname.endsWith("/auth/me")) return route.fulfill({ json: { user: { id: "u1", username: "Reviewer", role, active: true }, csrf_token: "test", timezone: "Asia/Karachi" } });
    if (pathname.endsWith("/models")) return route.fulfill({ json: { worker_alive: true, items: { fire_smoke: { ready: true } } } });
    if (pathname.endsWith("/overview")) return route.fulfill({ json: { sources: [source], locations: [location], models: { worker_alive: true, items: { fire_smoke: { ready: true } } }, incidents: { items: [incident], total: 1, page: 1 } } });
    if (pathname.endsWith("/alerts/unread-count")) return route.fulfill({ json: { count: 1 } });
    if (pathname.endsWith("/alerts")) return route.fulfill({ json: { items: [alert] } });
    if (pathname.endsWith("/sources")) return route.fulfill({ json: { items: [source] } });
    if (pathname.endsWith("/locations")) return route.fulfill({ json: { items: [location] } });
    if (pathname.endsWith("/incidents/i1")) return route.fulfill({ json: incident });
    if (pathname.endsWith("/incidents")) return route.fulfill({ json: { items: [incident], total: 1, page: 1 } });
    if (pathname.endsWith("/evidence/e1")) return route.fulfill({ contentType: "image/svg+xml", body: '<svg xmlns="http://www.w3.org/2000/svg" width="640" height="320"><rect width="640" height="320" fill="#243e32"/><path d="M270 260Q190 180 280 70Q260 150 360 100Q470 190 350 260Z" fill="#e48d31"/></svg>' });
    if (pathname.endsWith("/models/versions")) return route.fulfill({ json: { items: [] } });
    if (pathname.endsWith("/jobs")) return route.fulfill({ json: { items: [], total: 0, page: 1 } });
    return route.fulfill({ json: { items: [] } });
  });
}
const pages = [
  ["overview", "/", "Safety overview"], ["live", "/live", "Live monitoring"],
  ["incidents", "/incidents?type=fire_smoke", "Incidents"], ["incident-detail", "/incidents/i1", "Fire & smoke"],
  ["alerts", "/alerts", "Alerts"], ["testing", "/testing", "Choose the evidence"], ["setup", "/setup", "Setup"],
] as const;

for (const width of [1280, 390]) {
  test(`each route opens directly at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 860 });
    await mock(page);
    mkdirSync("screenshots/pages", { recursive: true });
    for (const [name, path, heading] of pages) {
      await page.goto(path);
      await expect(page.getByRole("heading", { name: heading, exact: false }).first()).toBeVisible();
      await expect(page).toHaveTitle(new RegExp(`${name === "incident-detail" ? "Incident detail" : name === "overview" ? "Overview" : name === "live" ? "Live monitoring" : name === "incidents" ? "Incidents" : name === "alerts" ? "Alerts" : name === "testing" ? "Testing lab" : "Setup"} · SafeSight`));
      await page.screenshot({ path: `screenshots/pages/after-${name}-${width}.png`, fullPage: true });
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    }
  });
}

test("navigation, filter query and direct incident link work", async ({ page }) => {
  await mock(page);
  await page.goto("/incidents?type=fire_smoke&status=pending");
  await expect(page.getByRole("navigation", { name: "Primary" }).getByRole("link", { name: "Incidents" })).toHaveAttribute("aria-current", "page");
  await expect(page.getByLabel("type filter")).toHaveValue("fire_smoke");
  await page.getByRole("link", { name: "Review" }).click();
  await expect(page).toHaveURL(/\/incidents\/i1/);
  await page.getByRole("link", { name: "Back to incidents" }).click();
  await expect(page).toHaveURL(/type=fire_smoke&status=pending/);
  await page.goBack();
  await expect(page).toHaveURL(/\/incidents\/i1/);
});

test("reviewers cannot reach admin setup", async ({ page }) => {
  await mock(page, "reviewer");
  await page.goto("/setup");
  await expect(page.getByRole("heading", { name: "Access denied" })).toBeVisible();
  await expect(page.getByRole("navigation", { name: "Primary" }).getByRole("link", { name: "Setup" })).toHaveCount(0);
});

test("mobile navigation is keyboard accessible", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await mock(page);
  await page.goto("/");
  await page.getByRole("button", { name: "Open navigation" }).click();
  await expect(page.getByRole("navigation", { name: "Primary" }).getByRole("link", { name: "Overview" })).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("button", { name: "Open navigation" })).toBeFocused();
});

test("an unauthenticated incident deep link resumes after sign-in", async ({ page }) => {
  await mock(page);
  let signedIn = false;
  await page.route("**/api/v1/auth/me", route => route.fulfill({ json: { user: signedIn ? { id: "u1", username: "Reviewer", role: "admin", active: true } : null, csrf_token: "test", timezone: "Asia/Karachi" } }));
  await page.route("**/api/v1/auth/login", route => { signedIn = true; return route.fulfill({ json: { user: { id: "u1", username: "Reviewer", role: "admin", active: true }, csrf_token: "test", timezone: "Asia/Karachi" } }); });
  await page.goto("/incidents/i1");
  await page.getByLabel("Email address", { exact: true }).fill("reviewer@example.test");
  await page.getByLabel("Password", { exact: true }).fill("test-password");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/incidents\/i1$/);
  await expect(page.getByRole("heading", { name: "Fire & smoke" })).toBeVisible();
});
