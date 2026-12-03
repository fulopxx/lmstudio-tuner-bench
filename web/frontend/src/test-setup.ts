// jsdom lacks matchMedia, which Mantine's colour scheme manager reads.
import { afterEach } from "vitest";
import { cleanup } from "@testing-library/react";
import { resetConnection } from "./api/connection";

if (!window.matchMedia) {
  window.matchMedia = (query: string) =>
    ({
      matches: false,
      media: query,
      onchange: null,
      addEventListener: () => {},
      removeEventListener: () => {},
      addListener: () => {},
      removeListener: () => {},
      dispatchEvent: () => false,
    }) as MediaQueryList;
}

afterEach(() => {
  cleanup();
  localStorage.clear();
  resetConnection();
});
