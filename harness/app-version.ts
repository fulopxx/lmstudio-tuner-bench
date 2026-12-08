// Prints the version of the running LM Studio application as the SDK reports it (IF-76).
//
//   cd harness && node app-version.ts
//
// On success the last stdout line is "RESULT:" followed by JSON {"app": "<version>+<build>"}. Any failure exits
// non-zero with the message on stderr; the caller then records no version instead of guessing one. Nothing is
// loaded, nothing is changed.
import { readFileSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import { LMStudioClient } from "@lmstudio/sdk";

const TIMEOUT_MS = 15_000;

const fail = (e: unknown): never => {
  process.stderr.write(String((e as Error)?.message ?? e).slice(0, 800) + "\n");
  process.exit(1);
};
process.on("unhandledRejection", fail);

/** LM Studio writes the port of its own API (not the one of `lms server start`) into this file. */
function apiBaseUrl(): string {
  const file = process.env.LMS_API_FILE
    ?? join(homedir(), ".lmstudio", "apps", "bionic", ".internal", "http-server.json");
  const { host, port } = JSON.parse(readFileSync(file, "utf8"));
  return `ws://${host}:${port}`;
}

try {
  const timer = setTimeout(() => fail("no answer from LM Studio within " + TIMEOUT_MS / 1000 + " s"), TIMEOUT_MS);
  const client = new LMStudioClient({ baseUrl: apiBaseUrl() });
  const v = await client.system.getLMStudioVersion();
  clearTimeout(timer);
  await client[Symbol.asyncDispose]();
  process.stdout.write("\nRESULT:" + JSON.stringify({ app: `${v.version}+${v.build}` }) + "\n", () => process.exit(0));
} catch (e) {
  fail(e);
}
