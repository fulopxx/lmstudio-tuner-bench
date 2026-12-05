// The Models view of step E7 against a mocked server: the registry fields and own tags (WEB-96), the capability
// filters passed to the core and kept in the address (WEB-97), the search by name (WEB-98) and the link back to the
// Machine view (WEB-99).
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter, Route, Routes, useLocation } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { Providers } from "../../App";
import type { ModelRow } from "../../api/types";
import { ModelsView, ownTags, whereOf } from "./ModelsView";

const SV = { schema_version: 1 };
const MODELS: ModelRow[] = [
  { key: "qwen3-1.7b", type: "llm", vision: false, tool_use: true, architecture: "qwen3", params: "1.7B",
    quantization: "Q4_K_M", max_context: 40960, size_bytes: 1282439264, first_seen: "2026-11-27T19:44:43",
    baseline: false, new: false, probe: true },
  { key: "qwen3-8b", type: "llm", vision: false, tool_use: true, architecture: "qwen3", params: "8B",
    quantization: "Q4_K_M", max_context: 40960, size_bytes: 5027783488, first_seen: "2026-11-27T19:44:43",
    baseline: true, new: false },
  { key: "qwen3-vl-8b-instruct", type: "llm", vision: true, tool_use: true, architecture: "qwen3vl", params: "8B",
    quantization: "Q4_K_M", max_context: 262144, size_bytes: 6200000000, first_seen: "2026-12-04T10:00:00",
    baseline: false, new: true, mtp: false, family: "qwen" },
];
const COMMANDS = {
  ...SV, name: "bench", path: "bench", options: [], commands: [
    { name: "models", path: "bench models", options: [], commands: [
      { name: "list", path: "bench models list", commands: [], options: [
        { name: "--new", type: "int", default: null, const: 7, description: "only models first seen within DAYS days" },
      ] },
    ] },
  ],
};

type Answer = { status: number; body: unknown };
function mockServer(models: (query: URLSearchParams) => Answer) {
  const calls: string[] = [];
  vi.stubGlobal("fetch", vi.fn(async (url: string) => {
    const u = url.replace("/api/v1", "");
    calls.push(u);
    const [path, q] = u.split("?");
    const a: Answer = path === "/commands" ? { status: 200, body: COMMANDS }
      : path === "/models" ? models(new URLSearchParams(q ?? ""))
      : { status: 404, body: { ...SV, error: { message: "no route" } } };
    return new Response(JSON.stringify(a.body), { status: a.status });
  }));
  return calls;
}
const ALL = () => ({ status: 200, body: { ...SV, where: null, new_days: null, models: MODELS } });

function Where() {
  return <p data-testid="where">{useLocation().search}</p>;
}

function show(path = "/models", lang: "en" | "hu" = "en") {
  return render(
    <Providers lang={lang}>
      <MemoryRouter initialEntries={[path]}>
        <Routes><Route path="/models" element={<><ModelsView /><Where /></>} /></Routes>
      </MemoryRouter>
    </Providers>,
  );
}
const bodyRows = () => within(screen.getByRole("table")).getAllByRole("row").slice(1);

afterEach(() => vi.unstubAllGlobals());

describe("Models view", () => {
  it("WEB-96: every model with the registry fields, the new mark and own tags", async () => {
    mockServer(ALL);
    show();
    await screen.findByText("qwen3-8b");
    const rows = bodyRows();
    expect(rows).toHaveLength(3);
    const cells = within(rows[0]).getAllByRole("cell").map((c) => c.textContent);
    expect(cells.slice(1, 6)).toEqual(["llm", "1.3", "1.7B", "Q4_K_M", "40960"]);
    expect(within(rows[0]).getByText("probe")).toBeTruthy();
    expect(within(rows[0]).getByLabelText("no")).toBeTruthy(); // vision
    expect(within(rows[2]).getByText("new")).toBeTruthy();
    expect(within(rows[2]).getByText("family=qwen")).toBeTruthy();
    expect(within(rows[2]).queryByText(/mtp/)).toBeNull(); // a false tag is not shown
    expect(within(rows[1]).queryByText("new")).toBeNull();
  });

  it("ownTags() and whereOf()", () => {
    expect(ownTags(MODELS[2])).toEqual(["family=qwen"]);
    expect(ownTags(MODELS[1])).toEqual([]);
    expect(whereOf(false, false)).toBeUndefined();
    expect(whereOf(true, true)).toBe("vision,tool_use");
  });

  it("WEB-97: the capability filters go to the core as --where and --new and stay in the address", async () => {
    const calls = mockServer(ALL);
    show();
    await screen.findByText("qwen3-8b");
    fireEvent.click(screen.getByRole("checkbox", { name: "vision" }));
    await waitFor(() => expect(calls).toContain("/models?where=vision"));
    expect(screen.getByTestId("where").textContent).toBe("?vision=1");
    fireEvent.click(await screen.findByRole("checkbox", { name: "New only (last 7 days)" }));
    await waitFor(() => expect(calls).toContain("/models?where=vision&new=7"));
  });

  it("WEB-97: a filter in the address is passed on when the view opens", async () => {
    const calls = mockServer(ALL);
    show("/models?tool_use=1");
    await screen.findByText("qwen3-8b");
    expect(calls).toContain("/models?where=tool_use");
    expect((screen.getByRole("checkbox", { name: "tool_use" }) as HTMLInputElement).checked).toBe(true);
  });

  it("WEB-97: when no model matches, the core's message instead of the table", async () => {
    mockServer((q) => q.get("where")
      ? { status: 409, body: { ...SV, error: { message: "no model matches the filter 'vision'", code: 2 } } } : ALL());
    show("/models?vision=1");
    expect(await screen.findByText("no model matches the filter 'vision'")).toBeTruthy();
    expect(screen.queryByRole("table")).toBeNull();
    expect(screen.queryByText(/The registry is updated by/)).toBeNull();
  });

  it("WEB-97: an empty registry names the command that fills it", async () => {
    mockServer(() => ({ status: 409, body: { ...SV, error: { message: "no model snapshot yet: run `bench models refresh`", code: 2 } } }));
    show();
    expect(await screen.findByText(/no model snapshot yet/)).toBeTruthy();
    expect(screen.getByText(/The registry is updated by/)).toBeTruthy();
  });

  it("WEB-98: the search narrows the rows shown only, and says how many are shown", async () => {
    const calls = mockServer(ALL);
    show();
    await screen.findByText("qwen3-8b");
    expect(screen.getByText("3 of 3 models shown")).toBeTruthy();
    fireEvent.change(screen.getByRole("searchbox", { name: /Search by name/ }), { target: { value: "VL" } });
    expect(bodyRows()).toHaveLength(1);
    expect(screen.getByText("1 of 3 models shown")).toBeTruthy();
    expect(calls.filter((c) => c.startsWith("/models"))).toHaveLength(1);
  });

  it("WEB-99: the step bar and the button lead to the Machine view", async () => {
    mockServer(ALL);
    show("/models", "hu");
    await screen.findByText("qwen3-8b");
    expect(screen.getAllByRole("link", { name: /Gép/ }).map((a) => a.getAttribute("href"))).toEqual(["/machine", "/machine"]);
  });
});
