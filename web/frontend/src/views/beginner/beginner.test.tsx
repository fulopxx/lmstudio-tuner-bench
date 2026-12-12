// Beginner mode of step F4 against a mocked server that answers with the documents of web/fixtures/: the mode question
// (WEB-139, WEB-140), the start page with the machine, the models and the start (WEB-141 to WEB-144), the Measure view
// (WEB-145), the result cards with the setup of the core (WEB-146, WEB-151) and the switch to the Evaluate view
// (WEB-147). The beginner column of architecture section 11.9 is checked row by row.
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter, Route, Routes, useLocation } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AppRoutes, Providers } from "../../App";
import type { EvaluateDoc, StatusDoc } from "../../api/types";
import type { Lang } from "../../i18n/i18n";
import type { Mode } from "../../mode";
import CHECK_NOT_READY from "../../../../fixtures/check_not_ready.json";
import MODELS from "../../../../fixtures/models.json";
import PLAN_SWEEP from "../../../../fixtures/plan_sweep.json";
import RUNS from "../../../../fixtures/runs.json";
import START_SWEEP from "../../../../fixtures/start_sweep.json";
import STATUS from "../../../../fixtures/status.json";
import type { Target } from "../control/actions";
import { MeasureView } from "../measure/MeasureView";
import { RunRoute } from "../run/RunRoute";
import { BEGINNER_GRID, beginnerOf, cardsOf } from "./beginner";
import { modeTarget } from "./modeRoute";
import { ResultView, setupValue } from "./ResultView";
import { StartView } from "./StartView";

const SV = { schema_version: 1 };
const RUN = "20261206_184429";
const KEYS = MODELS.stdout.models.map((m) => m.key);
const READY = { ...CHECK_NOT_READY.stdout, ready: true,
  findings: [{ check: "lmstudio", level: "ok", detail: "LM Studio answers" },
    { check: "loaded_models", level: "warn", detail: "a model is loaded: it is unloaded before the first job" }] };

/** The setup rows of the real `bench evaluate --json` (IF-68), two of them without a documented name (IF-70). */
const SETUP = [
  { key: "context_length", label: "Context Length", label_hu: "A context hossza (tokenek)", value: 8192 },
  { key: "offload_ratio", label: "GPU Offload", label_hu: "A GPU-ra kitett rétegek aránya", value: 1 },
  { key: "flash_attention", label: "Flash Attention", label_hu: "Flash attention használata", value: true },
  { key: "parallel", label: null, label_hu: "Párhuzamos előrejelzések száma", value: 1 },
  { key: "kv_quant", label: "K Cache Quantization Type, V Cache Quantization Type", label_hu: "A KV-cache kvantálása (K és V)", value: null },
];
const rec = (model: string, ctx: number, est: number, flags: string[] = []) => ({
  model, ctx, candidates: 1, alternative: "", config: `ctx${ctx / 1024}k`, kv: "f16", offload: 1, batch: 2048,
  prompt: 900, decode: 40, est_s: est, flags, settings: {}, setup: SETUP.map((s) => s.key === "context_length" ? { ...s, value: ctx } : s),
});
const EVAL: EvaluateDoc = {
  ...SV, run: RUN, in_tokens: 2000, out_tokens: 500,
  recommendations: [rec("qwen3-8b", 8192, 13.3), rec("qwen3-8b", 4096, 12.1), rec("Llama-3.2-1b", 4096, 3.2, ["spill?"])],
  analysis: { "qwen3-8b": [], "Llama-3.2-1b": [], "ministral-3-8b": [] },
};

type Answer = { status?: number; body: unknown };
type Call = { method: string; path: string; body: Record<string, unknown> | null };

function mockServer(gets: Record<string, unknown>, posts: Record<string, (b: Record<string, unknown>) => Answer> = {}) {
  const calls: Call[] = [];
  vi.stubGlobal("fetch", vi.fn(async (url: string, init?: RequestInit) => {
    const path = url.replace("/api/v1", "").split("?")[0];
    const method = init?.method ?? "GET";
    const body = init?.body ? JSON.parse(String(init.body)) as Record<string, unknown> : null;
    calls.push({ method, path, body });
    const a: Answer = method === "POST"
      ? posts[path]?.(body ?? {}) ?? { status: 404, body: { ...SV, error: { message: "no route" } } }
      : path in gets ? { body: gets[path] } : { status: 404, body: { ...SV, error: { message: "no route" } } };
    return new Response(JSON.stringify(a.body), { status: a.status ?? 200 });
  }));
  return calls;
}
const START_GETS = (check: unknown) => ({
  "/runs/current": STATUS.stdout, "/runs": RUNS.stdout, "/models": MODELS.stdout, "/machine/check": check,
});
const PLANS = { "/plans": () => ({ body: PLAN_SWEEP.stdout }), "/runs": () => ({ status: 202, body: START_SWEEP.stdout }) };
const posted = (calls: Call[], path: string) => calls.filter((c) => c.method === "POST" && c.path === path);

