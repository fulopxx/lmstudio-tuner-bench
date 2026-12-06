// The Plan step of step F2 against a mocked server that answers with the documents of web/fixtures/: the kinds
// (WEB-121), the grids (WEB-122), the task sets (WEB-123), the models (WEB-124 with decision D1), the plan of the
// dry-run (WEB-125, WEB-126), the active run (WEB-127), the start (WEB-129, WEB-130), the options of
// `bench commands` (WEB-42) and no scripted run (WEB-12).
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { Providers } from "../../App";
import GRIDS from "../../../../fixtures/grids.json";
import MODELS from "../../../../fixtures/models.json";
import PLAN_AGENT from "../../../../fixtures/plan_agent.json";
import PLAN_SEQUENCE from "../../../../fixtures/plan_sequence.json";
import PLAN_SEQUENCE_NO_AGENT from "../../../../fixtures/plan_sequence_no_agent.json";
import PLAN_SWEEP from "../../../../fixtures/plan_sweep.json";
import RUNS from "../../../../fixtures/runs.json";
import START_REFUSED from "../../../../fixtures/start_refused.json";
import STATUS from "../../../../fixtures/status.json";
import TASK_SETS from "../../../../fixtures/task_sets.json";
import { bodyOf, EMPTY_CHOICE, fieldsOf, missingModels, type Choice } from "./plan";
import { PlanView } from "./PlanView";

const SV = { schema_version: 1 };
const opt = (name: string, type: string, def: unknown, rule: string | null, description: string) =>
  ({ name, type, default: def, default_rule: rule, description });
const GRID = opt("--grid", "str", null, "configs/quick.local.json if it exists, else configs/quick.json", "grid file");
const SWEEP = [GRID, opt("--models", "str", null, "the models of the grid", "comma separated model keys"),
  opt("--where", "str", null, null, "capability filter"), opt("--dry-run", "flag", false, null, "list the jobs"),
  opt("--repeats", "int", 2, null, "measurements per job"), opt("--json", "flag", false, null, "JSON")];
const AGENT = (p: string) => [opt(`--${p}model`, "str", null, null, "model key"),
  opt(`--${p}models`, "str", null, null, "model keys"), opt(`--${p}where`, "str", null, null, "capability filter"),
  opt(`--${p}tasks`, "str", null, "tasks/examples.json in the program folder", "task set file"),
  opt(`--${p}only`, "str", null, "every task of the set", "task ids"), opt(`--${p}repeats`, "int", 5, null, "attempts per task"),
  opt(`--${p}temperature`, "float", null, "the temperature of the sampling profile", "overrides the temperature"),
  opt(`--${p}scripted`, "str", null, null, "scripted replies")];
const node = (name: string, path: string, options: unknown[], commands: unknown[] = []) =>
  ({ name, path, options, commands });
const COMMANDS = { ...SV, ...node("bench", "bench", [], [
  node("run", "bench run", SWEEP),
  node("agent", "bench agent", [], [node("run", "bench agent run", [...AGENT(""), opt("--dry-run", "flag", false, null, "plan")])]),
  node("sequence", "bench sequence", [...SWEEP, ...AGENT("agent-")]),
]) };
const PROBLEM_GRID = { name: "broken", file: "configs/broken.json", default: false, comment: null, models: null,
  configs: null, jobs: null, note: null, problem: "not valid JSON: line 3" };
const GRIDS_DOC = { ...GRIDS.stdout, grids: [...GRIDS.stdout.grids, PROBLEM_GRID] };
const M1 = { ...SV, name: "m1", tasks: [{ id: "direct-file" }, { id: "chain-2" }] };
const ACTIVE = { ...SV, run: "20261206_120000", kind: "sweep", state: "running", alive: true, finished: false };
const BEGINNER = "configs/beginner.json";

type Answer = { status?: number; body: unknown };
type Call = { method: string; path: string; body: Record<string, unknown> | null };
type Posts = Record<string, (body: Record<string, unknown>) => Answer>;

