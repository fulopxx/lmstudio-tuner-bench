// Step E5a against a mocked server: `/runs/:run` opens the Measure or the Evaluate view (WEB-65), the step bar links
// both views of the run (WEB-66), the Evaluate view passes the weighting to the command line (WEB-67), shows the
// recommendations (WEB-68) and the jobs left out of the ranking (WEB-69), and reads once and again on "Refresh" (WEB-70).
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter, Route, Routes, useLocation } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { Providers } from "../../App";
import type { StatusDoc } from "../../api/types";
import { RunRoute, targetOf } from "../run/RunRoute";
import { categoryColumns, heatStep } from "./AgentEvaluate";
import { EvaluateView } from "./EvaluateView";
import { paretoOption, sizeOf, type ChartColors } from "./ParetoChart";
import { failedJobs, tokens } from "./SweepEvaluate";

type Answer = { status?: number; body: unknown };
type Call = { path: string; query: URLSearchParams };
const SV = { schema_version: 1 };
const RUN = "20261126_083114";

const DONE: StatusDoc = { ...SV, run: RUN, kind: "sweep", state: "done", alive: false, gone: false, finished: true };
const st = (extra: Partial<StatusDoc>): StatusDoc => ({ ...DONE, ...extra });

const EVAL = {
  ...SV, run: RUN, in_tokens: 2000, out_tokens: 500, text: "# Evaluation", path: "report/eval.md",
  recommendations: [
    { model: "qwen3-8b", ctx: 8192, candidates: 2, alternative: "", config: "ctx8k-q8-b512", kv: "q8_0", offload: 1,
      batch: 512, prompt: 1268.4, decode: 42.68, est_s: 13.3, flags: [] },
    { model: "qwen2.5-coder-14b", ctx: 8192, candidates: 3, alternative: "ctx8k-q8-off75", config: "ctx8k-q8", kv: "q8_0",
      offload: 1, batch: 2048, prompt: 58.9, decode: 3.18, est_s: 191.2, flags: ["spill?"] },
  ],
  analysis: {
    "qwen3-8b": [
      { config: "ctx8k-q8-b512", status: "ok", ctx: 8192, kv: "q8_0", offload: 1, batch: 512, flash: true, prompt: 1268.4,
        decode: 42.68, vram_peak: 5898, est_s: 13.3, flags: [], pareto: true },
      { config: "ctx8k-f16", status: "timeout", ctx: 8192, kv: "f16", offload: 1, batch: 2048, flash: true, prompt: null,
        decode: null, vram_peak: null, est_s: null, flags: [], pareto: false },
    ],
    "qwen2.5-coder-14b": [
      { config: "ctx8k-q8", status: "ok", ctx: 8192, kv: "q8_0", offload: 1, batch: 2048, flash: true, prompt: 58.9,
        decode: 3.18, vram_peak: 7971, est_s: 191.2, flags: ["spill?"], pareto: true },
    ],
  },
};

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

function Where() {
  return <p data-testid="where">{useLocation().pathname}</p>;
}

function show(path: string) {
  return render(
    <Providers>
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/runs/:run" element={<RunRoute />} />
          <Route path="/runs/:run/measure" element={<Where />} />
          <Route path="/runs/:run/evaluate" element={<EvaluateView />} />
        </Routes>
      </MemoryRouter>
    </Providers>,
  );
}

afterEach(() => vi.unstubAllGlobals());