function Where() {
  return <p data-testid="where">{useLocation().pathname}</p>;
}
function show(path: string, { mode = "beginner", lang = "en" }: { mode?: Mode; lang?: Lang } = {}) {
  render(
    <Providers mode={mode} lang={lang}>
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/" element={<StartView pollMs={1_000_000} previewMs={5} />} />
          <Route path="/runs/:run" element={<RunRoute />} />
          <Route path="/runs/:run/measure" element={<><MeasureView pollMs={1_000_000} /><Where /></>} />
          <Route path="/runs/:run/result" element={<><ResultView /><Where /></>} />
          <Route path="/runs/:run/evaluate" element={<Where />} />
        </Routes>
      </MemoryRouter>
    </Providers>,
  );
}

afterEach(() => vi.unstubAllGlobals());

describe("mode question (WEB-139, WEB-140)", () => {
  function app() {
    return render(<Providers><MemoryRouter><AppRoutes /></MemoryRouter></Providers>);
  }
  it("asks before the first view while no mode is stored, Beginner preselected, and stores the choice", async () => {
    mockServer({});
    app();
    const dialog = await screen.findByRole("dialog");
    expect(within(dialog).getByText("How do you want to use the bench?")).toBeTruthy();
    expect((within(dialog).getByRole("radio", { name: /Beginner/ }) as HTMLInputElement).checked).toBe(true);
    fireEvent.click(within(dialog).getByRole("button", { name: "Continue" }));
    expect(localStorage.getItem("bench.mode")).toBe("beginner");
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
    expect(screen.getByRole("link", { name: "Home" })).toBeTruthy(); // `/` is the beginner start (K1)
  });
  it("stores Advanced when chosen", async () => {
    mockServer({});
    app();
    const dialog = await screen.findByRole("dialog");
    fireEvent.click(within(dialog).getByRole("radio", { name: /Advanced/ }));
    fireEvent.click(within(dialog).getByRole("button", { name: "Continue" }));
    expect(localStorage.getItem("bench.mode")).toBe("advanced");
  });
  it("does not ask while a mode is stored", () => {
    mockServer({});
    localStorage.setItem("bench.mode", "advanced");
    app();
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(screen.getByText("Advanced mode")).toBeTruthy();
  });
});

