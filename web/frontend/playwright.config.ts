// End-to-end tests (step F5; WEB-148, WEB-149, WEB-52, WEB-45): the built interface in a browser, served by the real
// web server, whose command line is the fake of web/tests/fake_bench.py answering from recorded documents: no GPU and
// no LM Studio. Two browsers: the Chromium pinned with Playwright (the reference) and the installed Google Chrome.
// Run with `npm run e2e` (it builds first); not during a measurement.
import { defineConfig } from "@playwright/test";
import { existsSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { FIXTURES, ROOT, STATE } from "./e2e/work";

const PORT = 8771; // not the 8770 of a server for manual use
const VENV = join(ROOT, "web", ".venv", "Scripts", "python.exe");
/** The Python of the server: BENCH_E2E_PYTHON, else the virtual environment of web/README.md, else the one on PATH */
const PYTHON = process.env.BENCH_E2E_PYTHON ?? (existsSync(VENV) ? VENV : "python");

export default defineConfig({
  testDir: "e2e",
  outputDir: join(tmpdir(), "lmstudio-tuner-bench-e2e-results"), // what a failure leaves, outside the repository
  globalSetup: "./e2e/setup.ts",
  fullyParallel: false,
  workers: 1, // the tests share the working folder of the fake command line
  retries: 0,
  reporter: [["list"]],
  use: { baseURL: `http://127.0.0.1:${PORT}`, locale: "en-US" },
  projects: [
    { name: "chromium", use: { browserName: "chromium" } },
    { name: "chrome", use: { browserName: "chromium", channel: "chrome" } },
  ],
  webServer: {
    command: `"${PYTHON}" -m web.server --port ${PORT}`,
    cwd: ROOT,
    url: `http://127.0.0.1:${PORT}/`,
    reuseExistingServer: false,
    timeout: 60_000,
    env: {
      PYTHONPATH: ROOT,
      BENCH_WEB_CLI: JSON.stringify(["python", join(ROOT, "web", "tests", "fake_bench.py"), "--fixtures", FIXTURES]),
      BENCH_WEB_STATE: STATE,
    },
  },
});