describe("WEB-65: the view a run opens in", () => {
  it("an active run opens in the Measure view", () => {
    expect(targetOf(st({ state: "running", alive: true }), RUN)).toBe(`/runs/${RUN}/measure`);
    expect(targetOf(st({ kind: "agent", state: "running", alive: true }), RUN)).toBe(`/runs/${RUN}/measure`);
  });
  it("a sweep that can be resumed opens in the Measure view", () => {
    for (const state of ["paused", "stopped", "aborted"] as const) {
      expect(targetOf(st({ state }), RUN)).toBe(`/runs/${RUN}/measure`);
    }
    expect(targetOf(st({ state: "running", gone: true }), RUN)).toBe(`/runs/${RUN}/measure`);
  });
  it("a finished or closed run, and an agent run that is not active, open in the Evaluate view", () => {
    expect(targetOf(st({ state: "done" }), RUN)).toBe(`/runs/${RUN}/evaluate`);
    expect(targetOf(st({ state: "closed" }), RUN)).toBe(`/runs/${RUN}/evaluate`);
    expect(targetOf(st({ kind: "agent", state: "stopped" }), RUN)).toBe(`/runs/${RUN}/evaluate`);
  });
  it("a sequence opens its current part; a part not started yet opens the Measure view of the sequence", () => {
    const seq = { run: "20261204_105900", state: "running" as const, phase: "agent", alive: true, gone: false };
    expect(targetOf(st({ run: "20261204_110000", kind: "agent", alive: true, state: "running", sequence: seq }), seq.run))
      .toBe("/runs/20261204_110000/measure");
    expect(targetOf(st({ run: null, kind: null, sequence: seq }), seq.run)).toBe(`/runs/${seq.run}/measure`);
  });
  it("/runs/:run reads the state of the run and opens the chosen view", async () => {
    mockServer((c) => (c.path === `/runs/${RUN}/status` ? { body: st({ state: "paused" }) } : undefined));
    show(`/runs/${RUN}`);
    expect((await screen.findByTestId("where")).textContent).toBe(`/runs/${RUN}/measure`);
  });
});

describe("Evaluate view of a sweep", () => {
  const server = (c: Call): Answer | undefined => {
    if (c.path === `/runs/${RUN}/status`) return { body: DONE };
    if (c.path === `/runs/${RUN}/evaluation`) {
      const i = c.query.get("in_tokens");
      const o = c.query.get("out_tokens");
      return { body: i ? { ...EVAL, in_tokens: Number(i), out_tokens: Number(o) } : EVAL };
    }
  };

  it("WEB-66: links Measure and Evaluate of the same run in the step bar", async () => {
    mockServer(server);
    show(`/runs/${RUN}/evaluate`);
    expect(await screen.findByRole("heading", { level: 1, name: "Evaluate · sweep" })).toBeTruthy();
    const steps = screen.getByRole("list", { name: "Steps" });
    expect(within(steps).getByRole("link", { name: "Measure" }).getAttribute("href")).toBe(`/runs/${RUN}/measure`);
    expect(within(steps).queryByRole("link", { name: "Evaluate" })).toBeNull(); // the active step is no link
  });

  it("WEB-70: reads once, and again on Refresh", async () => {
    const calls = mockServer(server);
    show(`/runs/${RUN}/evaluate`);
    await screen.findByRole("heading", { name: "Recommendations" });
    const evals = () => calls.filter((c) => c.path.endsWith("/evaluation")).length;
    await new Promise((r) => setTimeout(r, 100));
    expect(evals()).toBe(1);
    fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
    await waitFor(() => expect(evals()).toBe(2));
  });

  it("WEB-67: the weighting fields start from the document and are passed to the command line", async () => {
    const calls = mockServer(server);
    show(`/runs/${RUN}/evaluate`);
    const inField = (await screen.findByDisplayValue("2000")) as HTMLInputElement;
    expect(calls[calls.length - 1].query.has("in_tokens")).toBe(false); // the first reading uses the defaults
    fireEvent.change(inField, { target: { value: "8000" } });
    fireEvent.change(screen.getByDisplayValue("500"), { target: { value: "200" } });
    fireEvent.click(screen.getByRole("button", { name: "Recalculate" }));
    await waitFor(() => {
      const last = calls.filter((c) => c.path.endsWith("/evaluation")).pop();
      expect(last?.query.get("in_tokens")).toBe("8000");
      expect(last?.query.get("out_tokens")).toBe("200");
    });
    expect(await screen.findByText("for 8000 input + 200 output tokens")).toBeTruthy();
  });

  it("WEB-67: a token count that is not a positive whole number cannot be sent", async () => {
    mockServer(server);
    show(`/runs/${RUN}/evaluate`);
    fireEvent.change(await screen.findByDisplayValue("2000"), { target: { value: "-5" } });
    expect((screen.getByRole("button", { name: "Recalculate" }) as HTMLButtonElement).disabled).toBe(true);
    expect([tokens("12"), tokens(" 7 "), tokens("0"), tokens("1.5"), tokens("x"), tokens("")]).toEqual([12, 7, null, null, null, null]);
  });

  it("WEB-68: shows the recommendation per model and context length, with flags and the alternative", async () => {
    mockServer(server);
    show(`/runs/${RUN}/evaluate`);
    const panel = (await screen.findByRole("heading", { name: "Recommendations" })).closest("section") as HTMLElement;
    const rows = within(panel).getAllByRole("row").slice(1).map((r) => r.textContent ?? "");
    expect(rows).toHaveLength(2);
    expect(rows[0]).toContain("ctx8k-q8-b512");
    expect(rows[0]).toContain("13.3");
    expect(rows[1]).toContain("spill?");
    expect(rows[1]).toContain("ctx8k-q8-off75");
  });

  it("WEB-69: names the jobs that did not finish ok", async () => {
    mockServer(server);
    show(`/runs/${RUN}/evaluate`);
    const banner = await screen.findByText(/1 jobs did not finish ok/);
    expect(banner.parentElement?.textContent).toContain("qwen3-8b / ctx8k-f16");
    expect(banner.parentElement?.textContent).toContain("timeout");
    expect(failedJobs(EVAL.analysis).map((f) => f.row.config)).toEqual(["ctx8k-f16"]);
  });

  it("shows every configuration of each model in a folded table", async () => {
    mockServer(server);
    show(`/runs/${RUN}/evaluate`);
    const panel = (await screen.findByRole("heading", { name: "All configurations" })).closest("section") as HTMLElement;
    expect(panel.querySelectorAll("details")).toHaveLength(2);
    expect(within(panel).getByText(/2 configurations/)).toBeTruthy();
  });
});