describe("beginner start (WEB-141 to WEB-144)", () => {
  it("shows the machine, the models and the start on one page, every model ticked", async () => {
    mockServer(START_GETS(READY), PLANS);
    show("/");
    expect(await screen.findByRole("heading", { name: "1 · Your machine" })).toBeTruthy();
    expect(screen.getByRole("heading", { name: `2 · Models found (${KEYS.length})` })).toBeTruthy();
    expect(screen.getByRole("heading", { name: "3 · Summary" })).toBeTruthy();
    const boxes = await screen.findAllByRole("checkbox");
    expect(boxes).toHaveLength(KEYS.length);
    expect(boxes.every((b) => (b as HTMLInputElement).checked)).toBe(true);
  });
  it("shows every finding that is not ok with the core's text and disables the start while not ready", async () => {
    mockServer(START_GETS(CHECK_NOT_READY.stdout), PLANS);
    show("/");
    expect(await screen.findByText(/1200 MiB VRAM free \(needs 3500\)/)).toBeTruthy();
    expect(screen.getByText("Start disabled: the machine is not ready.")).toBeTruthy();
    expect((screen.getByRole("button", { name: /^Start/ }) as HTMLButtonElement).disabled).toBe(true);
  });
  it("lists a warning of a ready machine and leaves out the ok findings", async () => {
    mockServer(START_GETS(READY), PLANS);
    show("/");
    expect(await screen.findByText(/a model is loaded/)).toBeTruthy();
    expect(screen.queryByText("LM Studio answers")).toBeNull();
  });
  it("starts a sweep of the beginner grid with 3 repeats on the ticked models, and no agent run", async () => {
    const calls = mockServer(START_GETS(READY), PLANS);
    show("/");
    const all = await screen.findAllByRole("checkbox");
    fireEvent.click(all[0]); // untick the first model
    const rest = KEYS.slice(1);
    await waitFor(() => expect(posted(calls, "/plans").at(-1)?.body).toEqual({ grid: BEGINNER_GRID, repeats: 3, models: rest }));
    const start = screen.getByRole("button", { name: /^Start/ }) as HTMLButtonElement;
    await waitFor(() => expect(start.disabled).toBe(false));
    fireEvent.click(start);
    await waitFor(() => expect(screen.getByTestId("where").textContent).toBe(`/runs/${START_SWEEP.stdout.run}/measure`));
    expect(posted(calls, "/runs")[0].body).toEqual({ grid: BEGINNER_GRID, repeats: 3, models: rest });
    expect(calls.some((c) => c.path.startsWith("/agent") || c.path.startsWith("/sequence"))).toBe(false);
  });
  it("keeps the start disabled with no model ticked", async () => {
    mockServer(START_GETS(READY), PLANS);
    show("/");
    await screen.findAllByRole("checkbox");
    fireEvent.click(screen.getByRole("button", { name: "None" }));
    expect(screen.getByText("Start disabled: tick at least one model.")).toBeTruthy();
  });
  it("opens the Measure view of an active run instead, without checking the machine (web concept K1 to K2, WEB-152)", async () => {
    const active = { ...SV, run: RUN, kind: "sweep", state: "running", alive: true, finished: false, total: 9,
      finished_jobs: 3 };
    const calls = mockServer({ ...START_GETS(READY), "/runs/current": active, [`/runs/${RUN}/status`]: active }, PLANS);
    show("/");
    await waitFor(() => expect(screen.getByTestId("where").textContent).toBe(`/runs/${RUN}/measure`));
    expect(calls.some((c) => c.path === "/machine/check")).toBe(false);
  });
  it("lists only the beginner's own unfinished sweeps and counts the other ones (WEB-153)", async () => {
    const row = (run: string, kind: string, state: string, parent: string | null = null) => ({ run, kind, state,
      alive: false, started: "2026-12-06T18:44:29", done: 1, total: 3, closed_from: null, parent, phase: null });
    const list = [row(RUN, "sweep", "stopped"), row("20261126_011344", "sweep", "unknown"),
      row("20261206_190210", "agent", "stopped"), row("20261206_190000", "sweep", "aborted", "20261206_185959"),
      row("20261206_185959", "sequence", "aborted")];
    mockServer({ ...START_GETS(READY), "/runs": { ...SV, runs: list } }, PLANS);
    show("/");
    expect(await screen.findByText("Stopped.")).toBeTruthy();
    expect(screen.getByText(RUN)).toBeTruthy();
    for (const other of ["20261126_011344", "20261206_190210", "20261206_190000", "20261206_185959"]) {
      expect(screen.queryByText(other)).toBeNull();
    }
    expect(screen.getByText(/3 more unfinished runs are shown in advanced mode/)).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Go on without them" }));
    expect(await screen.findByRole("heading", { name: "1 · Your machine" })).toBeTruthy();
  });
  it("marks steps 1 to 3 as the current steps of the start page (wireframe K1)", async () => {
    mockServer(START_GETS(READY), PLANS);
    show("/");
    await screen.findByRole("heading", { name: "1 · Your machine" });
    const current = screen.getAllByRole("listitem").filter((li) => li.getAttribute("aria-current") === "step");
    expect(current.map((li) => li.textContent)).toEqual(["1Machine", "2Models", "3Plan"]);
  });
  it("lists an unfinished sweep with the beginner's actions only", async () => {
    const stopped = { run: RUN, kind: "sweep", state: "stopped", alive: false, started: "2026-12-06T18:44:29", done: 1,
      total: 3, closed_from: null, parent: null, phase: null };
    mockServer({ ...START_GETS(READY), "/runs": { ...SV, runs: [stopped] } }, PLANS);
    show("/");
    expect(await screen.findByText("Stopped.")).toBeTruthy();
    const buttons = screen.getAllByRole("button").map((b) => b.textContent?.trim());
    expect(buttons).toContain("Resume");
    expect(buttons).toContain("Close");
    expect(buttons).not.toContain("Redo failed");
  });
});

