// User mode (web concept: beginner and advanced; the switch is in the header, K11). Only the presentation depends on
// it: both modes read the same runs. Kept in the browser like the language; the first-start question comes with the
// beginner views (step F).
import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from "react";

export type Mode = "beginner" | "advanced";
const STORAGE_KEY = "bench.mode";

type ModeState = { mode: Mode; setMode: (mode: Mode) => void };
const ModeContext = createContext<ModeState | null>(null);

function storedMode(): Mode {
  const value = typeof localStorage === "undefined" ? null : localStorage.getItem(STORAGE_KEY);
  return value === "beginner" ? "beginner" : "advanced";
}

export function ModeProvider({ children, initial }: { children: ReactNode; initial?: Mode }) {
  const [mode, setModeState] = useState<Mode>(() => initial ?? storedMode());
  const setMode = useCallback((next: Mode) => {
    setModeState(next);
    localStorage.setItem(STORAGE_KEY, next);
  }, []);
  const value = useMemo(() => ({ mode, setMode }), [mode, setMode]);
  return <ModeContext.Provider value={value}>{children}</ModeContext.Provider>;
}

export function useMode(): ModeState {
  const value = useContext(ModeContext);
  if (!value) throw new Error("useMode outside ModeProvider");
  return value;
}