describe("WEB-72: the Pareto chart", () => {
  const C: ChartColors = { front: "#f00", other: "#0f0", text: "#000", muted: "#555", grid: "#eee", surface: "#fff" };
  const T = { front: "front", other: "other", x: "VRAM", y: "s", ctx: "context", kv: "KV", offload: "offload", flags: "flags",
    seconds: "s", mib: "MiB" };
  const row = (config: string, ctx: number, vram: number | null, est: number | null, pareto: boolean) => ({
    config, status: est === null ? "timeout" : "ok", ctx, kv: "q8_0", offload: 1, batch: 512, prompt: 100, decode: 10,
    vram_peak: vram, est_s: est, flags: [], pareto });
  const ROWS = [row("a", 8192, 7000, 10, true), row("b", 16384, 5000, 20, true), row("c", 8192, 7500, 25, false),
    row("d", 4096, null, null, false)];

  it("draws the front of the core, sorted by VRAM, and the other configurations apart", () => {
    const o = paretoOption(ROWS, C, T);
    const [line, front, other] = o.series;
    expect(line.data).toEqual([[5000, 20], [7000, 10]]);
    expect(front.data.map((d) => (d as { row: { config: string } }).row.config)).toEqual(["b", "a"]);
    expect(other.data.map((d) => (d as { row: { config: string } }).row.config)).toEqual(["c"]); // "d" has no place
    expect(front.itemStyle?.color).toBe("#f00");
    expect(other.itemStyle?.color).toBe("#0f0");
  });

  it("does not compute a front of its own: an entry without pareto is not on it", () => {
    const o = paretoOption([row("x", 8192, 1000, 1, false), row("y", 8192, 9000, 99, true)], C, T);
    expect(o.series[0].data).toEqual([[9000, 99]]);
  });

  it("sizes the points by the context length, at least 8 px", () => {
    const size = sizeOf(ROWS);
    expect([size(4096), size(8192), size(16384)]).toEqual([8, 11, 14]);
  });

  it("escapes the names in the tooltip", () => {
    const o = paretoOption([row("<b>x</b>", 8192, 1000, 1, true)], C, T);
    const html = o.tooltip.formatter({ data: { row: row("<b>x</b>", 8192, 1000, 1, true) } });
    expect(html).toContain("&lt;b&gt;x&lt;/b&gt;");
    expect(html).not.toContain("<b>x</b>");
  });
});