function mockServer(posts: Posts = {}, current: unknown = STATUS.stdout) {
  const calls: Call[] = [];
  const gets: Record<string, unknown> = {
    "/commands": COMMANDS, "/grids": GRIDS_DOC, "/task-sets": TASK_SETS.stdout, "/task-sets/m1": M1,
    "/models": MODELS.stdout, "/runs/current": current, "/runs": RUNS.stdout,
  };
  vi.stubGlobal("fetch", vi.fn(async (url: string, init?: RequestInit) => {
    const path = url.replace("/api/v1", "").split("?")[0];
    const method = init?.method ?? "GET";
    const body = init?.body ? JSON.parse(String(init.body)) as Record<string, unknown> : null;
    calls.push({ method, path, body });
    const answer: Answer = method === "POST"
      ? posts[path]?.(body ?? {}) ?? { status: 404, body: { ...SV, error: { message: "no route" } } }
      : path in gets ? { body: gets[path] } : { status: 404, body: { ...SV, error: { message: "no route" } } };
    return new Response(JSON.stringify(answer.body), { status: answer.status ?? 200 });
  }));
  return calls;
}
const plans: Posts = {
  "/plans": () => ({ body: PLAN_SWEEP.stdout }),
  "/agent-plans": () => ({ body: PLAN_AGENT.stdout }),
  "/sequence-plans": (b) => b.agent_models ? { body: PLAN_SEQUENCE.stdout }
    : { status: 409, body: PLAN_SEQUENCE_NO_AGENT.stdout },
};

/** The Plan step once `bench runs` answered (no unfinished run in the fixture: the form comes at once, WEB-128). */
async function show(lang: "en" | "hu" = "en") {
  render(
    <Providers lang={lang}>
      <MemoryRouter initialEntries={["/plan"]}>
        <Routes>
          <Route path="/plan" element={<PlanView pollMs={1_000_000} previewMs={5} />} />
          <Route path="/runs/:run/measure" element={<p>measure view</p>} />
        </Routes>
      </MemoryRouter>
    </Providers>,
  );
  await screen.findByRole("button", { name: lang === "hu" ? "Sorozat" : "Sequence" });
}
const startButton = () => screen.getByRole("button", { name: /^Start/ }) as HTMLButtonElement;
const posted = (calls: Call[], path: string) => calls.filter((c) => c.method === "POST" && c.path === path);
const pick = (name: string) => fireEvent.click(screen.getByRole("button", { name }));
/** The checkbox of a model or task by its key (a model's label also holds its facts after the key). */
const box = (container: HTMLElement, label: string): HTMLInputElement => {
  const found = within(container).getAllByRole("checkbox").find((cb) => {
    const l = cb.closest("label");
    return !!l && (l.querySelector(".mono") ?? l).textContent === label;
  });
  if (!found) throw new Error(`no checkbox ${label}`);
  return found as HTMLInputElement;
};
const check = (container: HTMLElement, label: string) => fireEvent.click(box(container, label));
const group = (legend: string) => screen.getByRole("group", { name: legend });

afterEach(() => vi.unstubAllGlobals());

