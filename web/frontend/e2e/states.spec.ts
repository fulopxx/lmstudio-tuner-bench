// WEB-148: for every state of architecture section 11.9 the Measure view of a run, in a browser with the server and
// the fake command line, must offer exactly the actions of the table, in advanced mode and in the beginner column.
// The expected labels are written here from the table itself, not taken from the code that implements it
// (web/frontend/src/views/control/actions.ts, views/beginner/beginner.ts). WEB-149: no page may make a request to a
// host other than its server (hosts.ts).
import type { Page } from "@playwright/test";
import { expect, test } from "./hosts";
import { answer } from "./work";

const RUN = "20261207_100000";
const SEQ = "20261207_095959";
const AGENT_PART = "20261207_100500";
const SV = { schema_version: 1 };

type Doc = Record<string, unknown>;
const sweep = (state: string, extra: Doc = {}): Doc => ({
  ...SV, run: RUN, kind: "sweep", state, alive: ["starting", "running", "paused"].includes(state), gone: false,
  finished: !["starting", "running", "paused"].includes(state), total: 9, finished_jobs: 3, failed: 1, reason: "",
  warning: null, heartbeat_late_s: null, requested: null, paused_by: null, current: null,
  last_request: { cmd: "run", now: false, source: "runner", ts: 1796637600 }, ...extra,
});
const agent = (state: string, extra: Doc = {}): Doc => ({
  ...sweep(state), kind: "agent", total: null, finished_jobs: null, attempts_total: 20, attempts_done: 5,
  last_attempts: [], ...extra,
});
/** The current part of a sequence, with its sequence (IF-40). */
const inSequence = (part: Doc, seq: Doc): Doc => ({
  ...part, sequence: { run: SEQ, sweep_run: RUN, agent_run: AGENT_PART, reason: null, ...seq },
});

/** The labels of the interface (en.json) */
const L = {
  pause: "Pause after the job", pauseNow: "Pause now", stop: "Stop", stopNow: "Stop now", cancel: "Cancel the request",
  resume: "Resume", keepPaused: "Keep paused", resumeFrom: "Resume from job", againFrom: "Again from job",
  redoFailed: "Redo failed jobs", resumeEnv: "Resume with the new environment", partial: "Partial results",
  close: "Close", evaluate: "Evaluate", advanced: "Show in advanced mode",
};

/** One row of a table of section 11.9: the status document and the expected controls; "result" = the beginner's
 *  result cards instead of controls. The control "from job N" comes after the other ones on the page. */
type Row = { name: string; doc: Doc; advanced: string[]; beginner?: string[] | "result" };

const SWEEP_ROWS: Row[] = [
  { name: "starting", doc: sweep("starting"), advanced: [L.stop, L.stopNow], beginner: [L.stop] },
  { name: "running", doc: sweep("running"), advanced: [L.pause, L.pauseNow, L.stop, L.stopNow],
    beginner: [L.pause, L.stop] },
  { name: "running, pause pending", doc: sweep("running", { requested: { cmd: "pause", now: false } }),
    advanced: [L.cancel, L.stopNow], beginner: [] },
  { name: "running, stop pending", doc: sweep("running", { requested: { cmd: "stop", now: false } }),
    advanced: [L.cancel, L.stopNow], beginner: [] },
  { name: "running, stop now pending", doc: sweep("running", { requested: { cmd: "stop", now: true } }),
    advanced: [L.cancel], beginner: [] },
  { name: "paused by a request", doc: sweep("paused", { paused_by: "request" }), advanced: [L.resume, L.stop],
    beginner: [L.resume, L.stop] },
  { name: "paused, machine not ready", doc: sweep("paused", { paused_by: "machine", reason: "GPU busy (85 %)" }),
    advanced: [L.keepPaused, L.stop], beginner: [L.stop] },
  { name: "stopped", doc: sweep("stopped"), advanced: [L.resume, L.redoFailed, L.partial, L.close, L.resumeFrom],
    beginner: [L.resume, L.close] },
  { name: "process gone", doc: sweep("running", { alive: false, gone: true, finished: false }),
    advanced: [L.resume, L.redoFailed, L.partial, L.close, L.resumeFrom], beginner: [L.resume, L.close] },
  { name: "aborted", doc: sweep("aborted", { reason: "LM Studio stopped answering" }),
    advanced: [L.resume, L.redoFailed, L.resumeEnv, L.partial, L.close], beginner: [L.resume, L.close] },
  { name: "done", doc: sweep("done", { finished_jobs: 9 }), advanced: [L.evaluate, L.redoFailed, L.againFrom],
    beginner: "result" },
  // WEB-157: without a failed job there is nothing to redo
  { name: "stopped, no failed job", doc: sweep("stopped", { failed: 0 }),
    advanced: [L.resume, L.partial, L.close, L.resumeFrom] },
  { name: "aborted, no failed job", doc: sweep("aborted", { failed: 0, reason: "LM Studio stopped answering" }),
    advanced: [L.resume, L.resumeEnv, L.partial, L.close] },
  { name: "done, no failed job", doc: sweep("done", { finished_jobs: 9, failed: 0 }), advanced: [L.evaluate, L.againFrom] },
  { name: "closed", doc: sweep("closed"), advanced: [L.evaluate], beginner: [] },
  { name: "unknown", doc: sweep("unknown"), advanced: [L.partial, L.close], beginner: [L.advanced] },
];

