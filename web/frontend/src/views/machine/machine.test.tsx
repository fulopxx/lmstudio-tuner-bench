// The Machine view of step E7 against a mocked server: every finding with its level in words (WEB-92), the check on
// opening only without an active run (WEB-93), the thresholds passed to the check (WEB-94), the environment of IF-64
// (WEB-118, an answer of an older core included) and the links to the Models view (WEB-99).
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { Providers } from "../../App";
import { MachineView, threshold } from "./MachineView";

const SV = { schema_version: 1 };
const ENV = {
  gpu: "NVIDIA GeForce RTX 2070", vram_total_mib: 8192, driver: "617.42", lmstudio_app: null,
  runtime: "llama.cpp-win-x86_64-nvidia-cuda13-avx2@2.86.0", sdk: null, harness: "0.3.0", os: "Windows-10-10.0.19045-SP0",
  python: "3.15.2", node: "26.13.0",
};
const IDLE = { ...SV, run: "20261203_065828", kind: "sweep", state: "done", alive: false, finished: true };
const RUNNING = { ...SV, run: "20261204_100000", kind: "agent", state: "running", alive: true, finished: false };
const CHECK = {
  ...SV, ready: false, min_free_mib: 3500, max_util: 30,
  findings: [
    { check: "lms", level: "ok", value: null, detail: "lms answers" },
    { check: "loaded_models", level: "warn", value: ["bench-sweep"], detail: "bench-sweep left loaded" },
    { check: "free_vram_mib", level: "fail", value: 1600, detail: "only 1600 MiB VRAM free (< 3500)" },
    { check: "runtime", level: "ok", value: "llama.cpp-win-x86_64-nvidia-cuda13-avx2@2.86.0", detail: "the runtime has GPU support" },
  ],
};

function mockServer(status: unknown, check: unknown = CHECK) {
  const calls: string[] = [];
  vi.stubGlobal("fetch", vi.fn(async (url: string) => {
    const u = url.replace("/api/v1", "");
    calls.push(u);
    const path = u.split("?")[0];
    const body = path === "/runs/current" ? status : path === "/machine/check" ? check : { ...SV, error: { message: "no route" } };
    return new Response(JSON.stringify(body), { status: path === "/runs/current" || path === "/machine/check" ? 200 : 404 });
  }));
  return calls;
}

function show(lang: "en" | "hu" = "en") {
  return render(
    <Providers lang={lang}>
      <MemoryRouter><MachineView pollMs={40} /></MemoryRouter>
    </Providers>,
  );
}

afterEach(() => vi.unstubAllGlobals());

