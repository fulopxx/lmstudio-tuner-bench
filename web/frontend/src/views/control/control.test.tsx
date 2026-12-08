// The controls of step F3 against a mocked server answering with the documents of web/fixtures/: the actions of
// architecture section 11.9 row by row (WEB-47, WEB-131), the confirmation (WEB-132), the pending request (WEB-133),
// one request at a time (WEB-134), a refusal as it is (WEB-135), "from job N" (WEB-137), the unfinished runs before a
// new measurement (WEB-128) and the models refresh (WEB-138).
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { Providers } from "../../App";
import type { RunRow } from "../../api/types";
import CLOSE_STOPPED from "../../../../fixtures/close_stopped.json";
import PAUSE_NO_RUN from "../../../../fixtures/pause_no_run.json";
import REFRESH from "../../../../fixtures/models_refresh.json";
import MODELS from "../../../../fixtures/models.json";
import RESUME_PAUSED from "../../../../fixtures/resume_paused.json";
import STOP_NOW_OK from "../../../../fixtures/stop_now_ok.json";
import { MeasureView } from "../measure/MeasureView";
import { ModelsView } from "../models/ModelsView";
import { PlanView } from "../plan/PlanView";
import { unfinished } from "../plan/Unfinished";
import { actionsOf, requestOf, targetOfRow, targetOfStatus, validFromJob, type Target } from "./actions";
import { RunControls } from "./RunControls";

const SV = { schema_version: 1 };
const RUN = "20261206_120000";
const SEQ = "20261206_115959";
const sweep = (over: Partial<Target> = {}): Target =>
  ({ run: RUN, control: RUN, kind: "sweep", sequence: false, state: "running", requested: null, total: 10, ...over });

