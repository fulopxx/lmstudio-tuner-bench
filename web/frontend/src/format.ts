// Number and time formats shared by the views. A missing value is shown as "–", never estimated (SD-04).
import type { Lang } from "./i18n/i18n";

export const NONE = "–";

/** Seconds as "m:ss" or "h:mm:ss". */
export function duration(seconds: number | null | undefined): string {
  if (seconds === null || seconds === undefined || !Number.isFinite(seconds) || seconds < 0) return NONE;
  const s = Math.round(seconds);
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const ss = String(s % 60).padStart(2, "0");
  return h ? `${h}:${String(m).padStart(2, "0")}:${ss}` : `${m}:${ss}`;
}

/** A Unix time in seconds as the local clock time "hh:mm:ss". */
export function clock(ts: number | null | undefined, lang: Lang): string {
  if (!ts) return NONE;
  return new Date(ts * 1000).toLocaleTimeString(lang === "hu" ? "hu-HU" : "en-GB", { hour12: false });
}

/** A number with a fixed count of decimals, or "–". */
export function num(value: number | null | undefined, decimals = 1): string {
  return value === null || value === undefined || !Number.isFinite(value) ? NONE : value.toFixed(decimals);
}
