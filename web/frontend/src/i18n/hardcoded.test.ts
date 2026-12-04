// WEB-76: no text of the interface is written into a component (WEB-43). Reads every .tsx file of src/ except the tests
// and fails on a letter in JSX text or in a text attribute (aria-label, title, placeholder, alt) that does not come
// from t(). Commands shown as code (<code>, e.g. `bench check`) stay literal: they are the same in every language.
// A static check, not a parser: text between a tag or {expression} and the next one that looks like TypeScript (CODE)
// is not JSX text and is skipped.
import { describe, expect, it } from "vitest";

const LETTER = /[A-Za-zÀ-ž]/;
// Text between `}` and `{` or `<` that is TypeScript, not JSX: an operator or a keyword that follows a block, or the
// part of a template literal before its next `${`
const CODE = /[;=(),:?|&]|^(?:else|finally|catch|return|as|of|in)\b|\$$/;

/** The source of every component (.tsx) of src/, the tests left out; read by Vite, so no Node.js types are needed. */
const SOURCES = import.meta.glob(["../**/*.tsx", "!../**/*.test.tsx"], { query: "?raw", import: "default", eager: true }) as
  Record<string, string>;

/** The hard-coded texts of one component's source. */
export function hardcoded(source: string): string[] {
  const s = source
    .replace(/\/\*[\s\S]*?\*\//g, (c) => c.replace(/[^\n]/g, " ")) // block comments, JSX comments included
    .replace(/^\s*\/\/.*$/gm, "") // line comments
    .replace(/=>/g, "  "); // an arrow is not the end of a tag
  const found: string[] = [];
  // JSX text runs from the end of a tag or of an {expression} to the next tag or {expression}
  for (const m of s.matchAll(/([>}])([^<>{}]*)(?=[<{])/g)) {
    const text = m[2].trim();
    if (!LETTER.test(text) || CODE.test(text)) continue;
    const tag = s.slice(s.lastIndexOf("<", m.index), m.index + 1);
    if (/^<code\b/.test(tag)) continue;
    found.push(text);
  }
  for (const m of s.matchAll(/\b(?:aria-label|title|placeholder|alt)="([^"]*)"/g)) {
    if (LETTER.test(m[1])) found.push(m[1]);
  }
  return found;
}

describe("WEB-76 no hard-coded text in the components", () => {
  it("finds a hard-coded header, attribute and text, and lets t() and code through", () => {
    expect(hardcoded('<tr><th>KV</th><th className="num">{t("evaluate.col.offload")}</th></tr>')).toEqual(["KV"]);
    expect(hardcoded('<button title="Close">{t("x")}</button>')).toEqual(["Close"]);
    expect(hardcoded("<p>Kész · {n}</p>")).toEqual(["Kész ·"]);
    expect(hardcoded("<p>{t(\"a\")} <code>bench check</code> #</p>")).toEqual([]);
    expect(hardcoded("const [a, b] = useState<string | null>(null);\nreturn <p>{a}</p>;")).toEqual([]);
    expect(hardcoded("const p = `/runs/${run}/attempts/${id}`;\nreturn <p>{p} text</p>;")).toEqual(["text"]);
  });

  it("every component takes its texts from the language files", () => {
    expect(Object.keys(SOURCES).length).toBeGreaterThan(20); // the components were found
    const offenders = Object.entries(SOURCES).flatMap(([file, source]) =>
      hardcoded(source).map((text) => `${file}: ${JSON.stringify(text)}`));
    expect(offenders).toEqual([]);
  });
});
