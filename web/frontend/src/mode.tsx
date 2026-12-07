// User mode (web concept: beginner and advanced; the switch is in the header, K11). Only the presentation depends on
// it: both modes read the same runs. Kept in the browser like the language; while none is stored, the interface asks
// before the first view (WEB-139, WEB-140; ModeQuestion.tsx).
import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from "react";

export type Mode = "beginner" | "advanced";
const STORAGE_KEY = "bench.mode";

type ModeState = {
  mode: Mode; setMode: (mode: Mode) => void;
  /** false while the browser has no stored mode: the mode question is shown (WEB-139) */
  chosen: boolean;
};
const ModeContext = createContext<ModeState | null>(null);

function storedMode(): Mode | null {
  const value = typeof localStorage === "undefined" ? null : localStorage.getItem(STORAGE_KEY);
  return value === "beginner" || value === "advanced" ? value : null;
}

export function ModeProvider({ children, initial }: { children: ReactNode; initial?: Mode }) {
  const [stored] = useState(() => (initial ? null : storedMode()));
  // behind the question the advanced Overview stays (wireframe of concept v2.1, section 6.5)
  const [mode, setModeState] = useState<Mode>(() => initial ?? stored ?? "advanced");
  const [chosen, setChosen] = useState(() => !!initial || stored !== null);
  const setMode = useCallback((next: Mode) => {
    setModeState(next);
    setChosen(true);
    localStorage.setItem(STORAGE_KEY, next);
  }, []);
  const value = useMemo(() => ({ mode, setMode, chosen }), [mode, setMode, chosen]);
  return <ModeContext.Provider value={value}>{children}</ModeContext.Provider>;
}

export function useMode(): ModeState {
  const value = useContext(ModeContext);
  if (!value) throw new Error("useMode outside ModeProvider");
  return value;
}