describe("beginner column of architecture 11.9 (WEB-145)", () => {
  const sweep = (state: Target["state"], extra: Partial<Target> = {}): Target =>
    ({ run: RUN, control: RUN, kind: "sweep", sequence: false, state, requested: null, total: 9, ...extra });
  it.each([
    ["starting", {}, "beginner.state.starting", ["stop"]],
    ["running", {}, "beginner.state.running", ["pause", "stop"]],
    ["running", { requested: { cmd: "pause", now: false } }, "beginner.state.pausing", []],
    ["running", { requested: { cmd: "stop", now: true } }, "beginner.state.stopping", []],
    ["paused", { pausedBy: "request" }, "beginner.state.paused", ["resume", "stop"]],
    ["paused", { pausedBy: "machine" }, "beginner.state.waiting", ["stop"]],
    ["stopped", {}, "beginner.state.stopped", ["resume", "close"]],
    ["gone", {}, "beginner.state.gone", ["resume", "close"]],
    ["aborted", {}, "beginner.state.aborted", ["resume", "close"]],
    ["done", {}, "beginner.state.done", []],
    ["closed", {}, "beginner.state.closed", []],
    ["unknown", {}, "beginner.state.advancedOnly", []],
  ] as const)("%s %j", (state, extra, text, actions) => {
    const v = beginnerOf(sweep(state, extra as Partial<Target>));
    expect(v.text).toBe(text);
    expect(v.actions).toEqual(actions);
  });
  it("shows an agent run and a sequence in advanced mode", () => {
    expect(beginnerOf(sweep("running", { kind: "agent" })).text).toBe("beginner.state.advancedOnly");
    expect(beginnerOf(sweep("running", { sequence: true })).actions).toEqual([]);
  });
});

describe("beginner Measure view (WEB-145)", () => {
  const running: StatusDoc = { ...SV, run: RUN, kind: "sweep", state: "running", alive: true, gone: false,
    finished: false, total: 9, finished_jobs: 3, paused_by: null, requested: null };
  it("shows the percentage, the beginner text and actions, and no job list or log", async () => {
    mockServer({ [`/runs/${RUN}/status`]: running });
    show(`/runs/${RUN}/measure`);
    expect(await screen.findByText("33 % done.")).toBeTruthy();
    expect(screen.getByRole("progressbar").getAttribute("aria-valuenow")).toBe("33");
    const buttons = screen.getAllByRole("button").map((b) => b.textContent?.trim());
    expect(buttons).toEqual(["Pause after the job", "Stop"]);
    expect(screen.queryByRole("heading", { name: "Jobs" })).toBeNull();
    expect(screen.queryByRole("heading", { name: "Log" })).toBeNull();
  });
  it("gives the reason of a pause for the machine", async () => {
    mockServer({ [`/runs/${RUN}/status`]: { ...running, state: "paused", paused_by: "machine", reason: "GPU busy (85 %)" } });
    show(`/runs/${RUN}/measure`);
    expect(await screen.findByText(/Waiting for the machine/)).toBeTruthy();
    expect(screen.getByText(/GPU busy \(85 %\)/)).toBeTruthy();
  });
  it("goes on to the result cards when the sweep is done", async () => {
    mockServer({ [`/runs/${RUN}/status`]: { ...running, state: "done", alive: false, finished: true },
      [`/runs/${RUN}/evaluation`]: EVAL });
    show(`/runs/${RUN}/measure`);
    await waitFor(() => expect(screen.getByTestId("where").textContent).toBe(`/runs/${RUN}/result`));
  });
  it("opens a finished sweep at its result cards", async () => {
    mockServer({ [`/runs/${RUN}/status`]: { ...running, state: "done", alive: false, finished: true },
      [`/runs/${RUN}/evaluation`]: EVAL });
    show(`/runs/${RUN}`);
    await waitFor(() => expect(screen.getByTestId("where").textContent).toBe(`/runs/${RUN}/result`));
  });
});

