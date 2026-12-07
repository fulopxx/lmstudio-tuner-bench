// WEB-149 and WEB-45: every view of the interface opened in a browser with the server and the fake command line makes
// no request to a host other than its server; fonts and icons come from the server (hosts.ts checks each test). The
// first test shows that the check sees such a request.
import type { Page } from "@playwright/test";
import { expect, test } from "./hosts";

const RUN = "20261203_065828"; // the recorded sweep of web/fixtures/

async function open(page: Page, mode: "advanced" | "beginner", path: string): Promise<void> {
  await page.addInitScript((m) => {
    localStorage.setItem("bench.mode", m);
    localStorage.setItem("bench.lang", "en");
  }, mode);
  await page.goto(path);
  await page.waitForLoadState("networkidle");
}

test("the check sees a request to another host and keeps it from leaving", async ({ page, foreign }) => {
  await open(page, "advanced", "/");
  await page.evaluate(() => fetch("https://example.invalid/probe").catch(() => null));
  expect(foreign).toEqual(["https://example.invalid/probe"]);
  foreign.length = 0; // the request was the point of this test
});

for (const [mode, path, heading] of [
  ["advanced", "/", "Overview"],
  ["advanced", "/machine", "Machine"],
  ["advanced", "/models", "Models"],
  ["advanced", "/plan", "Plan"],
  ["advanced", "/export", "Export"],
  ["advanced", `/runs/${RUN}/measure`, "Measure · sweep"],
  ["advanced", `/runs/${RUN}/evaluate`, "Evaluate · sweep"],
  ["beginner", "/", "New measurement"],
] as const) {
  test(`${mode} ${path}: no request to another host`, async ({ page }) => {
    await open(page, mode, path);
    await expect(page.getByRole("heading", { level: 1, name: heading })).toBeVisible();
  });
}
