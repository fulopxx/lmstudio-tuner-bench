// The description of a failure rule (IF-62): the core gives a short English text per rule id in `rule_descriptions`;
// the Hungarian interface translates it by rule id from rules.hu.json and falls back to the core's text for a rule it
// does not know, so a new or changed rule of the core is never hidden (agreed with the main session, 2026-12-04).
// A numbered id such as `same_call_4_times` matches the entry `same_call_{n}_times`, with {n} filled in.
import type { Lang } from "../../i18n/i18n";
import RULES_HU from "../../i18n/rules.hu.json";

const TABLES: Partial<Record<Lang, Record<string, string>>> = { hu: RULES_HU };

/** The text of a rule in the language of the page, or the core's text, or null when neither exists. */
export function ruleText(rule: string | null | undefined, lang: Lang, core: Record<string, string> | undefined): string | null {
  if (!rule) return null;
  const table = TABLES[lang];
  if (table) {
    if (rule in table) return table[rule];
    for (const [id, text] of Object.entries(table)) {
      if (!id.includes("{n}")) continue;
      const [head, tail] = id.split("{n}");
      const m = rule.startsWith(head) && rule.endsWith(tail) ? rule.slice(head.length, rule.length - tail.length) : "";
      if (/^\d+$/.test(m)) return text.replace("{n}", m);
    }
  }
  return core?.[rule] ?? null;
}

/** A matcher of an expected call argument (equals, one_of, any) as short text: `path="notes.txt"`. */
export function matcherText(arg: string, m: unknown): string {
  const v = (m ?? {}) as { equals?: unknown; one_of?: unknown[]; any?: unknown };
  if ("equals" in v) return `${arg}=${JSON.stringify(v.equals)}`;
  if (Array.isArray(v.one_of)) return `${arg}∈[${v.one_of.map((x) => JSON.stringify(x)).join(" | ")}]`;
  if ("any" in v) return `${arg}=*`;
  return `${arg}=${JSON.stringify(m)}`;
}

/** An expected call as short text: `read_file(path="notes.txt")`. */
export function expectedCallText(call: { name: string; arguments?: Record<string, unknown> }): string {
  return `${call.name}(${Object.entries(call.arguments ?? {}).map(([a, m]) => matcherText(a, m)).join(", ")})`;
}