describe("Evaluate view of a sweep: chart and table view", () => {
  const server = (c: Call): Answer | undefined => {
    if (c.path === `/runs/${RUN}/status`) return { body: DONE };
    if (c.path === `/runs/${RUN}/evaluation`) return { body: EVAL };
  };

  it("WEB-72: opens the chart on the model of the first recommendation and offers every model", async () => {
    mockServer(server);
    show(`/runs/${RUN}/evaluate`);
    const panel = (await screen.findByRole("heading", { name: "Peak VRAM and estimated time" })).closest("section") as HTMLElement;
    const select = within(panel).getByRole("combobox") as HTMLSelectElement;
    expect(select.value).toBe("qwen3-8b");
    expect([...select.options].map((o) => o.value)).toEqual(["qwen3-8b", "qwen2.5-coder-14b"]);
    expect(within(panel).getByText(/1 configurations without an estimate or a VRAM peak are not drawn/)).toBeTruthy();
    fireEvent.change(select, { target: { value: "qwen2.5-coder-14b" } });
    expect(within(panel).queryByText(/not drawn/)).toBeNull();
  });

  it("WEB-73: the detailed table marks the configurations on the front", async () => {
    mockServer(server);
    show(`/runs/${RUN}/evaluate`);
    const panel = (await screen.findByRole("heading", { name: "All configurations" })).closest("section") as HTMLElement;
    const rows = within(panel).getAllByRole("row").map((r) => r.textContent ?? "");
    expect(rows.find((r) => r.includes("ctx8k-q8-b512"))).toMatch(/front$/);
    expect(rows.find((r) => r.includes("ctx8k-f16"))).not.toMatch(/front$/);
  });
});