describe("Plan step", () => {
  it("WEB-121: offers the three kinds; the agent run has no grid, the sequence has both parts", async () => {
    mockServer(plans);
    await show();
    expect(await screen.findByRole("button", { name: "Sweep" })).toBeTruthy();
    expect(screen.getByLabelText("Grid")).toBeTruthy();
    pick("Agent run");
    expect(screen.queryByLabelText("Grid")).toBeNull();
    expect(screen.getByLabelText("Task set")).toBeTruthy();
    pick("Sequence");
    expect(screen.getByLabelText("Grid")).toBeTruthy();
    expect(screen.getByLabelText("Task set")).toBeTruthy();
    expect(screen.getByText("Models of the agent part")).toBeTruthy();
  });

  it("WEB-122: the grids of `bench grids`; one with a problem is shown with it and cannot be chosen", async () => {
    mockServer(plans);
    await show();
    const select = await screen.findByLabelText("Grid");
    await waitFor(() => expect(within(select).getAllByRole("option")).toHaveLength(5));
    const broken = within(select).getByRole("option", { name: "broken: not valid JSON: line 3" }) as HTMLOptionElement;
    expect(broken.disabled).toBe(true);
    expect(screen.getAllByRole("note").map((n) => n.textContent)).toContain("broken: not valid JSON: line 3");
    expect(within(select).getByRole("option", { name: /^default: configs\/quick\.local\.json/ })).toBeTruthy();
  });

  it("WEB-123: the task sets of `bench agent tasks`; a chosen set offers its tasks for --only", async () => {
    const calls = mockServer(plans);
    await show();
    pick("Agent run");
    const select = await screen.findByLabelText("Task set");
    await waitFor(() => expect(within(select).getByRole("option", { name: "m1 (20 tasks)" })).toBeTruthy());
    check(group("Models"), "qwen3-1.7b");
    fireEvent.change(select, { target: { value: "tasks/m1.json" } });
    const only = await screen.findByRole("group", { name: "Only these tasks" });
    await waitFor(() => expect(box(only, "chain-2").checked).toBe(true)); // a chosen set: every task ticked
    await waitFor(() => expect(posted(calls, "/agent-plans").at(-1)?.body).toEqual(
      { models: ["qwen3-1.7b"], tasks: "tasks/m1.json" })); // all of them: no --only
    check(only, "chain-2");
    await waitFor(() => expect(posted(calls, "/agent-plans").at(-1)?.body).toEqual(
      { models: ["qwen3-1.7b"], tasks: "tasks/m1.json", only: ["direct-file"] }));
    check(only, "direct-file");
    expect(await screen.findByText("Start disabled: no task of the set is ticked.")).toBeTruthy();
  });

  it("WEB-124, D1: a sweep without chosen models uses the models of its grid; a grid without a list needs models", async () => {
    const calls = mockServer(plans);
    await show();
    expect(await screen.findByText("None chosen: the 4 models of the grid.")).toBeTruthy();
    await waitFor(() => expect(posted(calls, "/plans")).toHaveLength(1));
    expect(posted(calls, "/plans")[0].body).toEqual({});
    fireEvent.change(screen.getByLabelText("Grid"), { target: { value: BEGINNER } });
    expect(await screen.findAllByText(/the grid has no model list/)).toHaveLength(1); // next to Start
    expect(screen.getByText(/^What will run appears here once the options are complete/)).toBeTruthy();
    expect(startButton().disabled).toBe(true);
    check(group("Models"), "qwen3-1.7b");
    await waitFor(() => expect(posted(calls, "/plans").at(-1)?.body).toEqual({ grid: BEGINNER, models: ["qwen3-1.7b"] }));
    expect(posted(calls, "/plans")).toHaveLength(2); // no dry-run while the models were missing
  });

  it("WEB-124: an agent run needs models; a model filter counts as a choice", async () => {
    const calls = mockServer(plans);
    await show();
    pick("Agent run");
    expect((await screen.findAllByText(/the agent run needs models/)).length).toBeGreaterThan(0);
    fireEvent.change(screen.getByLabelText(/^Model filter/), { target: { value: "tool_use" } });
    await waitFor(() => expect(posted(calls, "/agent-plans").at(-1)?.body).toEqual({ where: "tool_use" }));
  });

  it("WEB-125: shows the number of jobs, of attempts, and both for a sequence", async () => {
    mockServer(plans);
    await show();
    expect(await screen.findByText("5 jobs: 1 models of configs/quick.json.")).toBeTruthy();
    expect(startButton().disabled).toBe(false);
    pick("Agent run");
    check(group("Models"), "qwen3-1.7b");
    expect(await screen.findByText("100 attempts: 1 models, 20 tasks of tasks/m1.json, 5 each.")).toBeTruthy();
    pick("Sequence");
    expect(await screen.findByText(/^\d+ jobs: 1 models of configs\/quick\.json\.$/)).toBeTruthy();
    expect(screen.getByText("100 attempts: 1 models, 20 tasks of tasks/m1.json, 5 each.")).toBeTruthy();
  });

  it("D1: the agent part of a sequence follows the models of the sweep part until it is changed", async () => {
    const calls = mockServer(plans);
    await show();
    pick("Sequence");
    check(await screen.findByRole("group", { name: "Models" }), "qwen3-8b");
    await waitFor(() => expect(posted(calls, "/sequence-plans").at(-1)?.body).toEqual(
      { models: ["qwen3-8b"], agent_models: ["qwen3-8b"] }));
    check(group("Models of the agent part"), "qwen3-1.7b");
    check(group("Models"), "qwen3-vl-8b-instruct");
    await waitFor(() => expect(posted(calls, "/sequence-plans").at(-1)?.body).toEqual(
      { models: ["qwen3-8b", "qwen3-vl-8b-instruct"], agent_models: ["qwen3-8b", "qwen3-1.7b"] }));
  });

  it("WEB-126: a refused dry-run shows the core's message as it is and disables the start", async () => {
    mockServer({ ...plans, "/plans": () => ({ status: 409, body: PLAN_SEQUENCE_NO_AGENT.stdout }) });
    await show();
    expect((await screen.findByRole("alert")).textContent).toContain(PLAN_SEQUENCE_NO_AGENT.stdout.error.message);
    expect(screen.getByText("Start disabled: the command line refused these options.")).toBeTruthy();
    expect(startButton().disabled).toBe(true);
  });

  it("WEB-127: while a run is active the start is disabled and the run is named", async () => {
    mockServer(plans, ACTIVE);
    await show();
    expect(await screen.findByText(/A run is active: sweep 20261206_120000\./)).toBeTruthy();
    await screen.findByText(/^5 jobs/);
    expect(startButton().disabled).toBe(true);
  });

  it("WEB-129: a start answered with a run id opens the Measure view of that run", async () => {
    const calls = mockServer({ ...plans,
      "/runs": () => ({ status: 202, body: { ...SV, run: "20261206_120000", kind: "sweep", start: "s1" } }) });
    await show();
    await screen.findByText(/^5 jobs/);
    fireEvent.click(startButton());
    expect(await screen.findByText("measure view")).toBeTruthy();
    expect(posted(calls, "/runs")[0].body).toEqual({});
  });

  it("WEB-130: a refused start shows the core's message and keeps the options", async () => {
    mockServer({ ...plans, "/runs": () => ({ status: 409, body: START_REFUSED.stdout }) });
    await show();
    check(await screen.findByRole("group", { name: "Models" }), "qwen3-8b");
    await screen.findByText(/^5 jobs/);
    await waitFor(() => expect(startButton().disabled).toBe(false));
    fireEvent.click(startButton());
    expect((await screen.findByRole("alert")).textContent).toContain(START_REFUSED.stdout.error.message);
    expect(box(group("Models"), "qwen3-8b").checked).toBe(true);
  });

  it("WEB-42: the options with the defaults and descriptions of `bench commands`; a typed value is sent", async () => {
    const calls = mockServer(plans);
    await show();
    const repeats = await screen.findByLabelText(/^Repeats/) as HTMLInputElement;
    expect(repeats.placeholder).toBe("2");
    expect(screen.getByText(/measurements per job · default: 2/)).toBeTruthy();
    fireEvent.change(repeats, { target: { value: "3" } });
    await waitFor(() => expect(posted(calls, "/plans").at(-1)?.body).toEqual({ repeats: 3 }));
    fireEvent.change(repeats, { target: { value: "1.5" } });
    expect(await screen.findByText(/^Not a value of this option/)).toBeTruthy();
    expect(startButton().disabled).toBe(true);
    pick("Agent run");
    expect((screen.getByLabelText(/^Repeats/) as HTMLInputElement).placeholder).toBe("5"); // its own default
    expect((screen.getByLabelText(/^Temperature/) as HTMLInputElement).placeholder).toBe(""); // a rule: below only
    expect(screen.getByText(/default: the temperature of the sampling profile/)).toBeTruthy();
  });

  it("model choice: the chosen models as tags that remove them, their rows marked, the size of each model", async () => {
    const calls = mockServer(plans);
    await show();
    const models = group("Models");
    expect(within(models).getByText("None chosen: the 4 models of the grid.")).toBeTruthy();
    expect(within(models).getByText(/the search only narrows the list/)).toBeTruthy();
    expect(within(models).getByText("1.7B · Q4_K_M · 1.3 GB")).toBeTruthy(); // size_bytes 1282439264
    fireEvent.change(within(models).getByRole("searchbox"), { target: { value: "qwen3-8b" } });
    expect(within(models).getByText("None chosen: the 4 models of the grid.")).toBeTruthy(); // a search chooses nothing
    check(models, "qwen3-8b");
    expect(box(models, "qwen3-8b").closest("label")?.className).toContain("on");
    expect(within(models).getByText("1 chosen")).toBeTruthy();
    fireEvent.click(within(models).getByRole("button", { name: "Remove qwen3-8b" }));
    expect(box(models, "qwen3-8b").checked).toBe(false);
    await waitFor(() => expect(posted(calls, "/plans").at(-1)?.body).toEqual({}));
  });

  it("WEB-12: no option of a scripted run is offered", async () => {
    mockServer(plans);
    await show();
    await screen.findByLabelText("Grid");
    for (const kind of ["Agent run", "Sequence"]) {
      pick(kind);
      expect(screen.queryByText(/--(agent-)?scripted/)).toBeNull();
      expect(screen.queryByText(/--(agent-)?model$/)).toBeNull();
    }
  });

  it("shows the Plan step in Hungarian", async () => {
    mockServer(plans);
    await show("hu");
    expect(await screen.findByRole("button", { name: "Sorozat" })).toBeTruthy();
    expect(await screen.findByText("Nincs kiválasztva: a rács 4 modellje.")).toBeTruthy();
  });
});

