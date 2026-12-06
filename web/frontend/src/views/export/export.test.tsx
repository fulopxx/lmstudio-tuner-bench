// The Export view of step E8 against a mocked server: formats and their availability (WEB-105, WEB-106), the language
// only where the core says so (WEB-107), the runs (WEB-108 to WEB-110), the command line (WEB-111), the export and its
// files (WEB-112, WEB-113), a partial export (WEB-114), a refusal (WEB-115) and the entries (WEB-116).
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { Providers } from "../../App";
import { StepBar } from "../../components/StepBar";
import { EvaluateView } from "../evaluate/EvaluateView";
import { command, ExportView, fileName, size } from "./ExportView";

const SV = { schema_version: 1 };
const FORMATS = {
  ...SV,
  formats: [
    { format: "xlsx", available: true, reason: null, install: null, language: true },
    { format: "csv", available: true, reason: null, install: null, language: false },
    { format: "md", available: true, reason: null, install: null, language: true },
    { format: "json", available: true, reason: null, install: null, language: false },
  ],
};
const NO_XLSX = {
  ...SV,
  formats: FORMATS.formats.map((f) => f.format === "xlsx"
    ? { ...f, available: false, reason: "XlsxWriter is not installed", install: "python -m pip install -r requirements.txt" } : f),
};
const RUNS = {
  ...SV,
  runs: [
    { run: "20261127_022416", kind: "agent", state: "done", alive: false, started: null, done: 10, total: 10, closed_from: null, parent: null },
    { run: "20261126_013626", kind: "sweep", state: "paused", alive: false, started: null, done: 3, total: 8, closed_from: null, parent: null },
  ],
};
const MANIFEST = {
  ...SV, export_schema_version: 1, format: "xlsx", language: "en", partial: false,
  runs: [{ run: "20261127_022416", kind: "agent", state: "done", done: 10, total: 10, partial: false }],
  files: [{ path: "F:\\repo\\report\\web\\20261206_101010_abcdef\\bench-export.xlsx", table: "workbook", bytes: 412345 }],
};
const PARTIAL = {
  ...MANIFEST, partial: true,
  runs: [...MANIFEST.runs, { run: "20261126_013626", kind: "sweep", state: "paused", done: 3, total: 8, partial: true }],
};

type Call = { method: string; path: string; body: unknown };

function mockServer({ formats = FORMATS as unknown, answer = MANIFEST as unknown, status = 200, hold = false } = {}) {
  const calls: Call[] = [];
  let release: () => void = () => undefined;
  const held = new Promise<void>((r) => { release = r; });
  vi.stubGlobal("fetch", vi.fn(async (url: string, init?: RequestInit) => {
    const path = url.replace("/api/v1", "").split("?")[0];
    const method = init?.method ?? "GET";
    calls.push({ method, path, body: init?.body ? JSON.parse(String(init.body)) : null });
    if (method === "POST" && path === "/exports") {
      if (hold) await held;
      return new Response(JSON.stringify(answer), { status, headers: status === 200 ? { "X-Bench-Export": "20261206_101010_abcdef" } : {} });
    }
    const body: object = path === "/exports/formats" ? (formats as object) : path === "/runs" ? RUNS
      : path.endsWith("/status") ? { ...SV, run: "20261127_022416", kind: "agent", state: "done", alive: false, finished: true }
        : { ...SV, error: { message: "no route" } };
    return new Response(JSON.stringify(body), { status: body && "error" in body ? 404 : 200 });
  }));
  return { calls, release };
}

function show(path = "/export", lang: "en" | "hu" = "en", download = vi.fn()) {
  render(
    <Providers lang={lang} mode="advanced">
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/export" element={<ExportView download={download} />} />
          <Route path="/runs/:run/evaluate" element={<EvaluateView />} />
        </Routes>
      </MemoryRouter>
    </Providers>,
  );
  return download;
}

const posts = (calls: Call[]) => calls.filter((c) => c.method === "POST");

afterEach(() => vi.unstubAllGlobals());