describe("Evaluate view of an agent run", () => {
  const AGENT_RUN = "20261127_022416";
  const failure = (task: string, attempt: number, category: string, subcode: string | null, silent = false) =>
    ({ task, attempt, category, subcode, silent, seq: 3, rule: "answer_checks_failed" });
  const model = (passed: number, attempts: number, categories: Record<string, number>, failures: unknown[], extra = {}) => ({
    attempts, passed, pass_rate: passed / attempts, wilson95: [0.8, 0.95], pass_hat_k: 0.85, k: 5, failed: attempts - passed,
    silent: 1, infra: 0, median_rounds: 2, median_seconds: 7.3, categories, mitigations: {
      wrong_result: "ask the model to quote the tool result", format_invalid: "check the chat template" },
    notes: [], longest_reliable_chain: { length: 3, threshold: 0.8 }, failures, ...extra,
  });
  const REPORT = {
    ...SV, runs: [AGENT_RUN], text: "# Agent report", path: null,
    data: {
      taxonomy_version: 1,
      models: {
        "qwen3-8b": model(18, 20, { wrong_result: 2 }, [failure("chain-4b", 1, "wrong_result", "gave_up", true),
          failure("chain-4b", 2, "wrong_result", "gave_up")]),
        "coder-7b": model(3, 20, { format_invalid: 15, wrong_result: 2 }, [
          ...Array.from({ length: 15 }, (_, i) => failure(`t${i}`, 1, "format_invalid", null)),
          failure("x", 1, "wrong_result", "wrong_value"), failure("y", 1, "wrong_result", "wrong_value")],
        { notes: ["15 of 17 failures are format_invalid"] }),
      },
    },
  };
  const AGENT_DONE = { ...DONE, run: AGENT_RUN, kind: "agent" };
  const server = (c: Call): Answer | undefined => {
    if (c.path === `/runs/${AGENT_RUN}/status`) return { body: AGENT_DONE };
    if (c.path === `/agent-runs/${AGENT_RUN}/report`) return { body: REPORT };
  };

  it("WEB-77: shows per model the pass rate with its 95 % interval, pass^k, silent and infra failures", async () => {
    const calls = mockServer(server);
    show(`/runs/${AGENT_RUN}/evaluate`);
    const panel = (await screen.findByRole("heading", { name: "Models" })).closest("section") as HTMLElement;
    const rows = within(panel).getAllByRole("row").slice(1).map((r) => r.textContent ?? "");
    expect(rows[0]).toContain("qwen3-8b");
    expect(rows[0]).toContain("90 %");
    expect(rows[0]).toContain("18 / 20");
    expect(rows[0]).toContain("85 %");
    expect(within(panel).getAllByRole("img", { name: "pass rate 90 %, 95 % interval 80 % to 95 %" })).toHaveLength(1);
    expect(within(panel).getByText(/15 of 17 failures are format_invalid/)).toBeTruthy();
    expect(calls.filter((c) => c.path.endsWith("/report"))).toHaveLength(1); // WEB-70: read once
  });

  it("WEB-78: a heat table of the categories, the most frequent first, with the count in every cell", async () => {
    mockServer(server);
    show(`/runs/${AGENT_RUN}/evaluate`);
    const panel = (await screen.findByRole("heading", { name: "Failure categories" })).closest("section") as HTMLElement;
    const head = within(panel).getAllByRole("columnheader").map((h) => h.textContent);
    expect(head).toEqual(["model", "format_invalid", "wrong_result"]);
    const cells = within(panel).getAllByRole("button").map((b) => b.textContent);
    expect(cells).toEqual(["0", "2", "15", "2"]); // the zero is shown too
    expect(within(panel).getByRole("button", { name: "coder-7b, format_invalid: 15 failures; show them" })
      .closest("td")?.className).toContain("h4");
    expect([heatStep(0, 15), heatStep(1, 15), heatStep(4, 15), heatStep(15, 15)]).toEqual([0, 1, 3, 4]);
    expect([heatStep(1, 149), heatStep(10, 149), heatStep(14, 149), heatStep(149, 149)]).toEqual([1, 2, 3, 4]); // log scale
    expect(categoryColumns(REPORT.data.models as never)).toEqual(["format_invalid", "wrong_result"]);
  });

  it("WEB-79: filters the failures by model and category, also from a cell of the heat table", async () => {
    mockServer(server);
    show(`/runs/${AGENT_RUN}/evaluate`);
    const list = (await screen.findByRole("heading", { name: "Failures" })).closest("section") as HTMLElement;
    expect(within(list).getByText("19 shown")).toBeTruthy();
    const [modelSelect, categorySelect] = within(list).getAllByRole("combobox");
    fireEvent.change(categorySelect, { target: { value: "wrong_result" } });
    expect(within(list).getByText("4 shown")).toBeTruthy();
    expect(within(list).getByText("Suggested mitigation: ask the model to quote the tool result")).toBeTruthy();
    fireEvent.change(modelSelect, { target: { value: "qwen3-8b" } });
    const rows = within(list).getAllByRole("row").slice(1).map((r) => r.textContent ?? "");
    expect(rows).toHaveLength(2);
    expect(rows[0]).toContain("chain-4b#1");
    expect(rows[0]).toContain("wrong_result/gave_up");
    expect(rows[0]).toContain("silent");
    fireEvent.click(screen.getByRole("button", { name: "coder-7b, format_invalid: 15 failures; show them" }));
    expect(within(list).getByText("15 shown")).toBeTruthy();
    expect((modelSelect as HTMLSelectElement).value).toBe("coder-7b");
  });
});
