// The Measure views of step E4 against a mocked server: sweep, agent and the part of a sequence, read only. Polling
// of the run state (WEB-40), the close note (WEB-41), the pending request with its source (IF-14), the job list read
// with --jobs, the latest results and attempts, and the tail of the log.
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { Providers } from "../../App";
import { keepLast, TAIL_BYTES } from "../../api/useLog";
import { MeasureView } from "./MeasureView";

type Answer = { status?: number; body: unknown };
const SV = { schema_version: 1 };

const SWEEP = {
  ...SV, run: "20261204_100000", kind: "sweep", state: "running", alive: true, gone: false, finished: false,
  reason: "", warning: null, heartbeat_late_s: null,
  requested: { cmd: "pause", now: false },
  last_request: { cmd: "pause", now: false, source: "cli", ts: 1796336000 },
  total: 4, finished_jobs: 2, failed: 1, ok_jobs: 1, remaining_s: 102,
  current: { n: 3, model: "qwen3-1.7b", config: "cpu-t2", phase: "measuring 2/3", elapsed_s: 72 },
  last_results: [
    { job_id: "a", model: "qwen3-1.7b", config: "gpu-fp16-kv", status: "timeout" },
    { job_id: "b", model: "qwen3-1.7b", config: "gpu-q8-kv", status: "ok", decode_tok_s: 38.94, vram_delta_mib: 6020, near_vram_limit: true },
  ],
};
const SWEEP_JOBS = {
  ...SWEEP, last_results: undefined,
  jobs: [
    { n: 1, model: "qwen3-1.7b", config: "gpu-fp16-kv", status: "timeout" },
    { n: 2, model: "qwen3-1.7b", config: "gpu-q8-kv", status: "ok" },
    { n: 3, model: "qwen3-1.7b", config: "cpu-t2", status: null },
    { n: 4, model: "qwen3-1.7b", config: "cpu-t8", status: null },
  ],
};
const AGENT = {
  ...SV, run: "20261204_110000", kind: "agent", state: "running", alive: true, gone: false, finished: false,
  requested: null, last_request: { cmd: "run", now: false, source: "runner", ts: 1796336000 },
  total: 2, attempts_done: 3, attempts_total: 8,
  current: { n: 1, model: "qwen3-1.7b", phase: "running", elapsed_s: 30, task: "chain-2", repeat: 2, attempts_done: 3, attempts_total: 4 },
  last_attempts: [
    { model: "qwen3-1.7b", task: "direct-file", repeat: 1, status: "done", rounds: 2, seconds: 1.4 },
    { model: "qwen3-1.7b", task: "chain-2", repeat: 1, status: "timeout", rounds: 5, seconds: 60 },
  ],
  sequence: { run: "20261204_105900", state: "running", alive: true, gone: false, phase: "agent",
    sweep_run: "20261204_105901", agent_run: "20261204_110000" },
};
const LOG = { ...SV, offset: 40, size: 40, lines: ["10:30:51 job 3/4 qwen3-1.7b cpu-t2: measuring 2/3", "10:31:02 pause requested (cli)"] };

type Call = { path: string; query: URLSearchParams };

function mockServer(answer: (c: Call) => Answer | undefined) {
  const calls: Call[] = [];
  vi.stubGlobal("fetch", vi.fn(async (url: string) => {
    const [p, q = ""] = url.replace("/api/v1", "").split("?");
    const call = { path: p, query: new URLSearchParams(q) };
    calls.push(call);
    const a = answer(call) ?? { status: 404, body: { ...SV, error: { message: "no route" } } };
    return new Response(JSON.stringify(a.body), { status: a.status ?? 200 });
  }));
  return calls;
}

function show(run: string, pollMs = 40) {
  return render(
    <Providers>
      <MemoryRouter initialEntries={[`/runs/${run}`]}>
        <Routes><Route path="/runs/:run" element={<MeasureView pollMs={pollMs} />} /></Routes>
      </MemoryRouter>
    </Providers>,
  );
}

afterEach(() => vi.unstubAllGlobals());