describe("Export view", () => {
  it("WEB-105: offers the formats of the core and chooses the first available one", async () => {
    mockServer();
    show("/export?run=20261127_022416");
    const radios = await screen.findAllByRole("radio");
    expect(radios.map((r) => (r as HTMLInputElement).value)).toEqual(["xlsx", "csv", "md", "json"]);
    await waitFor(() => expect((radios[0] as HTMLInputElement).checked).toBe(true));
  });

  it("WEB-105, WEB-106: a format the core reports as not available cannot be chosen; its reason and install command are shown", async () => {
    mockServer({ formats: NO_XLSX });
    show("/export?run=20261127_022416");
    const xlsx = (await screen.findAllByRole("radio"))[0] as HTMLInputElement;
    expect(xlsx.disabled).toBe(true);
    await waitFor(() => expect((screen.getAllByRole("radio")[1] as HTMLInputElement).checked).toBe(true));
    expect(screen.getByText(/XlsxWriter is not installed/)).toBeTruthy();
    expect(screen.getByText("python -m pip install -r requirements.txt")).toBeTruthy();
  });

  it("WEB-107: the language only for a language-dependent format, and --lang only with it", async () => {
    const { calls } = mockServer({ answer: { ...MANIFEST, format: "csv", language: null } });
    show("/export?run=20261127_022416", "hu");
    await screen.findAllByRole("radio");
    await waitFor(() => expect(screen.getByRole("group", { name: "Nyelv" })).toBeTruthy());
    fireEvent.click(screen.getAllByRole("radio")[1]); // csv
    expect(screen.queryByRole("group", { name: "Nyelv" })).toBeNull();
    expect(screen.getByText("Nincs nyelvválasztás: ez a formátum nyelvfüggetlen.")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: /Exportálás és letöltés/ }));
    await waitFor(() => expect(posts(calls)).toHaveLength(1));
    expect(posts(calls)[0].body).toEqual({ runs: ["20261127_022416"], format: "csv", with_events: false });
  });

  it("WEB-107, WEB-111: the language of the page is passed with xlsx and shown in the command", async () => {
    const { calls } = mockServer();
    show("/export?run=20261127_022416", "hu");
    await waitFor(() => expect(screen.getByText(/--format xlsx --lang hu/)).toBeTruthy());
    expect(screen.getByText("bench export 20261127_022416 --format xlsx --lang hu --out <a szerver mappája>")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: /Exportálás és letöltés/ }));
    await waitFor(() => expect(posts(calls)).toHaveLength(1));
    expect(posts(calls)[0].body).toEqual({ runs: ["20261127_022416"], format: "xlsx", with_events: false, lang: "hu" });
  });

  it("WEB-108, WEB-110: the run of the address is chosen; runs can be added and removed", async () => {
    mockServer();
    show("/export?run=20261127_022416");
    await screen.findAllByRole("radio");
    expect(await screen.findByText(/20261127_022416 --format/)).toBeTruthy();
    const select = await screen.findByRole("combobox", { name: "Add run" });
    await waitFor(() => expect(within(select).getAllByRole("option")).toHaveLength(2)); // the chosen run is not offered
    fireEvent.change(select, { target: { value: "20261126_013626" } });
    fireEvent.click(screen.getByRole("button", { name: "Add" }));
    expect(screen.getByText(/bench export 20261127_022416 20261126_013626 --format/)).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Remove run 20261127_022416" }));
    expect(screen.getByText(/bench export 20261126_013626 --format/)).toBeTruthy();
  });

  it("WEB-109: without a run the export is disabled with its reason", async () => {
    const { calls } = mockServer();
    show("/export");
    await screen.findAllByRole("radio");
    expect(screen.getByText("Choose at least one run to export.")).toBeTruthy();
    expect(screen.getByText("Export disabled: no run chosen.")).toBeTruthy();
    const go = screen.getByRole("button", { name: /Export and download/ }) as HTMLButtonElement;
    expect(go.disabled).toBe(true);
    fireEvent.click(go);
    expect(posts(calls)).toHaveLength(0);
  });

  it("WEB-112: the export control is disabled while the export runs", async () => {
    const { calls, release } = mockServer({ hold: true });
    show("/export?run=20261127_022416");
    await waitFor(() => expect((screen.getAllByRole("radio")[0] as HTMLInputElement).checked).toBe(true));
    fireEvent.click(screen.getByRole("button", { name: /Export and download/ }));
    const busy = await screen.findByRole("button", { name: /Exporting/ }) as HTMLButtonElement;
    expect(busy.disabled).toBe(true);
    fireEvent.click(busy);
    expect(posts(calls)).toHaveLength(1);
    release();
    await screen.findByRole("button", { name: /Export and download/ });
  });

  it("WEB-113: lists the files of the manifest and starts the download of the export", async () => {
    mockServer();
    const download = show("/export?run=20261127_022416");
    await waitFor(() => expect((screen.getAllByRole("radio")[0] as HTMLInputElement).checked).toBe(true));
    fireEvent.click(screen.getByRole("button", { name: /Export and download/ }));
    expect(await screen.findByText("bench-export.xlsx")).toBeTruthy();
    expect(screen.getByText("workbook")).toBeTruthy();
    expect(screen.getByText("412 kB")).toBeTruthy();
    expect(download).toHaveBeenCalledWith("/api/v1/exports/20261206_101010_abcdef/download");
    expect(screen.getByRole("link", { name: "Download again" }).getAttribute("href"))
      .toBe("/api/v1/exports/20261206_101010_abcdef/download");
    expect(screen.queryByText(/Partial export/)).toBeNull();
  });

  it("WEB-114: a partial export names each unfinished run with its state and counts", async () => {
    mockServer({ answer: PARTIAL });
    show("/export?run=20261127_022416&run=20261126_013626");
    await waitFor(() => expect((screen.getAllByRole("radio")[0] as HTMLInputElement).checked).toBe(true));
    fireEvent.click(screen.getByRole("button", { name: /Export and download/ }));
    expect(await screen.findByText(/Partial export/)).toBeTruthy();
    expect(screen.getByText("20261126_013626 · paused · 3 of 8")).toBeTruthy();
    expect(screen.queryByText(/20261127_022416 · done/)).toBeNull();
  });

  it("WEB-115: a refusal of the core is shown with its message and nothing is downloaded", async () => {
    const message = "run 20261127_022416 is running; export it when it has finished or after pausing it";
    mockServer({ answer: { ...SV, error: { message, code: 2 } }, status: 409 });
    const download = show("/export?run=20261127_022416");
    await waitFor(() => expect((screen.getAllByRole("radio")[0] as HTMLInputElement).checked).toBe(true));
    fireEvent.click(screen.getByRole("button", { name: /Export and download/ }));
    expect((await screen.findByRole("alert")).textContent).toContain(message);
    expect(download).not.toHaveBeenCalled();
    expect(screen.queryByText("Exported:")).toBeNull();
  });

  it("WEB-116: the Evaluate view links the export of its run", async () => {
    mockServer();
    show("/runs/20261127_022416/evaluate");
    const link = await screen.findByRole("link", { name: /^Export$/ });
    expect(link.getAttribute("href")).toBe("/export?run=20261127_022416");
  });

  it("WEB-116: the Export step of the step bar opens the view without a run in advanced mode only", () => {
    const { unmount } = render(
      <Providers lang="en" mode="advanced"><MemoryRouter><StepBar active="machine" /></MemoryRouter></Providers>,
    );
    expect(screen.getByRole("link", { name: "Export" }).getAttribute("href")).toBe("/export");
    unmount();
    render(<Providers lang="en" mode="beginner"><MemoryRouter><StepBar active="machine" /></MemoryRouter></Providers>);
    expect(screen.queryByRole("link", { name: "Set up" })).toBeNull();
  });

  it("helpers: file name, size, command", () => {
    expect(fileName("F:\\a\\b\\x.csv")).toBe("x.csv");
    expect(fileName("/a/b/y.md")).toBe("y.md");
    expect(size(999)).toBe("999 B");
    expect(size(4321)).toBe("4.3 kB");
    expect(size(2_500_000)).toBe("2.5 MB");
    expect(command(["r1", "r2"], "md", "en", true, "<out>")).toBe("bench export r1 r2 --format md --lang en --with-events --out <out>");
  });
});
