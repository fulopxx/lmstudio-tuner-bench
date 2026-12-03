// WEB-43: every text key exists in both languages, with the same placeholders, and no text is empty.
import { describe, expect, it } from "vitest";
import { LANGS, TEXTS, translate, type TextKey } from "./i18n";

const placeholders = (text: string) => [...text.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort();

describe("WEB-43 language files", () => {
  it("have the same keys", () => {
    expect(Object.keys(TEXTS.hu).sort()).toEqual(Object.keys(TEXTS.en).sort());
  });

  it("have the same placeholders per key", () => {
    for (const key of Object.keys(TEXTS.en) as TextKey[]) {
      expect(placeholders(TEXTS.hu[key]), key).toEqual(placeholders(TEXTS.en[key]));
    }
  });

  it("have no empty text", () => {
    for (const lang of LANGS) {
      for (const [key, text] of Object.entries(TEXTS[lang])) {
        expect(text.trim(), `${lang} ${key}`).not.toBe("");
      }
    }
  });

  it("fill placeholders", () => {
    expect(translate("en", "steps.done", { name: "Machine" })).toBe("Machine: done");
    expect(translate("hu", "steps.done", { name: "Gép" })).toBe("Gép: kész");
  });
});