describe("Measure, sweep", () => {
  const server = (c: Call): Answer | undefined => {
    if (c.path === "/runs/20261204_100000/status") return { body: c.query.get("jobs") === "true" ? SWEEP_JOBS : SWEEP };
    if (c.path === "/runs/20261204_100000/log") return { body: { ...LOG, run: "20261204_100000" } };
  };

  it("WEB-40: asks for the run state again and again while the view is open", async () => {
    const calls = mockServer(server);
    show("20261204_100000");
    await waitFor(() => expect(calls.filter((c) => c.path.endsWith("/status") && !c.query.has("jobs")).length).toBeGreaterThanOrEqual(3));
  });

  it("shows the state, the pending request with its source, the progress and the current job", async () => {
    mockServer(server);
    show("20261204_100000", 100000);
    expect(await screen.findByRole("heading", { level: 1, name: "Measure · sweep" })).toBeTruthy();
    expect(screen.getByText(/Pauses after the current job · requested by: cli/)).toBeTruthy();
    expect(screen.getByText(/2 \/ 4 jobs · 1 failed · about 1:42 left/)).toBeTruthy();
    expect(screen.getByText("measuring 2/3")).toBeTruthy(); // the core's phase text, as it is
    expect(screen.getByText("This page uses the GPU too: you can close it, the measurement goes on.")).toBeTruthy();
    expect(screen.getByRole("list", { name: "Steps" }).textContent).toContain("50 %");
  });

  it("reads the job list with --jobs and marks the running job", async () => {
    const calls = mockServer(server);
    show("20261204_100000", 100000);
    const jobs = (await screen.findByRole("heading", { name: "Jobs" })).closest("section") as HTMLElement;
    await within(jobs).findByText("qwen3-1.7b / cpu-t8");
    expect(calls.some((c) => c.query.get("jobs") === "true")).toBe(true);
    const rows = within(jobs).getAllByRole("row").slice(1).map((r) => r.textContent);
    expect(rows[0]).toContain("timeout");
    expect(rows[2]).toContain("running");
    expect(rows[3]).toContain("–");
  });

  it("shows the latest results newest first, with decode speed, VRAM and the near-limit mark", async () => {
    mockServer(server);
    show("20261204_100000", 100000);
    const latest = (await screen.findByRole("heading", { name: "Latest results" })).closest("section") as HTMLElement;
    const rows = within(latest).getAllByRole("row").slice(1).map((r) => r.textContent ?? "");
    expect(rows[0]).toContain("38.9");
    expect(rows[0]).toContain("6020");
    expect(within(latest).getByLabelText("near the VRAM limit")).toBeTruthy();
    expect(rows[1]).toContain("timeout");
  });

  it("shows the lines of the log", async () => {
    mockServer(server);
    show("20261204_100000", 100000);
    const log = await screen.findByLabelText("Log");
    await waitFor(() => expect(log.textContent).toContain("10:31:02 pause requested (cli)"));
  });
});

