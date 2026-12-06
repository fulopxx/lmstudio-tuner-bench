// Typed client of the server routes (architecture section 11.4). Every document is checked for its schema_version
// before a view uses it (WEB-44); an error document of the command line or the server becomes an ApiError.

import { reportAnswer, reportNoAnswer } from "./connection";

/** WEB-74: the build of the interface the server serves, on every API answer */
export const BUILD_HEADER = "X-Bench-Web-Build";

export const API = "/api/v1";
export const KNOWN_SCHEMA_VERSION = 1;

/** An answer the view cannot use: an error document (409, 422, 500, ...), an unknown version or a broken answer. */
export class ApiError extends Error {
  constructor(
    message: string,
    readonly route: string,
    readonly status: number | null,
    readonly kind: "error" | "version" | "network",
  ) {
    super(message);
  }
}

type Params = Record<string, string | number | boolean | undefined>;

function url(route: string, params?: Params): string {
  const query = new URLSearchParams();
  for (const [k, v] of Object.entries(params ?? {})) if (v !== undefined) query.set(k, String(v));
  const q = query.toString();
  return `${API}${route}${q ? `?${q}` : ""}`;
}

/** GET a route and return its document, checked for its version. */
export async function getDoc<T extends { schema_version: number }>(route: string, params?: Params): Promise<T> {
  let res: Response;
  try {
    res = await fetch(url(route, params), { headers: { Accept: "application/json" } });
  } catch (e) {
    reportNoAnswer();
    throw new ApiError(e instanceof Error ? e.message : String(e), route, null, "network");
  }
  let doc: unknown;
  try {
    doc = await res.json();
  } catch {
    reportNoAnswer(); // e.g. the development proxy answering for a server that is down
    throw new ApiError(`answer of ${route} is not JSON (HTTP ${res.status})`, route, res.status, "network");
  }
  reportAnswer(res.headers.get(BUILD_HEADER));
  const d = doc as { schema_version?: unknown; error?: { message?: unknown } };
  if (d && typeof d === "object" && d.error && typeof d.error === "object") {
    throw new ApiError(String(d.error.message ?? "error"), route, res.status, "error");
  }
  if (!res.ok) throw new ApiError(`HTTP ${res.status}`, route, res.status, "error");
  if (d?.schema_version !== KNOWN_SCHEMA_VERSION) {
    throw new ApiError(`schema_version ${String(d?.schema_version)}`, route, res.status, "version");
  }
  return doc as T;
}

/** POST a JSON body to a route (step E8: the export) and return its document, checked like getDoc, with the answer's
 *  headers (the export id comes in a header, the document stays the command's own). */
export async function postDoc<T extends { schema_version: number }>(route: string, body: unknown):
  Promise<{ doc: T; headers: Headers }> {
  let res: Response;
  try {
    res = await fetch(`${API}${route}`, {
      method: "POST",
      headers: { Accept: "application/json", "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  } catch (e) {
    reportNoAnswer();
    throw new ApiError(e instanceof Error ? e.message : String(e), route, null, "network");
  }
  let doc: unknown;
  try {
    doc = await res.json();
  } catch {
    reportNoAnswer();
    throw new ApiError(`answer of ${route} is not JSON (HTTP ${res.status})`, route, res.status, "network");
  }
  reportAnswer(res.headers.get(BUILD_HEADER));
  const d = doc as { schema_version?: unknown; error?: { message?: unknown } };
  if (d && typeof d === "object" && d.error && typeof d.error === "object") {
    throw new ApiError(String(d.error.message ?? "error"), route, res.status, "error");
  }
  if (!res.ok) throw new ApiError(`HTTP ${res.status}`, route, res.status, "error");
  if (d?.schema_version !== KNOWN_SCHEMA_VERSION) {
    throw new ApiError(`schema_version ${String(d?.schema_version)}`, route, res.status, "version");
  }
  return { doc: doc as T, headers: res.headers };
}
