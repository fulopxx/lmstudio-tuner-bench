// The description of a failure rule (IF-62): the core gives a short English text per rule id in `rule_descriptions`;
// the Hungarian interface takes the Hungarian text of the rule from `bench rules` (IF-66, WEB-89, WEB-117) and falls
// back to the core's English text for a rule without one, so a new or changed rule of the core is never hidden.
// A numbered id such as `same_call_4_times` matches the entry `same_call_{n}_times`, with {n} filled in.
import type { RulesDoc } from "../../api/types";
import type { Lang } from "../../i18n/i18n";

/** The texts of `bench rules` in one language by rule id; a rule without a text in that language is left out. */
export function ruleTable(doc: RulesDoc | null | undefined, lang: Lang): Record<string, string> | undefined {
  if (!doc || lang === "en") return undefined; // the English text comes with the attempt (`rule_descriptions`)
  const table: Record<string, string> = {};
  for (const r of doc.rules) {
    const text = lang === "hu" ? r.description_hu : null;
    if (text) table[r.id] = text;
  }
  return table;
}

/** The text of a rule from the table of the page's language, or the core's text, or null when neither exists. */
export function ruleText(rule: string | null | undefined, core: Record<string, string> | undefined,
  table: Record<string, string> | undefined): string | null {
  if (!rule) return null;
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