describe("Measure, agent in a sequence", () => {
  const server = (c: Call): Answer | undefined => {
    if (c.path === "/runs/20261204_110000/status") return { body: AGENT };
    if (c.path === "/runs/20261204_110000/log") return { status: 404, body: { ...SV, error: { message: "run has no log" } } };
  };

  it("shows where the run is, the latest attempts with the harness status and the sequence", async () => {
    mockServer(server);
    show("20261204_110000", 100000);
    expect(await screen.findByRole("heading", { level: 1, name: "Measure · agent" })).toBeTruthy();
    expect(screen.getByText(/Model 1 \/ 2 qwen3-1.7b · task chain-2 · repeat 2/)).toBeTruthy();
    expect(screen.getByText("3 / 8 attempts")).toBeTruthy();
    const latest = screen.getByRole("heading", { name: "Latest attempts" }).closest("section") as HTMLElement;
    const rows = within(latest).getAllByRole("row").slice(1).map((r) => r.textContent ?? "");
    expect(rows[0]).toContain("chain-2#1");
    expect(rows[1]).toContain("finished"); // the harness status, not a pass
    expect(within(latest).getByText("only the latest 2; every attempt in the Evaluate view")).toBeTruthy();
    expect(screen.getByRole("link", { name: "20261204_105900" }).getAttribute("href")).toBe("/runs/20261204_105900");
    expect(screen.getByRole("link", { name: /other part: sweep 20261204_105901/ }).getAttribute("href")).toBe("/runs/20261204_105901");
    expect(screen.queryByText(/requested by/)).toBeNull();
  });

  it("WEB-160: gives the reason of the sequence, for example why it was closed", async () => {
    mockServer((c) => c.path === "/runs/20261204_110000/status"
      ? { body: { ...AGENT, state: "stopped", alive: false, sequence: { ...AGENT.sequence, state: "closed", alive: false,
        phase: "closed", reason: "measured again" } } }
      : server(c));
    show("20261204_110000", 100000);
    expect(await screen.findByText("· measured again")).toBeTruthy();
  });

  it("says when the run has no log of its own", async () => {
    mockServer(server);
    show("20261204_110000", 100000);
    expect(await screen.findByText("This run has no log of its own.")).toBeTruthy();
  });
});

describe("Measure, finished and refused", () => {
  it("a finished run has no close note and its log is read once", async () => {
    const done = { ...SWEEP, state: "done", alive: false, finished: true, requested: null, current: null };
    const calls = mockServer((c) => {
      if (c.path.endsWith("/status")) return { body: done };
      if (c.path.endsWith("/log")) return { body: { ...LOG, run: done.run } };
    });
    show(done.run, 30);
    await screen.findByText("10:31:02 pause requested (cli)", { exact: false });
    await new Promise((r) => setTimeout(r, 200));
    expect(calls.filter((c) => c.path.endsWith("/log"))).toHaveLength(1);
    expect(screen.queryByText(/you can close it/)).toBeNull();
    expect(screen.queryByText(/about .* left/)).toBeNull();
  });

  it("WEB-80: a finished run links its Evaluate view; an active or resumable one does not", async () => {
    const done = { ...SWEEP, state: "done", alive: false, finished: true, requested: null, current: null };
    mockServer((c) => c.path.endsWith("/status") ? { body: done } : undefined);
    show(done.run, 100000);
    expect(await screen.findByText("This run has finished; its results are in the Evaluate view.")).toBeTruthy();
    expect(screen.getByRole("link", { name: /Open the Evaluate view/ }).getAttribute("href")).toBe(`/runs/${done.run}/evaluate`);
    vi.unstubAllGlobals();
    for (const st of [SWEEP, { ...done, state: "paused" }]) {
      mockServer((c) => c.path.endsWith("/status") ? { body: st } : undefined);
      const view = show(st.run, 100000);
      await within(view.container).findByRole("heading", { level: 1, name: "Measure · sweep" });
      expect(within(view.container).queryByRole("link", { name: /Open the Evaluate view/ })).toBeNull();
      view.unmount();
      vi.unstubAllGlobals();
    }
  });

  it("WEB-81: an agent run recorded without attempts says so instead of 'nothing finished yet'", async () => {
    const old = { ...SV, run: "20261127_022416", kind: "agent", state: "done", alive: false, gone: false, finished: true,
      requested: null, total: null, attempts_done: null, attempts_total: null, last_attempts: [], current: null };
    mockServer((c) => c.path.endsWith("/status") ? { body: old } : undefined);
    show(old.run, 100000);
    expect(await screen.findByText("The state of this run lists no finished attempt.")).toBeTruthy();
    expect(screen.queryByText("Nothing finished yet.")).toBeNull();
    expect(screen.getByRole("link", { name: /Open the Evaluate view/ }).getAttribute("href")).toBe(`/runs/${old.run}/evaluate`);
  });

  it("WEB-81: an active run with nothing finished says 'nothing finished yet'", async () => {
    mockServer((c) => c.path.endsWith("/status") ? { body: { ...AGENT, sequence: undefined, last_attempts: [] } } : undefined);
    show(AGENT.run, 100000);
    expect(await screen.findByText("Nothing finished yet.")).toBeTruthy();
  });

  it("an unknown run shows the refusal of the command line", async () => {
    mockServer((c) => c.path.endsWith("/status")
      ? { status: 409, body: { ...SV, error: { message: "no run 19990101_000000 (see `bench runs`)", code: 2 } } } : undefined);
    show("19990101_000000");
    expect(await screen.findByText(/no run 19990101_000000/)).toBeTruthy();
  });
});

