import { test, expect, type Page } from "@playwright/test";

const critical = { id: "alert-fire", incident_id: "incident-fire", location_id: "loc-1", title: "Fire detected", kind: "incident", severity: "critical", active: true, read: false, acknowledged_at: null, details: { location: "Workshop" }, created_at: "2026-12-07T10:00:00Z" };
const warning = { ...critical, id: "alert-smoke", incident_id: "incident-smoke", title: "Smoke detected", severity: "warning", read: true, created_at: "2026-12-07T10:01:00Z" };
const incident = { id: "incident-fire", slug: "fire_smoke", subtype: "fire", location_id: "loc-1", source_id: "src-1", score: 0.8, review_status: "pending", start_at: "2026-12-07T10:00:00Z", start_offset: 0, end_offset: 1, uncertain: true, evaluation_only: true, evidence: [{ id: "frame-1", kind: "frame", state: "ready", url: "/evidence-test.svg" }] };
async function setup(page: Page, alerts: unknown[] | "error" | "loading", worker = true) {
  let current = alerts;
  await page.addInitScript(() => {
    (window as unknown as { __beeps: number }).__beeps = 0;
    class FakeAudioContext {
      currentTime = 0; destination = {};
      createOscillator() { return { type: "", frequency: { value: 0 }, connect: () => ({ connect() {} }), start() {}, stop() {}, onended: null }; }
      createGain() { return { gain: { setValueAtTime() {}, exponentialRampToValueAtTime() {} }, connect: () => ({}) }; }
      close() { return Promise.resolve(); }
    }
    Object.defineProperty(window, "AudioContext", { value: class extends FakeAudioContext { constructor() { super(); (window as unknown as { __beeps: number }).__beeps++; } } });
  });
  await page.route("**/api/v1/**", async route => {
    const path = new URL(route.request().url()).pathname;
    if (path.endsWith("/auth/me")) return route.fulfill({ json: { user: { id: "u-1", username: "Reviewer", role: "admin", active: true }, csrf_token: "test", timezone: "Asia/Karachi" } });
    if (path.endsWith("/models")) return route.fulfill({ json: { items: { fire_smoke: { ready: true } }, worker_alive: worker } });
    if (path.endsWith("/sources")) return route.fulfill({ json: { items: [{ id: "src-1", name: "North camera", location_id: "loc-1", kind: "browser", enabled_models: [], active: true, generation: 0, last_sequence: 0, health: {} }] } });
    if (path.endsWith("/locations")) return route.fulfill({ json: { items: [{ id: "loc-1", name: "Workshop", timezone: "Asia/Karachi" }] } });
    if (path.endsWith("/alerts/unread-count")) return route.fulfill({ json: { count: Array.isArray(current) ? current.filter(item => !(item as { read: boolean }).read).length : 0 } });
    if (path.endsWith("/alerts")) {
      if (current === "loading") return new Promise(() => {});
      if (current === "error") return route.fulfill({ status: 503, json: { error: { message: "Alert service unavailable" } } });
      return route.fulfill({ json: { items: current } });
    }
    if (path.includes("/incidents/")) return route.fulfill({ json: { ...incident, id: path.split("/").at(-1) } });
    if (path.endsWith("/read") || path.endsWith("/acknowledge")) return route.fulfill({ json: {} });
    return route.fulfill({ json: { items: [] } });
  });
  await page.route("**/evidence-test.svg", route => route.fulfill({ contentType: "image/svg+xml", body: '<svg xmlns="http://www.w3.org/2000/svg" width="112" height="68"><rect width="112" height="68" fill="#a83424"/><circle cx="55" cy="35" r="20" fill="#f59d41"/></svg>' }));
  return { setAlerts(value: unknown[] | "error" | "loading") { current = value; } };
}
async function shot(page: Page, name: string) { await page.locator(".alert-center").screenshot({ path: `screenshots/alerts-after-${name}.png` }); }

test("empty, loading, error and disconnected states", async ({ page }) => {
  const fixture = await setup(page, "loading");
  await page.goto("/alerts");
  await expect(page.getByLabel("Loading alerts")).toBeVisible();
  await shot(page, "loading");
  fixture.setAlerts("error");
  await page.reload();
  await expect(page.getByText("Alerts are unavailable")).toBeVisible();
  await expect(page.getByText("No active alerts")).toHaveCount(0);
  await shot(page, "error");
  fixture.setAlerts([]);
  await page.getByRole("button", { name: "Retry" }).click();
  await expect(page.getByText("No active alerts")).toBeVisible();
  await expect(page.locator(".alert-center").getByLabel("0 unread alerts")).toBeVisible();
  await shot(page, "empty");
});

test("critical, mixed list, sound persistence and one beep per new critical ID", async ({ page }) => {
  const fixture = await setup(page, []);
  await page.goto("/alerts");
  await expect(page.getByText("No active alerts")).toBeVisible();
  const sound = page.getByRole("button", { name: "Sound alerts: Off" });
  await sound.click();
  await expect(page.getByRole("button", { name: "Sound alerts: On" })).toHaveAttribute("aria-pressed", "true");
  expect(await page.evaluate(() => localStorage.getItem("safesight.alertSound"))).toBe("on");
  expect(await page.evaluate(() => (window as unknown as { __beeps: number }).__beeps)).toBe(1);
  fixture.setAlerts([critical]);
  await page.waitForTimeout(5200);
  await expect(page.getByText("Critical alert needs acknowledgement")).toBeVisible();
  await expect(page.locator(".alert-center").getByLabel("1 unread alerts")).toBeVisible();
  expect(await page.evaluate(() => (window as unknown as { __beeps: number }).__beeps)).toBe(2);
  await shot(page, "critical");
  fixture.setAlerts([warning, critical]);
  await page.waitForTimeout(5200);
  expect(await page.evaluate(() => (window as unknown as { __beeps: number }).__beeps)).toBe(2);
  await expect(page.getByText("Evaluation only").first()).toBeVisible();
  await expect(page.getByText("Uncertain").first()).toBeVisible();
  await shot(page, "mixed");
  await page.getByRole("button", { name: "Open incident" }).first().click();
  await expect(page).toHaveURL(/\/incidents\/incident-fire/);
  await expect(page.getByRole("heading", { name: "Fire & smoke" })).toBeVisible();
  await page.goto("/alerts");
  await expect(page.getByRole("button", { name: "Sound alerts: On" })).toBeVisible();
});

test("worker outage never looks like a healthy empty inbox", async ({ page }) => {
  await setup(page, [], false);
  await page.goto("/alerts");
  await expect(page.getByText("Monitoring status needs attention")).toBeVisible();
  await expect(page.getByText("No active alerts")).toHaveCount(0);
});

test("alert controls and rows fit a phone viewport", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 780 });
  await setup(page, [critical]);
  await page.goto("/alerts");
  await expect(page.getByRole("button", { name: "Sound alerts: Off" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Open incident" })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
});
