// The working folder of the end-to-end tests (WEB-52, WEB-148): a copy of the recorded documents of web/fixtures/,
// which the fake command line reads at every call, and the state folder of the server. A test writes the status
// document of its state into it before it opens the page; the tests run one after the other (playwright.config.ts).
import { cpSync, mkdirSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";

/** The root of the repository (the tests run from web/frontend). */
export const ROOT = resolve(import.meta.dirname, "..", "..", "..");
export const WORK = join(tmpdir(), "lmstudio-tuner-bench-e2e");
export const FIXTURES = join(WORK, "fixtures");
export const STATE = join(WORK, "state");

/** A fresh working folder with every recorded document of web/fixtures/. */
export function prepare(): void {
  rmSync(WORK, { recursive: true, force: true });
  mkdirSync(STATE, { recursive: true });
  cpSync(join(ROOT, "web", "fixtures"), FIXTURES, { recursive: true });
}

/** A document the fake command line prints for exactly these arguments (format of web/tests/fake_bench.py). The
 *  name starts with "e2e_" so that it never replaces a recorded one. */
export function answer(name: string, argv: string[], stdout: unknown, exit = 0): void {
  writeFileSync(join(FIXTURES, `e2e_${name}.json`), JSON.stringify({ argv, exit, stdout }), "utf-8");
}