describe("result cards (WEB-146, WEB-147, WEB-151)", () => {
  it("groups the recommendations per model in alphabetical order; a model without one has no recommendation", () => {
    const cards = cardsOf(EVAL);
    expect(cards.map((c) => c.model)).toEqual(["Llama-3.2-1b", "ministral-3-8b", "qwen3-8b"]);
    expect(cards[2].recommendations.map((r) => r.ctx)).toEqual([4096, 8192]);
    expect(cards[1].recommendations).toEqual([]);
  });
  it("shows a card per model with context length, estimated seconds, the flag and the setup rows", async () => {
    mockServer({ [`/runs/${RUN}/evaluation`]: EVAL });
    show(`/runs/${RUN}/result`);
    expect(await screen.findByText("We found a recommended setting for 2 of 3 models.")).toBeTruthy();
    const card = screen.getByRole("region", { name: "qwen3-8b" });
    expect(within(card).getByText("4096 tokens context · answer in about 12.1 s · configuration ctx4k")).toBeTruthy();
    expect(within(card).getByText("8192 tokens context · answer in about 13.3 s · configuration ctx8k")).toBeTruthy();
    expect(within(card).getAllByText("Context Length")).toHaveLength(2);
    expect(within(card).getAllByText("parallel (not named in the LM Studio documentation)")).toHaveLength(2);
    expect(screen.getByText(/Probably larger than the free GPU memory/)).toBeTruthy();
    expect(within(screen.getByRole("region", { name: "ministral-3-8b" })).getByText(/Could not be measured/)).toBeTruthy();
  });
  it("gives the Hungarian description next to the LM Studio name on the Hungarian page", async () => {
    mockServer({ [`/runs/${RUN}/evaluation`]: EVAL });
    show(`/runs/${RUN}/result`, { lang: "hu" });
    const card = await screen.findByRole("region", { name: "Llama-3.2-1b" });
    expect(within(card).getByText("Context Length")).toBeTruthy();
    expect(within(card).getByText(/A context hossza \(tokenek\)/)).toBeTruthy();
  });
  it("writes switches as on and off and a missing value as not set", () => {
    const t = (k: string) => ({ "beginner.on": "on", "beginner.off": "off", "beginner.notSet": "not set" })[k] ?? k;
    expect([true, false, null, 8192].map((v) => setupValue(v, t))).toEqual(["on", "off", "not set", "8192"]);
  });
  it("switches to advanced mode and opens the Evaluate view of the same run", async () => {
    mockServer({ [`/runs/${RUN}/evaluation`]: EVAL });
    show(`/runs/${RUN}/result`);
    fireEvent.click(await screen.findByRole("button", { name: /Details \(advanced view\)/ }));
    await waitFor(() => expect(screen.getByTestId("where").textContent).toBe(`/runs/${RUN}/evaluate`));
    expect(localStorage.getItem("bench.mode")).toBe("advanced");
  });
});

describe("mode switch opens the matching page (WEB-156)", () => {
  const done: StatusDoc = { ...SV, run: RUN, kind: "sweep", state: "done", alive: false, gone: false, finished: true };
  it.each([
    ["plan", "beginner", undefined, "/"], ["machine", "beginner", undefined, "/"], ["models", "beginner", undefined, "/"],
    ["export", "beginner", undefined, "/"], ["evaluate", "beginner", done, `/runs/${RUN}/result`],
    ["evaluate", "beginner", { ...done, kind: "agent" }, null],
    ["evaluate", "beginner", { ...done, sequence: { run: "s", state: "done", phase: "agent", alive: false, gone: false } }, null],
    ["evaluate", "beginner", { ...done, state: "stopped" }, null], ["result", "beginner", undefined, null],
    ["plan", "advanced", undefined, null], ["evaluate", "advanced", done, null], ["result", "advanced", undefined, `/runs/${RUN}/evaluate`],
  ] as const)("%s in %s mode", (page, mode, st, want) => {
    expect(modeTarget(page, mode, RUN, st as StatusDoc | undefined)).toBe(want);
  });

  function app(path: string, mode: Mode) {
    render(<Providers mode={mode}><MemoryRouter initialEntries={[path]}><AppRoutes /></MemoryRouter></Providers>);
  }
  it("a page of the Plan step in beginner mode opens the beginner start", async () => {
    mockServer(START_GETS(READY), PLANS);
    app("/plan", "beginner");
    expect(await screen.findByRole("heading", { name: "New measurement" })).toBeTruthy();
  });
  it("the Evaluate view of a finished sweep opens its result cards in beginner mode, and back in advanced mode", async () => {
    mockServer({ [`/runs/${RUN}/status`]: done, [`/runs/${RUN}/evaluation`]: EVAL });
    app(`/runs/${RUN}/evaluate`, "beginner");
    expect(await screen.findByRole("heading", { level: 1, name: "Result" })).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Advanced" }));
    expect(await screen.findByRole("heading", { level: 1, name: "Evaluate · sweep" })).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Beginner" }));
    expect(await screen.findByRole("heading", { level: 1, name: "Result" })).toBeTruthy();
  });
  it("the Evaluate view of an agent run stays in beginner mode, with a note", async () => {
    mockServer({ [`/runs/${RUN}/status`]: { ...done, kind: "agent" } });
    app(`/runs/${RUN}/evaluate`, "beginner");
    expect(await screen.findByText(/This is a view of advanced mode/)).toBeTruthy();
  });
});
