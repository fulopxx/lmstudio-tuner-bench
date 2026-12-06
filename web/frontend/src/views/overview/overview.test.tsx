// The Overview of step E3 against a mocked server: polling of the active run (WEB-40), the close note (WEB-41), the
// version check (WEB-44), errors of the command line, the run list with its filters (decision Á1) and the machine
// check on request.
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { Providers } from "../../App";
import type { RunRow } from "../../api/types";
import { Overview } from "./Overview";
import { visibleRuns } from "./RunList";

type Answer = { status?: number; body: unknown };
const SV = { schema_version: 1 };

const IDLE = { ...SV, run: "20261203_065828", kind: "sweep", state: "done", alive: false, finished: true, total: 4, finished_jobs: 4 };
const RUNNING = { ...SV, run: "20261204_100000", kind: "agent", state: "running", alive: true, finished: false,
  attempts_done: 3, attempts_total: 12, current: { model: "qwen3-1.7b", n: 1 } };
const RUNS: RunRow[] = [
  { run: "20261126_011344", kind: "sweep", state: "unknown", alive: false, started: "2026-11-26T01:13:44", done: 4, total: null, closed_from: null, parent: null },
  { run: "20261203_065827", kind: "sequence", state: "done", alive: false, started: "2026-12-03T06:58:27", done: 2, total: 2, closed_from: null, parent: null },
  { run: "20261203_065828", kind: "sweep", state: "done", alive: false, started: "2026-12-03T06:58:28", done: 4, total: 4, closed_from: null, parent: "20261203_065827" },
];

function mockServer(routes: Record<string, Answer | (() => Answer)>) {
  const calls: string[] = [];
  vi.stubGlobal("fetch", vi.fn(async (url: string) => {
    const path = url.replace("/api/v1", "").split("?")[0];
    calls.push(path);
    const a = routes[path];
    const answer = typeof a === "function" ? a() : a ?? { status: 404, body: { ...SV, error: { message: "no route" } } };
    return new Response(JSON.stringify(answer.body), { status: answer.status ?? 200 });
  }));
  return calls;
}

function show(pollMs = 40) {
  return render(
    <Providers>
      <MemoryRouter><Overview pollMs={pollMs} /></MemoryRouter>
    </Providers>,
  );
}

afterEach(() => vi.unstubAllGlobals());

describe("Overview", () => {
  it("WEB-40: asks for the active run again and again while it is open", async () => {
    const calls = mockServer({ "/runs/current": { body: RUNNING }, "/runs": { body: { ...SV, runs: RUNS } } });
    show();
    await waitFor(() => expect(calls.filter((c) => c === "/runs/current").length).toBeGreaterThanOrEqual(3));
  });

  it("WEB-150: offers a control that opens the Plan step", async () => {
    mockServer({ "/runs/current": { body: IDLE }, "/runs": { body: { ...SV, runs: RUNS } } });
    show();
    expect((await screen.findByRole("link", { name: /New measurement/ })).getAttribute("href")).toBe("/plan");
  });

  it("WEB-41: shows the active run with progress and the note that the page may be closed", async () => {
    mockServer({ "/runs/current": { body: RUNNING }, "/runs": { body: { ...SV, runs: RUNS } } });
    show();
    expect(await screen.findByText(/3 \/ 12 attempts · 25 %/)).toBeTruthy();
    expect(screen.getByText("You can close this page: the run goes on without it.")).toBeTruthy();
    expect(screen.getByRole("link", { name: /Open measurement/ }).getAttribute("href")).toBe("/runs/20261204_100000/measure");
    expect((screen.getByRole("button", { name: /Check the machine/ }) as HTMLButtonElement).disabled).toBe(true);
  });

  it("says when no run is active, without the close note", async () => {
    mockServer({ "/runs/current": { body: IDLE }, "/runs": { body: { ...SV, runs: RUNS } } });
    show();
    expect(await screen.findByText("No active run.")).toBeTruthy();
    expect(screen.queryByText(/You can close this page/)).toBeNull();
  });

  it("WEB-44: an unknown document version shows an error instead of the data", async () => {
    mockServer({ "/runs/current": { body: { ...IDLE, schema_version: 2 } }, "/runs": { body: { ...SV, runs: RUNS } } });
    show();
    expect(await screen.findByText(/\/runs\/current: this document has an unknown version \(schema_version 2\)/)).toBeTruthy();
    expect(screen.queryByText("No active run.")).toBeNull();
  });

  it("shows a refusal of the command line with its message", async () => {
    mockServer({
      "/runs/current": { body: IDLE },
      "/runs": { status: 409, body: { ...SV, error: { message: "could not read state/runs", code: 2 } } },
    });
    show();
    expect(await screen.findByText("/runs: could not read state/runs")).toBeTruthy();
  });

  it("lists the runs newest first, with the sequence of a run", async () => {
    mockServer({ "/runs/current": { body: IDLE }, "/runs": { body: { ...SV, runs: RUNS } } });
    show();
    await screen.findByText("20261203_065828");
    const ids = screen.getAllByRole("row").slice(1).map((r) => r.querySelector("td")?.textContent);
    expect(ids).toEqual(["20261203_065828", "20261203_065827", "20261126_011344"]);
    expect(screen.getByText(/in sequence 20261203_065827/)).toBeTruthy();
    fireEvent.click(screen.getByRole("checkbox", { name: "runs of unknown state" }));
    expect(screen.queryByText("20261126_011344")).toBeNull();
  });

  it("checks the machine only on request", async () => {
    const calls = mockServer({
      "/runs/current": { body: IDLE },
      "/runs": { body: { ...SV, runs: RUNS } },
      "/machine/check": { body: { ...SV, ready: true, findings: [
        { check: "lms", level: "ok", detail: "" }, { check: "runtime", level: "warn", detail: "" }] } },
    });
    show(100000);
    await screen.findByText("No active run.");
    expect(calls).not.toContain("/machine/check");
    fireEvent.click(screen.getByRole("button", { name: /Check the machine/ }));
    expect(await screen.findByText("Ready for a run.")).toBeTruthy();
    expect(screen.getByText("1 warnings")).toBeTruthy();
  });

  it("WEB-99: the machine panel links the Machine view", async () => {
    mockServer({ "/runs/current": { body: IDLE }, "/runs": { body: { ...SV, runs: RUNS } } });
    show(100000);
    await screen.findByText("No active run.");
    expect(screen.getByRole("link", { name: /Machine details/ }).getAttribute("href")).toBe("/machine");
  });
});