describe("log panel scrolling (WEB-48, WEB-49, WEB-57)", () => {
  /** A box of 100 px showing lines of 20 px; scrollTop is kept as the browser would. */
  function geometry(el: HTMLElement) {
    let top = 0;
    Object.defineProperty(el, "clientHeight", { configurable: true, get: () => 100 });
    Object.defineProperty(el, "scrollHeight", { configurable: true, get: () => (el.textContent ?? "").split("\n").length * 20 });
    Object.defineProperty(el, "scrollTop", { configurable: true, get: () => top, set: (v: number) => { top = Math.min(v, el.scrollHeight - 100); } });
    return { top: () => top, lines: () => (el.textContent ?? "").split("\n").length };
  }

  it("follows new lines at the end, keeps the place when scrolled up, counts new lines and goes back to the end", async () => {
    let n = 0;
    mockServer((c) => {
      if (c.path.endsWith("/status")) return { body: c.query.get("jobs") === "true" ? SWEEP_JOBS : SWEEP };
      if (c.path.endsWith("/log")) {
        n += 1;
        return { body: { ...SV, run: SWEEP.run, offset: n * 10, size: n * 10, lines: [`line ${n}`] } };
      }
    });
    show(SWEEP.run, 30);
    const el = await screen.findByLabelText("Log");
    const box = geometry(el);
    // WEB-57: at the end, each new line is scrolled into view
    await waitFor(() => expect(box.lines()).toBeGreaterThanOrEqual(8));
    await waitFor(() => expect(box.top()).toBe(el.scrollHeight - 100));
    // WEB-48: scrolled up, new lines do not move the box
    el.scrollTop = 0;
    fireEvent.scroll(el);
    const before = box.lines();
    await waitFor(() => expect(box.lines()).toBeGreaterThanOrEqual(before + 3));
    expect(box.top()).toBe(0);
    // WEB-49: the number of new lines, with a button to the last line
    const button = await screen.findByRole("button", { name: /new lines: to the last line/ });
    expect(Number(/(\d+) new lines/.exec(button.textContent ?? "")?.[1])).toBeGreaterThanOrEqual(3);
    fireEvent.click(button);
    expect(box.top()).toBe(el.scrollHeight - 100);
    expect(screen.queryByRole("button", { name: /to the last line/ })).toBeNull();
  });
});

describe("log tail", () => {
  it("keeps the last lines only", () => {
    expect(keepLast(["a", "b"], ["c", "d"], 3)).toEqual(["b", "c", "d"]);
  });

  it("jumps to the end of a long log and drops the line that may be cut", async () => {
    const size = TAIL_BYTES * 3;
    const calls = mockServer((c) => {
      if (c.path.endsWith("/status")) return { body: { ...SWEEP, alive: false, finished: true, state: "done", current: null, requested: null } };
      if (c.path.endsWith("/log")) {
        const offset = Number(c.query.get("offset"));
        return offset === 0
          ? { body: { ...LOG, offset: 1000, size, lines: ["first line"] } }
          : { body: { ...LOG, offset: size, size, lines: ["cut line", "last line"] } };
      }
    });
    show(SWEEP.run, 100000);
    const log = await screen.findByLabelText("Log");
    await waitFor(() => expect(log.textContent).toBe("last line"));
    expect(calls.filter((c) => c.path.endsWith("/log")).map((c) => c.query.get("offset"))).toEqual(["0", String(size - TAIL_BYTES)]);
  });
});