describe("plan logic", () => {
  const fields = fieldsOf(COMMANDS as never, "sequence");
  it("takes every option except the view's own and the flags, split into the two parts", () => {
    expect(fields.map((f) => `${f.key}:${f.agentPart}`)).toEqual([
      "where:false", "repeats:false", "agent_where:true", "agent_repeats:true", "agent_temperature:true"]);
  });
  it("sends only filled fields, typed, and names the ones that are no values", () => {
    const choice: Choice = { ...EMPTY_CHOICE, grid: "configs/quick.json", agentModels: ["a"], tasks: "tasks/m1.json",
      only: ["t1"], values: { ...EMPTY_CHOICE.values, sequence: { repeats: "3", agent_temperature: "0.7", agent_repeats: "x" } } };
    expect(bodyOf("sequence", choice, fields)).toEqual({
      body: { grid: "configs/quick.json", agent_models: ["a"], agent_tasks: "tasks/m1.json", agent_only: ["t1"],
        repeats: 3, agent_temperature: 0.7 },
      invalid: ["agent_repeats"] });
  });
  it("asks for models only where the core would refuse to start without them", () => {
    const grids = GRIDS.stdout.grids;
    expect(missingModels("sweep", EMPTY_CHOICE, grids)).toBeNull();
    expect(missingModels("sweep", { ...EMPTY_CHOICE, grid: BEGINNER }, grids)).toBe("sweepModels");
    expect(missingModels("agent", EMPTY_CHOICE, grids)).toBe("agentModels");
    expect(missingModels("sequence", { ...EMPTY_CHOICE, agentModels: ["a"] }, grids)).toBeNull();
  });
});