describe("machine in short", () => {
  it("names the failed checks first, then the warnings, with the core's text; ok checks only as a count", async () => {
    mockServer({
      "/runs/current": { body: IDLE },
      "/runs": { body: { ...SV, runs: RUNS } },
      "/machine/check": { body: { ...SV, ready: false, findings: [
        { check: "loaded_models", level: "warn", detail: "'bench-sweep' left over from an earlier run; the next run unloads it" },
        { check: "lms", level: "ok", detail: "lms found" },
        { check: "gpu_util_pct", level: "fail", detail: "GPU 80% busy (> 30%): close GPU-heavy apps" },
        { check: "free_vram_mib", level: "fail", detail: "only 1200 MiB VRAM free (< 3500): game or GPU app running?" },
      ] } },
    });
    show(100000);
    await screen.findByText("No active run.");
    fireEvent.click(screen.getByRole("button", { name: /Check the machine/ }));
    const list = await screen.findByRole("list", { name: "Failed and warning checks" });
    const items = within(list).getAllByRole("listitem").map((li) => li.textContent ?? "");
    expect(items).toHaveLength(3);
    expect(items[0]).toContain("GPU 80% busy");
    expect(items[1]).toContain("only 1200 MiB VRAM free");
    expect(items[2]).toContain("left over from an earlier run");
    expect(screen.queryByText(/lms found/)).toBeNull();
    expect(screen.getByText("Not ready for a run.")).toBeTruthy();
  });

  it("lists nothing when every check is ok", async () => {
    mockServer({
      "/runs/current": { body: IDLE },
      "/runs": { body: { ...SV, runs: RUNS } },
      "/machine/check": { body: { ...SV, ready: true, findings: [{ check: "lms", level: "ok", detail: "" }] } },
    });
    show(100000);
    await screen.findByText("No active run.");
    fireEvent.click(screen.getByRole("button", { name: /Check the machine/ }));
    await screen.findByText("Ready for a run.");
    expect(screen.queryByRole("list", { name: "Failed and warning checks" })).toBeNull();
  });
});

describe("run list length (WEB-58)", () => {
  const many = (count: number): RunRow[] => Array.from({ length: count }, (_, i) => ({
    ...RUNS[1], run: `20261201_${String(100000 + i)}`, started: "2026-12-01T10:00:00",
  }));

  it("up to 15 rows: no scrolling box", async () => {
    mockServer({ "/runs/current": { body: IDLE }, "/runs": { body: { ...SV, runs: many(15) } } });
    show(100000);
    await screen.findByText("20261201_100014");
    expect(screen.queryByRole("region", { name: /the list scrolls/ })).toBeNull();
  });

  it("more than 15 rows: the list scrolls inside its panel and every row is there", async () => {
    mockServer({ "/runs/current": { body: IDLE }, "/runs": { body: { ...SV, runs: many(32) } } });
    show(100000);
    const box = await screen.findByRole("region", { name: "Runs, 32 rows; the list scrolls" });
    expect(box.className).toContain("scroll");
    expect(within(box).getAllByRole("row")).toHaveLength(33);
  });
});

describe("visibleRuns (decision Á1)", () => {
  it("shows unknown runs by default and filters by kind and state", () => {
    expect(visibleRuns(RUNS, "all", "all", true).map((r) => r.run)[0]).toBe("20261203_065828");
    expect(visibleRuns(RUNS, "all", "all", false).some((r) => r.state === "unknown")).toBe(false);
    expect(visibleRuns(RUNS, "sequence", "all", true).map((r) => r.kind)).toEqual(["sequence"]);
    expect(visibleRuns(RUNS, "all", "done", true)).toHaveLength(2);
  });
});