describe("actions of architecture 11.9", () => {
  it("sweep: one row per state", () => {
    const rows: [Partial<Target>, string[]][] = [
      [{ state: "starting" }, ["stop", "stopNow"]],
      [{ state: "running" }, ["pause", "pauseNow", "stop", "stopNow"]],
      [{ state: "running", requested: { cmd: "pause", now: false } }, ["cancel", "stopNow"]],
      [{ state: "running", requested: { cmd: "stop", now: false } }, ["cancel", "stopNow"]],
      [{ state: "running", requested: { cmd: "stop", now: true } }, ["cancel"]],
      [{ state: "paused", pausedBy: "request" }, ["resume", "stop"]],
      [{ state: "paused", pausedBy: "machine" }, ["keepPaused", "stop"]],
      [{ state: "stopped" }, ["resume", "resumeFrom", "redoFailed", "partial", "close"]],
      [{ state: "gone" }, ["resume", "resumeFrom", "redoFailed", "partial", "close"]],
      [{ state: "aborted" }, ["resume", "redoFailed", "resumeEnv", "partial", "close"]],
      [{ state: "done" }, ["evaluate", "againFrom", "redoFailed"]],
      [{ state: "closed" }, ["evaluate"]],
      [{ state: "unknown" }, ["partial", "close"]],
    ];
    for (const [over, want] of rows) expect(actionsOf(sweep(over)), JSON.stringify(over)).toEqual(want);
  });

  it("WEB-157: redo failed jobs only when a job failed; offered when the count is not known", () => {
    expect(actionsOf(sweep({ state: "done", failed: 0 }))).toEqual(["evaluate", "againFrom"]);
    expect(actionsOf(sweep({ state: "aborted", failed: 0 }))).toEqual(["resume", "resumeEnv", "partial", "close"]);
    expect(actionsOf(sweep({ state: "stopped", failed: 0 }))).toEqual(["resume", "resumeFrom", "partial", "close"]);
    expect(actionsOf(sweep({ state: "done", failed: 2 }))).toEqual(["evaluate", "againFrom", "redoFailed"]);
    expect(actionsOf(sweep({ state: "done", failed: null }))).toEqual(["evaluate", "againFrom", "redoFailed"]);
    const doc = { ...SV, run: RUN, kind: "sweep" as const, state: "done" as const, finished: true, total: 4 };
    expect(targetOfStatus({ ...doc, failed: 0 })?.failed).toBe(0);
    expect(targetOfStatus({ ...doc })?.failed).toBeNull();
    expect(targetOfStatus({ ...doc, failed: 0, sequence: { run: SEQ, state: "done", phase: "sweep", alive: false,
      gone: false } })?.failed).toBeNull();
  });

  it("agent run: never paused or resumed; a stop cannot be withdrawn", () => {
    const agent = (over: Partial<Target>) => sweep({ kind: "agent", ...over });
    expect(actionsOf(agent({ state: "starting" }))).toEqual(["stop"]);
    expect(actionsOf(agent({ state: "running" }))).toEqual(["stop"]);
    expect(actionsOf(agent({ state: "running", requested: { cmd: "stop", now: false } }))).toEqual([]);
    for (const state of ["stopped", "aborted", "gone", "unknown"] as const) {
      expect(actionsOf(agent({ state }))).toEqual(["partial", "close"]);
    }
    expect(actionsOf(agent({ state: "done" }))).toEqual(["evaluate"]);
    expect(actionsOf(agent({ state: "closed" }))).toEqual(["evaluate"]);
  });

  it("sequence: resumed and closed as a whole; a done sequence only opens Evaluate", () => {
    const seq = (over: Partial<Target>) => sweep({ sequence: true, control: SEQ, ...over });
    expect(actionsOf(seq({ state: "stopped" }))).toEqual(["resume", "resumeFrom", "redoFailed", "partial", "close"]);
    expect(actionsOf(seq({ state: "stopped", kind: "agent" }))).toEqual(["partial", "close"]);
    expect(actionsOf(seq({ state: "done" }))).toEqual(["evaluate"]);
    expect(requestOf(seq({ state: "stopped" }), "resume", null, "")?.route).toBe(`/runs/${SEQ}/resume`);
    expect(requestOf(seq({ state: "stopped" }), "close", null, "")?.route).toBe(`/runs/${SEQ}/close`);
  });

  it("the routes and bodies of the requests", () => {
    const t = sweep({ state: "stopped" });
    expect(requestOf(t, "pauseNow", null, "")).toEqual({ route: "/runs/current/pause", body: { now: true } });
    expect(requestOf(t, "keepPaused", null, "")).toEqual({ route: "/runs/current/pause", body: { now: false } });
    expect(requestOf(t, "stop", null, "")).toEqual({ route: "/runs/current/stop", body: { now: false } });
    expect(requestOf(t, "resumeFrom", 4, "")).toEqual({ route: `/runs/${RUN}/resume`, body: { from_job: 4 } });
    expect(requestOf(t, "redoFailed", null, "")).toEqual({ route: `/runs/${RUN}/resume`, body: { redo_failed: true } });
    expect(requestOf(t, "resumeEnv", null, "")).toEqual({ route: `/runs/${RUN}/resume`, body: { allow_env_change: true } });
    expect(requestOf(t, "close", null, " later ")).toEqual({ route: `/runs/${RUN}/close`, body: { reason: "later" } });
    expect(requestOf(t, "close", null, "")).toEqual({ route: `/runs/${RUN}/close`, body: {} });
    expect(requestOf(t, "partial", null, "")).toBeNull();
  });

  it("WEB-137: from job N takes a whole number from 1 to the jobs of the plan", () => {
    expect(validFromJob("3", 10)).toBe(3);
    expect(validFromJob("10", 10)).toBe(10);
    for (const bad of ["0", "11", "2.5", "-1", "x", ""]) expect(validFromJob(bad, 10), bad).toBeNull();
    expect(validFromJob("1", null)).toBeNull();
  });

  it("a status document: a living sequence acts through its part, an ended one as a whole", () => {
    const living = targetOfStatus({ ...SV, run: RUN, kind: "sweep", state: "running", finished: false, total: 5,
      sequence: { run: SEQ, state: "running", phase: "sweep", alive: true, gone: false } });
    expect(living).toMatchObject({ run: RUN, control: SEQ, kind: "sweep", sequence: true, state: "running", total: 5 });
    const ended = targetOfStatus({ ...SV, run: "20261206_120100", kind: "agent", state: "stopped", finished: true,
      sequence: { run: SEQ, state: "stopped", phase: "agent", alive: false, gone: false } });
    expect(ended).toMatchObject({ control: SEQ, kind: "agent", state: "stopped" });
    const row: RunRow = { run: SEQ, kind: "sequence", state: "gone", alive: false, started: null, done: 1, total: 2,
      closed_from: null, parent: null, phase: "sweep", sweep_run: RUN, agent_run: null };
    expect(targetOfRow(row)).toMatchObject({ run: RUN, control: SEQ, kind: "sweep", state: "gone", total: null });
  });
});

