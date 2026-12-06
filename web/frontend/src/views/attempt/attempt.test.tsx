// The attempt detail of step E6 against a mocked server: the header and the facts of `bench agent show` (WEB-82,
// WEB-85), the steps with the evidence marked (WEB-83), long texts opened on request (WEB-84) and the way from the
// failure list to the detail, its previous and next attempt and back to the same filtered list (WEB-86). The document
// is the answer of the real command line for run 20261127_022416, qwen3-8b, chain-4b-1, with shortened texts and three
// events added (an unreadable call, a failed result, a limit).
import { fireEvent, render, screen, within } from "@testing-library/react";
import { MemoryRouter, Route, Routes, useLocation } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { Providers } from "../../App";
import { EvaluateView } from "../evaluate/EvaluateView";
import { AttemptView, SHORT_CHARS } from "./AttemptView";
import RULES_FIXTURE from "../../../../fixtures/rules.json";
import { ruleTable, ruleText } from "./rules";

type Answer = { status?: number; body: unknown };
type Call = { path: string; query: URLSearchParams };
const SV = { schema_version: 1 };
const RUN = "20261127_022416";
const REASONING = "Okay, let's break down the user's question. ".repeat(20);

const SHOW = {
  ...SV, attempt: "chain-4b-1", mark: 4,
  row: {
    schema_version: 1, kind: "agent", run: RUN, model: "qwen3-8b", task: "chain-4b", attempt: 1, status: "done",
    passed: false, checks: { answer_contains: false, expected_calls: false }, tools_called: ["read_file"],
    primary: "incomplete_chain", subcode: null, level: "behavioural", evidence: { seq: 4, rule: "stopped_before_chain_end" },
    secondary: [{ category: "wrong_result", subcode: "gave_up", seq: 7, rule: "reported_error_without_retry" }],
    silent: false, flags: ["redundant_calls"], answer: "The refund status cannot be determined without the refund ID.",
    rounds: 2, tool_calls: 1, limits_hit: ["tool_timeout"], seconds: 22.446, error: null,
  },
  events: [
    { seq: 0, event: "task_start", contextLength: 8192, prompt: "refund.txt mentions an invoice. Was the refund paid out?",
      tools: ["read_file", "get_invoice", "get_order_status", "get_refund", "convert_currency"] },
    { seq: 1, event: "prediction", round: 0, duration_s: 14.992, text: REASONING, answer: "", reasoningChars: 3832,
      stopReason: "toolCalls", toolCalls: 2, toolCallFailures: [{ error: "Unterminated string" }] },
    { seq: 2, event: "tool_call", round: 0, call_seq: 0, parsed: true, name: "read_file", arguments: { path: "refund.txt" },
      known: true, valid: true, problems: [] },
    { seq: 3, event: "tool_result", round: 0, call_seq: 0, name: "read_file", ok: true, errorKind: null,
      content: "Refund request: invoice INV-2026-000902-Kp", truncated: false, bytes: 105 },
    { seq: 4, event: "prediction", round: 1, duration_s: 7.449, text: "", answer: "The refund status cannot be determined.",
      reasoningChars: 1668, stopReason: "eosFound", toolCalls: 0, toolCallFailures: [] },
    { seq: 5, event: "tool_call", round: 1, call_seq: 1, parsed: false, error: "Unterminated string in JSON", raw: "{\"order_id\": \"A-331" },
    { seq: 6, event: "limit_hit", limit: "tool_timeout", value: 2000, name: "get_order_status" },
    { seq: 7, event: "tool_result", round: 1, call_seq: 1, name: "read_file", ok: false, errorKind: "not_found",
      content: "error: file not found: contract.txt", truncated: false, bytes: 0 },
    { seq: 8, event: "task_end", status: "done", rounds: 2, seconds: 22.446 },
  ],
  expected_calls: [
    { name: "read_file", arguments: { path: { equals: "refund.txt" } } },
    { name: "get_refund", arguments: { refund_id: { one_of: ["RF-2Q7", "RF-2Q8"] }, note: { any: true } } },
  ],
  forbidden_tools: ["cancel_order"],
  rule_descriptions: {
    stopped_before_chain_end: "The model made part of the expected calls, then answered without calling further.",
    reported_error_without_retry: "A rule text the Hungarian table does not have.", // the English page shows it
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
  const l = useLocation();
  return <p data-testid="where">{l.pathname}{l.search}</p>;
}

function show(entry: string | { pathname: string; search: string; state: unknown }, lang: "en" | "hu" = "en") {
  return render(
    <Providers lang={lang}>
      <MemoryRouter initialEntries={[entry]}>
        <Routes>
          <Route path="/runs/:run/evaluate" element={<><EvaluateView /><Where /></>} />
          <Route path="/runs/:run/attempts/:attempt" element={<><AttemptView /><Where /></>} />
        </Routes>
      </MemoryRouter>
    </Providers>,
  );
}

afterEach(() => vi.unstubAllGlobals());

/** `bench rules --json` as the real command line answered it (web/fixtures/rules.json) */
const RULES = RULES_FIXTURE.stdout;
const showServer = (c: Call): Answer | undefined =>
  c.path === `/agent-runs/${RUN}/attempts/chain-4b-1` ? { body: SHOW } : c.path === "/rules" ? { body: RULES } : undefined;

describe("Attempt detail", () => {
  it("WEB-82: asks `bench agent show` with the model and shows the result of the attempt", async () => {
    const calls = mockServer(showServer);
    show(`/runs/${RUN}/attempts/chain-4b-1?model=qwen3-8b`);
    expect(await screen.findByRole("heading", { level: 1, name: "Attempt detail" })).toBeTruthy();
    expect(calls[0].query.get("model")).toBe("qwen3-8b");
    expect(await screen.findByText("chain-4b#1 · qwen3-8b")).toBeTruthy();
    expect(screen.getByText("failed").className).toContain("fail");
    expect(screen.getByText(/primary: incomplete_chain · secondary: wrong_result\/gave_up · 2 rounds · 22\.4 s/)).toBeTruthy();
    const why = screen.getByRole("heading", { name: "Why this category" }).closest("section") as HTMLElement;
    const facts = Object.fromEntries(within(why).getAllByRole("term").map((dt) => [dt.textContent, dt.nextElementSibling?.textContent]));
    expect(facts).toMatchObject({
      Status: "done", Category: "incomplete_chain", Level: "behavioural",
      Silent: "no", Flags: "redundant_calls", "Limits hit": "tool_timeout", "Tools called": "read_file",
    });
    expect(facts.Rule).toBe("stopped_before_chain_end · at step 4"
      + "The model made part of the expected calls, then answered without calling further.");
    expect(facts.Secondary).toBe("wrong_result/gave_up · reported_error_without_retry · at step 7"
      + "A rule text the Hungarian table does not have.");
  });

  it("WEB-83: lists every event in trace order and marks the evidence event in words, not by colour alone", async () => {
    mockServer(showServer);
    show(`/runs/${RUN}/attempts/chain-4b-1?model=qwen3-8b`);
    const steps = (await screen.findByRole("heading", { name: "Steps" })).closest("section") as HTMLElement;
    const items = within(steps).getAllByRole("listitem");
    expect(items.map((li) => li.querySelector(".seq")?.textContent)).toEqual(["0", "1", "2", "3", "4", "5", "6", "7", "8"]);
    expect(items[0].textContent).toContain("Task start · context 8192 · 5 tools offered");
    expect(items[1].textContent).toContain("Round 0 · model: toolCalls · 15.0 s · 2 calls · 3832 reasoning characters");
    expect(items[1].textContent).toContain("1 tool calls could not be read");
    expect(items[2].textContent).toContain('Tool call #0 read_file({"path":"refund.txt"})');
    expect(items[3].textContent).toContain("Result #0 ok · 105 bytes");
    expect(items[5].textContent).toContain("Not readable as a tool call: Unterminated string in JSON");
    expect(items[6].textContent).toContain("Limit hit: tool_timeout = 2000 get_order_status");
    expect(items[7].textContent).toContain("Result #1 not_found · 0 bytes");
    expect(items[8].textContent).toContain("Task end · done · 2 rounds · 22.4 s");
    const marked = items.filter((li) => li.getAttribute("aria-current") === "true");
    expect(marked).toEqual([items[4]]);
    expect(items[4].className).toContain("evidence");
    expect(items[4].textContent).toContain("Evidence of the category · rule stopped_before_chain_end");
    expect(items[7].textContent).toContain("Secondary finding: wrong_result/gave_up · rule reported_error_without_retry");
  });

  it("WEB-84: shortens a long text and shows it in full on request", async () => {
    mockServer(showServer);
    show(`/runs/${RUN}/attempts/chain-4b-1?model=qwen3-8b`);
    const button = await screen.findByRole("button", { name: `show all (${REASONING.length} characters)` });
    const text = button.parentElement?.querySelector("pre") as HTMLElement;
    expect(text.textContent).toHaveLength(SHORT_CHARS + 1); // with the ellipsis
    fireEvent.click(button);
    expect(text.textContent).toBe(REASONING);
    expect(screen.getByRole("button", { name: "show less" }).getAttribute("aria-expanded")).toBe("true");
  });

  it("WEB-85: shows the checks, the prompt, the offered tools and the answer", async () => {
    mockServer(showServer);
    show(`/runs/${RUN}/attempts/chain-4b-1?model=qwen3-8b`);
    const why = (await screen.findByRole("heading", { name: "Why this category" })).closest("section") as HTMLElement;
    const checks = within(why).getByText("Checks").nextElementSibling as HTMLElement;
    expect(within(checks).getAllByRole("listitem").map((li) => li.textContent)).toEqual(["fails answer_contains", "fails expected_calls"]);
    const task = screen.getByRole("heading", { name: "Task" }).closest("section") as HTMLElement;
    expect(within(task).getByText("refund.txt mentions an invoice. Was the refund paid out?")).toBeTruthy();
    expect(within(task).getByText("read_file, get_invoice, get_order_status, get_refund, convert_currency")).toBeTruthy();
    expect(within(task).getByText("The refund status cannot be determined without the refund ID.")).toBeTruthy();
  });

  it("WEB-87: a result points to its call: an arrow, the step of a call that is not right before it, both marked on hover", async () => {
    mockServer(showServer);
    show(`/runs/${RUN}/attempts/chain-4b-1?model=qwen3-8b`);
    const steps = (await screen.findByRole("heading", { name: "Steps" })).closest("section") as HTMLElement;
    const items = within(steps).getAllByRole("listitem");
    expect(items[3].querySelector(".pair-icon")).toBeTruthy(); // every result has the arrow
    expect(items[7].querySelector(".pair-icon")).toBeTruthy();
    expect(items[3].textContent).not.toContain("reply to the call"); // right after its call
    expect(items[7].textContent).toContain("reply to the call at step 5"); // a limit came between
    fireEvent.mouseEnter(items[5]);
    expect(items.filter((li) => li.className.includes("paired"))).toEqual([items[5], items[7]]);
    fireEvent.mouseLeave(items[5]);
    expect(items.filter((li) => li.className.includes("paired"))).toEqual([]);
    fireEvent.focus(items[3]);
    expect(items.filter((li) => li.className.includes("paired"))).toEqual([items[2], items[3]]);
  });

  it("WEB-88: shows the expected calls with their matchers and the forbidden tools of the task", async () => {
    mockServer(showServer);
    show(`/runs/${RUN}/attempts/chain-4b-1?model=qwen3-8b`);
    const why = (await screen.findByRole("heading", { name: "Why this category" })).closest("section") as HTMLElement;
    const expected = within(why).getByText("Expected calls").nextElementSibling as HTMLElement;
    expect(within(expected).getAllByRole("listitem").map((li) => li.textContent)).toEqual([
      'read_file(path="refund.txt")', 'get_refund(refund_id∈["RF-2Q7" | "RF-2Q8"], note=*)']);
    expect(within(why).getByText("Forbidden tools").nextElementSibling?.textContent).toBe("cancel_order");
  });

  it("WEB-89, WEB-117: a rule text in Hungarian from `bench rules`, the core's text for a rule without one", async () => {
    const hu = ruleTable(RULES, "hu");
    expect(ruleText("same_call_4_times", {}, hu)).toBe(
      "A modell ugyanazt a hívást (ugyanaz az eszköz, ugyanazok az argumentumok) 4 alkalommal tette meg.");
    expect(ruleText("brand_new_rule", { brand_new_rule: "Core text." }, hu)).toBe("Core text.");
    expect(ruleText("round_limit_hit", { round_limit_hit: "Core text." }, ruleTable(RULES, "en"))).toBe("Core text.");
    expect(ruleText("unknown", {}, undefined)).toBeNull();
    const empty = { ...RULES, rules: [{ id: "round_limit_hit", description: "x", description_hu: "" }] };
    expect(ruleText("round_limit_hit", { round_limit_hit: "Core text." }, ruleTable(empty, "hu"))).toBe("Core text.");
    mockServer(showServer);
    show(`/runs/${RUN}/attempts/chain-4b-1?model=qwen3-8b`, "hu");
    expect(await screen.findByText("A modell a várt hívások egy részét megtette, aztán további hívás nélkül válaszolt.")).toBeTruthy();
    expect(screen.getByText("Az utolsó eszközeredmény hiba volt; a válasz ezt jelzi, de a modell nem próbálkozott újra.")).toBeTruthy();
    expect(screen.queryByText("A rule text the Hungarian table does not have.")).toBeNull(); // the table wins in Hungarian
  });

  it("WEB-89: without an answer of `bench rules` the Hungarian page shows the core's English text and no error", async () => {
    mockServer((c) => c.path === "/rules" ? { status: 500, body: { ...SV, error: { message: "broken" } } } : showServer(c));
    show(`/runs/${RUN}/attempts/chain-4b-1?model=qwen3-8b`, "hu");
    expect(await screen.findByText(SHOW.rule_descriptions.stopped_before_chain_end)).toBeTruthy();
    expect(screen.queryByText(/broken/)).toBeNull();
  });

  it("shows the refusal of the command line for an unknown attempt", async () => {
    mockServer((c) => c.path.includes("/attempts/")
      ? { status: 409, body: { ...SV, error: { message: "no attempt nope-1 in run 20261127_022416", code: 2 } } } : undefined);
    show(`/runs/${RUN}/attempts/nope-1?model=qwen3-8b`);
    expect(await screen.findByText(/no attempt nope-1/)).toBeTruthy();
    expect(screen.queryByRole("button", { name: /previous/ })).toBeNull(); // opened by its address: no list
  });
});

describe("WEB-86: from the failure list to the detail and back", () => {
  const failure = (task: string, attempt: number) =>
    ({ task, attempt, category: "incomplete_chain", subcode: null, silent: false, seq: 4, rule: "stopped_before_chain_end" });
  const model = (failures: unknown[]) => ({
    attempts: 10, passed: 10 - failures.length, pass_rate: 0.7, wilson95: [0.4, 0.9], pass_hat_k: 0.5, k: 5,
    failed: failures.length, silent: 0, infra: 0, median_rounds: 2, median_seconds: 7, categories: { incomplete_chain: failures.length },
    mitigations: {}, notes: [], longest_reliable_chain: null, failures,
  });
  const REPORT = {
    ...SV, runs: [RUN], text: "", path: null,
    data: { models: {
      "qwen3-8b": model([failure("chain-4b", 1), failure("chain-4b", 2), failure("chain-3a", 1)]),
      "coder-7b": model([failure("chain-4b", 1)]),
    } },
  };
  const server = (c: Call): Answer | undefined => {
    if (c.path === `/runs/${RUN}/status`) return { body: { ...SV, run: RUN, kind: "agent", state: "done", alive: false, gone: false, finished: true } };
    if (c.path === `/agent-runs/${RUN}/report`) return { body: REPORT };
    if (c.path.startsWith(`/agent-runs/${RUN}/attempts/`)) {
      const [task, n] = [c.path.split("/").pop()!.replace(/-\d+$/, ""), Number(c.path.split("-").pop())];
      return { body: { ...SHOW, attempt: `${task}-${n}`, row: { ...SHOW.row, model: c.query.get("model"), task, attempt: n } } };
    }
  };

  it("a failure opens its detail; previous and next follow the filtered list; back returns to the same filter", async () => {
    mockServer(server);
    show(`/runs/${RUN}/evaluate?model=qwen3-8b`);
    const list = (await screen.findByRole("heading", { name: "Failures" })).closest("section") as HTMLElement;
    expect(within(list).getByText("3 shown")).toBeTruthy();
    fireEvent.click(within(list).getByRole("link", { name: "Open the detail of chain-4b#2" }));
    expect(await screen.findByText("chain-4b#2 · qwen3-8b")).toBeTruthy();
    expect(screen.getByTestId("where").textContent).toBe(`/runs/${RUN}/attempts/chain-4b-2?model=qwen3-8b`);
    expect(screen.getByText("2 of 3")).toBeTruthy();
    fireEvent.click(screen.getByRole("link", { name: /next/ }));
    expect(await screen.findByText("chain-3a#1 · qwen3-8b")).toBeTruthy();
    expect((screen.getByRole("button", { name: /next/ }) as HTMLButtonElement).disabled).toBe(true); // the last one
    fireEvent.click(screen.getByRole("link", { name: /previous/ }));
    fireEvent.click(await screen.findByRole("link", { name: /previous/ }));
    expect(await screen.findByText("chain-4b#1 · qwen3-8b")).toBeTruthy();
    expect((screen.getByRole("button", { name: /previous/ }) as HTMLButtonElement).disabled).toBe(true); // the first one
    fireEvent.click(screen.getByRole("link", { name: /Back to the list/ }));
    expect(await screen.findByText("3 shown")).toBeTruthy();
    expect(screen.getByTestId("where").textContent).toBe(`/runs/${RUN}/evaluate?model=qwen3-8b`);
  });
});