const AGENT_ROWS: Row[] = [
  { name: "starting", doc: agent("starting"), advanced: [L.stop], beginner: [L.advanced] },
  { name: "running", doc: agent("running"), advanced: [L.stop], beginner: [L.advanced] },
  { name: "running, stop pending", doc: agent("running", { requested: { cmd: "stop", now: false } }), advanced: [] },
  { name: "stopped", doc: agent("stopped"), advanced: [L.partial, L.close] },
  { name: "aborted", doc: agent("aborted"), advanced: [L.partial, L.close] },
  { name: "process gone", doc: agent("running", { alive: false, gone: true }), advanced: [L.partial, L.close] },
  { name: "done", doc: agent("done"), advanced: [L.evaluate] },
  { name: "closed", doc: agent("closed"), advanced: [L.evaluate] },
  { name: "unknown", doc: agent("unknown"), advanced: [L.partial, L.close] },
];

const SEQUENCE_ROWS: Row[] = [
  { name: "running in the sweep phase",
    doc: inSequence(sweep("running"), { state: "running", phase: "sweep", alive: true, gone: false }),
    advanced: [L.pause, L.pauseNow, L.stop, L.stopNow], beginner: [L.advanced] },
  { name: "paused in the sweep phase",
    doc: inSequence(sweep("paused", { paused_by: "request" }), { state: "paused", phase: "sweep", alive: true, gone: false }),
    advanced: [L.resume, L.stop] },
  { name: "running in the agent phase",
    doc: inSequence(agent("running", { run: AGENT_PART }), { state: "running", phase: "agent", alive: true, gone: false }),
    advanced: [L.stop] },
  { name: "stopped in the sweep phase",
    doc: inSequence(sweep("stopped"), { state: "stopped", phase: "sweep", alive: false, gone: false }),
    advanced: [L.resume, L.redoFailed, L.partial, L.close, L.resumeFrom] },
  { name: "aborted in the sweep phase",
    doc: inSequence(sweep("aborted"), { state: "aborted", phase: "sweep", alive: false, gone: false }),
    advanced: [L.resume, L.redoFailed, L.resumeEnv, L.partial, L.close] },
  { name: "process gone in the sweep phase",
    doc: inSequence(sweep("running", { alive: false, gone: true }), { state: "running", phase: "sweep", alive: false, gone: true }),
    advanced: [L.resume, L.redoFailed, L.partial, L.close, L.resumeFrom] },
  { name: "stopped in the agent phase",
    doc: inSequence(agent("stopped", { run: AGENT_PART }), { state: "stopped", phase: "agent", alive: false, gone: false }),
    advanced: [L.partial, L.close] },
  { name: "done",
    doc: inSequence(agent("done", { run: AGENT_PART }), { state: "done", phase: "agent", alive: false, gone: false }),
    advanced: [L.evaluate] },
  { name: "closed",
    doc: inSequence(agent("closed", { run: AGENT_PART }), { state: "closed", phase: "agent", alive: false, gone: false }),
    advanced: [L.evaluate] },
];

const EVALUATION = {
  ...SV, run: RUN, in_tokens: 2000, out_tokens: 500, recommendations: [], analysis: {},
};

/** The status document of a row for the view of its run (`bench status --run <id>`, with and without --jobs). */
function play(row: Row): string {
  const run = String(row.doc.run);
  answer("status", ["status", "--run", run, "--json"], row.doc);
  answer("status_jobs", ["status", "--run", run, "--jobs", "--json"], { ...row.doc, jobs: [] });
  answer("evaluation", ["evaluate", "--no-write", "--run", run, "--json"], { ...EVALUATION, run });
  return run;
}

async function openAs(page: Page, mode: "advanced" | "beginner", path: string): Promise<void> {
  await page.addInitScript((m) => {
    localStorage.setItem("bench.mode", m);
    localStorage.setItem("bench.lang", "en");
  }, mode);
  await page.goto(path);
}

/** The labels of the controls in the order of the page. */
async function controls(page: Page, scope: string): Promise<string[]> {
  return (await page.locator(`${scope} :is(button.btn, a.btn)`).allTextContents()).map((s) => s.trim());
}

for (const [table, rows] of [["sweep", SWEEP_ROWS], ["agent run", AGENT_ROWS], ["sequence", SEQUENCE_ROWS]] as const) {
  test.describe(`architecture 11.9, ${table}`, () => {
    for (const row of rows) {
      test(`advanced: ${row.name}`, async ({ page }) => {
        const run = play(row);
        await openAs(page, "advanced", `/runs/${run}/measure`);
        const panel = page.locator("section.panel.control");
        await expect(panel).toBeVisible();
        if (!row.advanced.length) await expect(panel.getByText(/^No action in this state/)).toBeVisible();
        expect(await controls(page, "section.panel.control")).toEqual(row.advanced);
      });
      if (row.beginner === undefined) continue;
      test(`beginner: ${row.name}`, async ({ page }) => {
        const run = play(row);
        await openAs(page, "beginner", `/runs/${run}/measure`);
        if (row.beginner === "result") {
          await expect(page).toHaveURL(new RegExp(`/runs/${run}/result$`));
          return;
        }
        await expect(page.locator(".beginner-control")).toBeVisible();
        expect(await controls(page, ".beginner-control")).toEqual(row.beginner);
        await expect(page.getByRole("heading", { name: "Jobs" })).toHaveCount(0);
      });
    }
  });
}
