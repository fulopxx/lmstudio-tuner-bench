// The frame of step E1: header switches (mode, theme, language; K11), page head (T2, T3) and step bar.
import { fireEvent, render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { describe, expect, it } from "vitest";
import { AppRoutes, Providers } from "../App";
import { StepBar } from "./StepBar";

function app(path = "/") {
  return render(
    <Providers>
      <MemoryRouter initialEntries={[path]}>
        <AppRoutes />
      </MemoryRouter>
    </Providers>,
  );
}

describe("header", () => {
  it("starts in English and switches to Hungarian, and keeps the choice", () => {
    app();
    expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("Overview");
    fireEvent.click(screen.getByRole("button", { name: "HU" }));
    expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("Áttekintés");
    expect(document.documentElement.lang).toBe("hu");
    expect(localStorage.getItem("bench.lang")).toBe("hu");
  });

  it("switches the mode shown above the title", () => {
    app();
    expect(screen.getByText("Advanced mode")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Beginner" }));
    expect(screen.getByText("Beginner mode")).toBeTruthy();
    expect(localStorage.getItem("bench.mode")).toBe("beginner");
  });

  it("switches the theme on the html element", () => {
    app();
    const group = screen.getByRole("group", { name: "Theme" });
    fireEvent.click(within(group).getByRole("button", { name: "Dark" }));
    expect(document.documentElement.getAttribute("data-mantine-color-scheme")).toBe("dark");
    expect(within(group).getByRole("button", { name: "Dark" }).getAttribute("aria-pressed")).toBe("true");
    fireEvent.click(within(group).getByRole("button", { name: "Light" }));
    expect(document.documentElement.getAttribute("data-mantine-color-scheme")).toBe("light");
  });

  it("shows no screen code (T3)", () => {
    app();
    expect(document.body.textContent).not.toMatch(/\b[HK]\d\b/);
  });

  it("shows a page for an unknown address", () => {
    app("/no-such-view");
    expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("Page not found");
  });
});

describe("step bar", () => {
  function bar(mode: "beginner" | "advanced") {
    return render(
      <Providers mode={mode}>
        <MemoryRouter><StepBar active="measure" done={["machine", "models", "plan"]} percent={41.6} /></MemoryRouter>
      </Providers>,
    );
  }

  it("marks done and active steps and shows the percentage on Measure", () => {
    bar("advanced");
    const items = screen.getAllByRole("listitem");
    expect(items).toHaveLength(6);
    expect(items[0].className).toContain("done");
    expect(items[3].getAttribute("aria-current")).toBe("step");
    expect(items[3].textContent).toContain("42 %");
    expect(items[5].textContent).toContain("Export");
  });

  it("calls step 6 Set up for the beginner", () => {
    bar("beginner");
    expect(screen.getAllByRole("listitem")[5].textContent).toContain("Set up");
  });
});