describe("Machine view", () => {
  it("WEB-92: lists every finding in order with its level in words, the ready state and the thresholds used", async () => {
    mockServer(IDLE);
    show();
    const table = await screen.findByRole("table");
    const rows = within(table).getAllByRole("row").slice(1);
    expect(rows.map((r) => within(r).getAllByRole("cell")[0].textContent)).toEqual(["lms", "loaded_models", "free_vram_mib", "runtime"]);
    expect(within(rows[1]).getByText("warning")).toBeTruthy();
    expect(within(rows[2]).getByText("failure")).toBeTruthy();
    expect(within(rows[2]).getByText("only 1600 MiB VRAM free (< 3500)")).toBeTruthy();
    expect(screen.getByText("Not ready for a run")).toBeTruthy();
    expect(screen.getByText("with free VRAM at least 3500 MiB and GPU load at most 30 %")).toBeTruthy();
    expect(screen.getByText(/^last: \d\d:\d\d:\d\d$/)).toBeTruthy();
  });

  it("WEB-92: the levels in Hungarian", async () => {
    mockServer(IDLE);
    show("hu");
    expect(await screen.findByText("figyelmeztetés")).toBeTruthy();
    expect(screen.getByText("hiba")).toBeTruthy();
  });

  it("WEB-93: checks once when it opens without an active run, and again on request", async () => {
    const calls = mockServer(IDLE);
    show();
    await screen.findByRole("table");
    await waitFor(() => expect(calls.filter((c) => c.startsWith("/runs/current")).length).toBeGreaterThanOrEqual(3));
    expect(calls.filter((c) => c.startsWith("/machine/check"))).toHaveLength(1);
    fireEvent.click(screen.getByRole("button", { name: /Check again/ }));
    await waitFor(() => expect(calls.filter((c) => c.startsWith("/machine/check"))).toHaveLength(2));
  });

  it("WEB-93: no check while a run is active, the control disabled, and the reason", async () => {
    const calls = mockServer(RUNNING);
    show();
    expect(await screen.findByText(/A run is active: the machine is not checked/)).toBeTruthy();
    await waitFor(() => expect(calls.filter((c) => c.startsWith("/runs/current")).length).toBeGreaterThanOrEqual(3));
    expect(calls.filter((c) => c.startsWith("/machine/check"))).toHaveLength(0);
    expect((screen.getByRole("button", { name: /Check again/ }) as HTMLButtonElement).disabled).toBe(true);
  });

  it("WEB-94: the thresholds start from the last check and go to the check; invalid values are not sent", async () => {
    const calls = mockServer(IDLE);
    show();
    await screen.findByRole("table");
    const vram = screen.getByRole("textbox", { name: /Free VRAM at least/ }) as HTMLInputElement;
    const util = screen.getByRole("textbox", { name: /GPU load at most/ }) as HTMLInputElement;
    expect([vram.value, util.value]).toEqual(["3500", "30"]);
    fireEvent.change(util, { target: { value: "101" } });
    expect(util.getAttribute("aria-invalid")).toBe("true");
    expect(screen.getByRole("alert").textContent).toMatch(/Whole numbers only/);
    expect((screen.getByRole("button", { name: /Check again/ }) as HTMLButtonElement).disabled).toBe(true);
    fireEvent.change(util, { target: { value: "50" } });
    fireEvent.change(vram, { target: { value: "4000" } });
    fireEvent.click(screen.getByRole("button", { name: /Check again/ }));
    await waitFor(() => expect(calls).toContain("/machine/check?min_free_mib=4000&max_util=50"));
    expect(screen.getByText(/apply to this check only/)).toBeTruthy();
  });

  it("threshold() accepts whole numbers within the range only", () => {
    expect(threshold("3500", 1)).toBe(3500);
    expect(threshold("0", 1)).toBeNull();
    expect(threshold("0", 0, 100)).toBe(0);
    expect(threshold("100", 0, 100)).toBe(100);
    expect(threshold("101", 0, 100)).toBeNull();
    expect(threshold("2.5", 0, 100)).toBeNull();
    expect(threshold("-1", 0, 100)).toBeNull();
    expect(threshold("", 1)).toBeNull();
  });

  it("WEB-118: an answer without the environment (older core) shows the runtime and says what is missing", async () => {
    mockServer(IDLE);
    show();
    expect(await screen.findByText("llama.cpp-win-x86_64-nvidia-cuda13-avx2@2.86.0")).toBeTruthy();
    expect(screen.getByText(/does not give the other environment data/)).toBeTruthy();
  });

  it("WEB-118: every field of the environment in order, a value the core cannot read as unknown", async () => {
    mockServer(IDLE, { ...CHECK, environment: ENV });
    show();
    const panel = (await screen.findByRole("heading", { name: "Environment" })).closest("section") as HTMLElement;
    await waitFor(() => expect(within(panel).getAllByRole("term")).toHaveLength(10));
    const rows = within(panel).getAllByRole("term").map((dt) => [dt.textContent, dt.nextElementSibling?.textContent]);
    expect(rows).toEqual([
      ["GPU", "NVIDIA GeForce RTX 2070"], ["Total VRAM", "8192 MiB"], ["Driver", "617.42"],
      ["LM Studio", "unknownread at a model load; a check loads no model"],
      ["GGUF runtime", "llama.cpp-win-x86_64-nvidia-cuda13-avx2@2.86.0"], ["SDK", "unknown"], ["Harness", "0.3.0"],
      ["Operating system", "Windows-10-10.0.19045-SP0"], ["Python", "3.15.2"], ["Node.js", "26.13.0"],
    ]);
    expect(within(panel).queryByText(/does not give the other environment data/)).toBeNull();
  });

  it("WEB-118: the environment in Hungarian, and before a check only a note", async () => {
    mockServer(RUNNING, { ...CHECK, environment: ENV });
    show("hu");
    const panel = (await screen.findByRole("heading", { name: "Környezet" })).closest("section") as HTMLElement;
    expect(within(panel).getByText("A gép ellenőrzése után jelenik meg.")).toBeTruthy(); // no check during a run
    expect(within(panel).queryAllByRole("term")).toHaveLength(0);
  });

  it("WEB-99: the step bar and the button lead to the Models view", async () => {
    mockServer(IDLE);
    show();
    await screen.findByRole("table");
    const steps = screen.getByRole("list", { name: "Steps" });
    expect(within(steps).getByRole("link", { name: "Models" }).getAttribute("href")).toBe("/models");
    expect(screen.getAllByRole("link", { name: /Models/ }).map((a) => a.getAttribute("href"))).toEqual(["/models", "/models"]);
  });
});
