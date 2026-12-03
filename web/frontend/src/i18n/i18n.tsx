// Texts of the interface (WEB-43): every text comes from en.json or hu.json through t(). The keys are typed from
// en.json, so a missing key is a type error; i18n.test.ts checks that hu.json has the same keys and placeholders.
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import en from "./en.json";
import hu from "./hu.json";

export type Lang = "en" | "hu";
export type TextKey = keyof typeof en;
export type Params = Record<string, string | number>;

export const LANGS: readonly Lang[] = ["en", "hu"];
export const TEXTS: Record<Lang, Record<TextKey, string>> = { en, hu };
const STORAGE_KEY = "bench.lang";

/** The text of `key` in `lang`, with every {name} replaced by params[name]. */
export function translate(lang: Lang, key: TextKey, params?: Params): string {
  const text = TEXTS[lang][key] ?? TEXTS.en[key] ?? key;
  return params ? text.replace(/\{(\w+)\}/g, (all, name: string) => (name in params ? String(params[name]) : all)) : text;
}

type I18n = { lang: Lang; setLang: (lang: Lang) => void; t: (key: TextKey, params?: Params) => string };
const I18nContext = createContext<I18n | null>(null);

function storedLang(): Lang {
  const value = typeof localStorage === "undefined" ? null : localStorage.getItem(STORAGE_KEY);
  return value === "hu" ? "hu" : "en"; // English is the default (requirements section 1)
}

export function I18nProvider({ children, initial }: { children: ReactNode; initial?: Lang }) {
  const [lang, setLangState] = useState<Lang>(() => initial ?? storedLang());
  const setLang = useCallback((next: Lang) => {
    setLangState(next);
    localStorage.setItem(STORAGE_KEY, next);
  }, []);
  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);
  const value = useMemo<I18n>(() => ({ lang, setLang, t: (key, params) => translate(lang, key, params) }), [lang, setLang]);
  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useI18n(): I18n {
  const value = useContext(I18nContext);
  if (!value) throw new Error("useI18n outside I18nProvider");
  return value;
}
