// No answer from the server (WEB-59 to WEB-63): one notice for the page, asking again every poll for a limited time,
// the data again without a reload when the server is back, and "Try again now".
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { Providers } from "../App";
import { resetConnection } from "../api/connection";
import { Overview } from "../views/overview/Overview";
import { ConnectionNotice } from "./ConnectionNotice";

const SV = { schema_version: 1 };
const IDLE = { ...SV, run: "20261203_065828", kind: "sweep", state: "done", alive: false, finished: true, total: 4, finished_jobs: 4 };
const RUNS = { ...SV, runs: [{ run: "20261203_065828", kind: "sweep", state: "done", alive: false, started: "2026-12-03T06:58:28", done: 4, total: 4, closed_from: null, parent: null }] };

/** A server that does not answer while `down()` is true. */
function server(down: () => boolean) {
  const calls: string[] = [];
  vi.stubGlobal("fetch", vi.fn(async (url: string) => {
    const path = url.replace("/api/v1", "").split("?")[0];
    calls.push(path);
    if (down()) throw new TypeError("Failed to fetch");
    const body = path === "/runs/current" ? IDLE : path === "/runs" ? RUNS : { ...SV, error: { message: "no route" } };
    return new Response(JSON.stringify(body), { status: path === "/runs/current" || path === "/runs" ? 200 : 404 });
  }));
  return calls;
}

function show(pollMs: number) {
  return render(
    <Providers>
      <MemoryRouter>
        <ConnectionNotice />
        <Routes><Route path="/" element={<Overview pollMs={pollMs} />} /></Routes>
      </MemoryRouter>
    </Providers>,
  );
}

afterEach(() => vi.unstubAllGlobals());

describe("no answer from the server", () => {
  it("WEB-61: one notice for the page, no error in the panels", async () => {
    server(() => true);
    show(30);
    const notice = await screen.findByRole("alert");
    expect(notice.textContent).toMatch(/No answer from the server since/);
    expect(notice.textContent).toMatch(/Runs go on without it/);
    expect(notice.textContent).toContain("python -m web.server");
    expect(screen.getAllByRole("alert")).toHaveLength(1);
  });

  it("keeps showing the data read before the loss", async () => {
    let down = false;
    server(() => down);
    show(30);
    expect(await screen.findByText("No active run.")).toBeTruthy();
    expect(await screen.findByText("20261203_065828")).toBeTruthy();
    down = true;
    await screen.findByRole("alert");
    await new Promise((r) => setTimeout(r, 150));
    expect(screen.getByText("No active run.")).toBeTruthy();
    expect(screen.getByText("20261203_065828")).toBeTruthy();
  });

  it("WEB-59, WEB-60: asks again while down and shows the data when the server is back, the run list too", async () => {
    let down = true;
    const calls = server(() => down);
    show(30);
    await screen.findByRole("alert");
    const before = calls.length;
    await waitFor(() => expect(calls.length).toBeGreaterThanOrEqual(before + 3)); // still asking
    expect(screen.getByRole("alert").textContent).toMatch(/asks again every 3 s for 2 minutes/);
    down = false;
    expect(await screen.findByText("No active run.")).toBeTruthy();
    expect(await screen.findByText("20261203_065828")).toBeTruthy(); // the run list, which does not poll
    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("WEB-59, WEB-62: stops asking after the limit and says so", async () => {
    resetConnection(150); // the limit of 2 minutes, shortened for the test
    const calls = server(() => true);
    show(30);
    await waitFor(() => expect(screen.getByRole("alert").textContent).toMatch(/has stopped asking/), { timeout: 2000 });
    const stopped = calls.length;
    await new Promise((r) => setTimeout(r, 200));
    expect(calls.length).toBe(stopped);
  });

  it("WEB-63: Try again now asks at once and starts a new period of asking", async () => {
    resetConnection(150);
    let down = true;
    const calls = server(() => down);
    show(30);
    await waitFor(() => expect(screen.getByRole("alert").textContent).toMatch(/has stopped asking/), { timeout: 2000 });
    const stopped = calls.length;
    fireEvent.click(screen.getByRole("button", { name: /Try again now/ }));
    await waitFor(() => expect(calls.length).toBeGreaterThan(stopped));
    expect(screen.getByRole("alert").textContent).toMatch(/asks again every 3 s/);
    down = false;
    fireEvent.click(screen.getByRole("button", { name: /Try again now/ }));
    expect(await screen.findByText("No active run.")).toBeTruthy();
    expect(screen.queryByRole("alert")).toBeNull();
  });
});