type Answer = { status?: number; body: unknown };
type Call = { method: string; path: string; body: unknown };
function mockServer(routes: Record<string, Answer | (() => Answer | Promise<Answer>)>) {
  const calls: Call[] = [];
  vi.stubGlobal("fetch", vi.fn(async (url: string, init?: RequestInit) => {
    const path = url.replace("/api/v1", "").split("?")[0];
    const method = init?.method ?? "GET";
    calls.push({ method, path, body: init?.body ? JSON.parse(String(init.body)) : null });
    const a = routes[`${method} ${path}`];
    const answer = typeof a === "function" ? await a() : a ?? { status: 404, body: { ...SV, error: { message: "no route" } } };
    return new Response(JSON.stringify(answer.body), { status: answer.status ?? 200 });
  }));
  return calls;
}
const posts = (calls: Call[]) => calls.filter((c) => c.method === "POST");

function showControls(target: Target, onDone = () => {}) {
  return render(
    <Providers><MemoryRouter><RunControls target={target} onDone={onDone} /></MemoryRouter></Providers>,
  );
}
const button = (name: RegExp | string) => screen.getByRole("button", { name }) as HTMLButtonElement;

afterEach(() => vi.unstubAllGlobals());

describe("run controls", () => {
  it("WEB-131, WEB-134: a running sweep offers its four requests; while one is sent every control is disabled", async () => {
    let release: (a: Answer) => void = () => {};
    const calls = mockServer({ "POST /runs/current/pause": () => new Promise<Answer>((r) => { release = r; }) });
    const done = vi.fn();
    showControls(sweep(), done);
    for (const name of ["Pause after the job", "Pause now", "Stop", "Stop now"]) expect(button(name)).toBeTruthy();
    fireEvent.click(button("Pause now"));
    await waitFor(() => expect(button("Stop").disabled).toBe(true));
    expect(button("Pause after the job").disabled).toBe(true);
    fireEvent.click(button("Pause now"));
    release({ body: { ...SV, run: RUN, kind: "sweep", cmd: "pause", now: true, source: "web" } });
    await waitFor(() => expect(done).toHaveBeenCalledTimes(1));
    expect(posts(calls)).toEqual([{ method: "POST", path: "/runs/current/pause", body: { now: true } }]);
  });

  it("WEB-154, WEB-155: after an accepted request the controls wait for the run, the sender shows an hourglass", async () => {
    mockServer({ "POST /runs/current/pause": { body: { ...SV, run: RUN, message: "pause requested" } } });
    const view = showControls(sweep());
    fireEvent.click(button("Pause after the job"));
    expect(await screen.findByText("Request sent; the run has not reacted yet…")).toBeTruthy();
    expect(button("Stop").disabled).toBe(true);
    expect(button("Pause after the job").querySelector("svg.waiting")).not.toBeNull();
    expect(button("Stop").querySelector("svg.waiting")).toBeNull();
    // the run reacts: a pending pause request
    view.rerender(<Providers><MemoryRouter><RunControls target={sweep({ requested: { cmd: "pause", now: false } })} /></MemoryRouter></Providers>);
    await waitFor(() => expect(button("Cancel the request").disabled).toBe(false));
    expect(screen.queryByText("Request sent; the run has not reacted yet…")).toBeNull();
  });

  it("WEB-154: without a reaction the controls are enabled again after the wait, with a note", async () => {
    mockServer({ "POST /runs/current/pause": { body: { ...SV, run: RUN, message: "pause requested" } } });
    render(<Providers><MemoryRouter><RunControls target={sweep()} reactionMs={50} /></MemoryRouter></Providers>);
    fireEvent.click(button("Pause after the job"));
    expect(await screen.findByText(/did not react within 0 s/)).toBeTruthy();
    expect(button("Stop").disabled).toBe(false);
  });

  it("WEB-155: in beginner mode only the hourglass shows the wait; its text is for screen readers", async () => {
    mockServer({ "POST /runs/current/pause": { body: { ...SV, run: RUN, message: "pause requested" } } });
    render(<Providers mode="beginner"><MemoryRouter><RunControls target={sweep()} compact /></MemoryRouter></Providers>);
    fireEvent.click(button("Pause after the job"));
    const text = await screen.findByText("Request sent; the run has not reacted yet…");
    expect(text.className).toBe("sr-only");
  });

  it("WEB-135: a refused request shows the core's message as it is", async () => {
    mockServer({ "POST /runs/current/stop": { status: 409, body: PAUSE_NO_RUN.stdout } });
    showControls(sweep());
    fireEvent.click(button("Stop now"));
    expect((await screen.findByRole("alert")).textContent).toContain("no active run");
  });

  it("the answer of the core is shown: a cancelled request", async () => {
    const calls = mockServer({ [`POST /runs/${RUN}/resume`]: { body: RESUME_PAUSED.stdout } });
    showControls(sweep({ requested: { cmd: "pause", now: false } }));
    expect(screen.queryByRole("button", { name: "Pause now" })).toBeNull();
    fireEvent.click(button("Cancel the request"));
    expect(await screen.findByText("resume requested")).toBeTruthy();
    expect(posts(calls)[0].body).toEqual({});
  });

  it("WEB-132: stopping an agent run asks first and names the consequence", async () => {
    const calls = mockServer({ "POST /runs/current/stop": { body: { ...STOP_NOW_OK.stdout, kind: "agent", now: false } } });
    showControls(sweep({ kind: "agent" }));
    fireEvent.click(button("Stop"));
    const dialog = await screen.findByRole("dialog");
    expect(within(dialog).getByText(/An agent run cannot be resumed/)).toBeTruthy();
    fireEvent.click(within(dialog).getByRole("button", { name: "Back" }));
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
    expect(posts(calls)).toHaveLength(0);
    fireEvent.click(button("Stop"));
    fireEvent.click(within(await screen.findByRole("dialog")).getByRole("button", { name: "Stop" }));
    await waitFor(() => expect(posts(calls)).toEqual([{ method: "POST", path: "/runs/current/stop", body: { now: false } }]));
  });

  it("WEB-132: closing asks first, with an optional reason; a sweep stop does not ask", async () => {
    const calls = mockServer({ [`POST /runs/${RUN}/close`]: { body: CLOSE_STOPPED.stdout },
      "POST /runs/current/stop": { body: STOP_NOW_OK.stdout } });
    showControls(sweep({ state: "stopped" }));
    fireEvent.click(button("Close"));
    const dialog = await screen.findByRole("dialog");
    expect(within(dialog).getByText(/A closed run is never resumed/)).toBeTruthy();
    fireEvent.change(within(dialog).getByLabelText(/^Reason/), { target: { value: "measured again" } });
    fireEvent.click(within(dialog).getByRole("button", { name: "Close" }));
    await waitFor(() => expect(posts(calls)[0]).toEqual(
      { method: "POST", path: `/runs/${RUN}/close`, body: { reason: "measured again" } }));
  });

  it("WEB-137: resume from job N only with a job of the plan", async () => {
    const calls = mockServer({ [`POST /runs/${RUN}/resume`]: { status: 202, body: { ...SV, run: RUN, kind: "sweep", start: "s1" } } });
    showControls(sweep({ state: "stopped", total: 8 }));
    const input = screen.getByLabelText("Job");
    const go = button("Resume from job");
    for (const bad of ["0", "9", "1.5"]) {
      fireEvent.change(input, { target: { value: bad } });
      expect(go.disabled).toBe(true);
    }
    expect(screen.getByText("1 to 8")).toBeTruthy();
    fireEvent.change(input, { target: { value: "3" } });
    fireEvent.click(go);
    await waitFor(() => expect(posts(calls)[0].body).toEqual({ from_job: 3 }));
    expect(await screen.findByText("Resume from job: sent.")).toBeTruthy();
  });

  it("WEB-131, IF-74: a pause because the machine is not ready offers Keep paused, a requested one Resume", async () => {
    const paused = (by: string) => ({ body: { ...SV, run: RUN, kind: "sweep", state: "paused", alive: true, finished: false,
      total: 4, finished_jobs: 1, paused_by: by, reason: by === "machine" ? "GPU busy (checking again every 90 s)" : "paused by user" } });
    let by = "machine";
    mockServer({ [`GET /runs/${RUN}/status`]: () => paused(by),
      [`GET /runs/${RUN}/log`]: { body: { ...SV, run: RUN, offset: 0, size: 0, lines: [] } } });
    const view = render(
      <Providers><MemoryRouter initialEntries={[`/runs/${RUN}/measure`]}>
        <Routes><Route path="/runs/:run/measure" element={<MeasureView pollMs={1_000_000} />} /></Routes>
      </MemoryRouter></Providers>,
    );
    expect(await screen.findByRole("button", { name: "Keep paused" })).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Resume" })).toBeNull();
    expect(screen.getByText(/GPU busy \(checking again every 90 s\)/)).toBeTruthy(); // WEB-136: the core's reason
    view.unmount();
    by = "request";
    render(
      <Providers><MemoryRouter initialEntries={[`/runs/${RUN}/measure`]}>
        <Routes><Route path="/runs/:run/measure" element={<MeasureView pollMs={1_000_000} />} /></Routes>
      </MemoryRouter></Providers>,
    );
    expect(await screen.findByRole("button", { name: "Resume" })).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Keep paused" })).toBeNull();
  });

  it("WEB-131: the Measure view shows the controls of the run's state, with the request pending (WEB-133)", async () => {
    mockServer({ [`GET /runs/${RUN}/status`]: { body: { ...SV, run: RUN, kind: "sweep", state: "running", alive: true,
      finished: false, total: 4, finished_jobs: 1, requested: { cmd: "stop", now: false },
      last_request: { cmd: "stop", now: false, source: "web", ts: 1765000000 } } },
    [`GET /runs/${RUN}/log`]: { body: { ...SV, run: RUN, offset: 0, size: 0, lines: [] } } });
    render(
      <Providers><MemoryRouter initialEntries={[`/runs/${RUN}/measure`]}>
        <Routes><Route path="/runs/:run/measure" element={<MeasureView pollMs={1_000_000} />} /></Routes>
      </MemoryRouter></Providers>,
    );
    expect(await screen.findByRole("heading", { name: "Control" })).toBeTruthy();
    expect(screen.getByText(/Stops after the current job · requested by: web/)).toBeTruthy(); // the pending request, as since step E4
    expect(button("Cancel the request")).toBeTruthy();
    expect(button("Stop now")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Pause now" })).toBeNull();
  });
});

describe("WEB-128 unfinished runs before a new measurement", () => {
  const row = (run: string, state: RunRow["state"], over: Partial<RunRow> = {}): RunRow =>
    ({ run, kind: "sweep", state, alive: false, started: null, done: 1, total: 4, closed_from: null, parent: null, ...over });
  const RUNS = [row("20261201_000001", "done"), row("20261201_000002", "stopped"), row("20261201_000003", "unknown"),
    row("20261201_000004", "gone", { parent: "20261201_000005" }), row("20261201_000005", "gone", { kind: "sequence", phase: "sweep" }),
    row("20261201_000006", "closed"), row("20261201_000007", "aborted", { kind: "agent" })];

  it("lists stopped, aborted, unknown and gone runs, a part of a sequence with its sequence only", () => {
    expect(unfinished(RUNS).map((r) => r.run)).toEqual(
      ["20261201_000002", "20261201_000003", "20261201_000005", "20261201_000007"]);
  });

  it("shows them with their actions first; the form and its dry-run come after going on without them", async () => {
    const calls = mockServer({
      "GET /runs": { body: { ...SV, runs: RUNS } }, "GET /runs/current": { body: { ...SV, run: null, kind: null, finished: true } },
      "GET /commands": { body: { ...SV, name: "bench", path: "bench", options: [], commands: [] } },
      "GET /grids": { body: { ...SV, folder: "configs", grids: [] } }, "GET /task-sets": { body: { ...SV, folder: "tasks", task_sets: [] } },
      "GET /models": { body: MODELS.stdout }, "POST /plans": { body: { ...SV, grid: "configs/quick.json", jobs: [] } },
    });
    render(
      <Providers><MemoryRouter><PlanView pollMs={1_000_000} previewMs={5} /></MemoryRouter></Providers>,
    );
    const list = await screen.findByRole("region", { name: "Unfinished runs" });
    expect(within(list).getAllByRole("listitem")).toHaveLength(4);
    expect(within(list).getAllByRole("button", { name: "Close" })).toHaveLength(4);
    expect(within(list).getAllByRole("link", { name: /Partial results/ })[0].getAttribute("href"))
      .toBe("/runs/20261201_000002/evaluate");
    expect(screen.queryByRole("button", { name: "Sweep" })).toBeNull();
    await new Promise((r) => setTimeout(r, 30));
    expect(posts(calls)).toHaveLength(0); // no dry-run while the list is shown
    fireEvent.click(within(list).getByRole("button", { name: /Go on without them/ }));
    expect(await screen.findByRole("button", { name: "Sweep" })).toBeTruthy();
    await waitFor(() => expect(posts(calls).map((c) => c.path)).toEqual(["/plans"]));
  });
});

describe("WEB-138 models refresh", () => {
  it("runs `bench models refresh` and lists the registry again", async () => {
    let lists = 0;
    const calls = mockServer({
      "GET /commands": { body: { ...SV, name: "bench", path: "bench", options: [], commands: [] } },
      "GET /models": () => { lists += 1; return { body: MODELS.stdout }; },
      "POST /models/refresh": { body: { ...REFRESH.stdout, appeared: ["qwen3-vl-8b-instruct"] } },
    });
    render(<Providers><MemoryRouter><ModelsView /></MemoryRouter></Providers>);
    await screen.findByText("qwen3-8b");
    fireEvent.click(button("Refresh"));
    expect(await screen.findByText(/Refreshed from LM Studio: 3 models\. New: qwen3-vl-8b-instruct\./)).toBeTruthy();
    await waitFor(() => expect(lists).toBe(2));
    expect(posts(calls)).toEqual([{ method: "POST", path: "/models/refresh", body: {} }]);
  });
});
