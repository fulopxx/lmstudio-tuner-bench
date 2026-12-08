// The application frame: providers, header and the routes. Every run view gets its own address (architecture
// section 11.1, decision 4); the views come in steps E3 to F4; `/` and a finished sweep depend on the mode (step F4).
import { MantineProvider } from "@mantine/core";
import type { ReactNode } from "react";
import { Navigate, Route, Routes } from "react-router";
import { ConnectionNotice } from "./components/ConnectionNotice";
import { Header } from "./components/Header";
import { ModeQuestion } from "./components/ModeQuestion";
import { I18nProvider, type Lang } from "./i18n/i18n";
import { ModeProvider, useMode, type Mode } from "./mode";
import { cssVariablesResolver, theme } from "./theme/theme";
import { AttemptView } from "./views/attempt/AttemptView";
import { modeTarget, type PageId } from "./views/beginner/modeRoute";
import { ResultView } from "./views/beginner/ResultView";
import { StartView } from "./views/beginner/StartView";
import { EvaluateView } from "./views/evaluate/EvaluateView";
import { ExportView } from "./views/export/ExportView";
import { MachineView } from "./views/machine/MachineView";
import { MeasureView } from "./views/measure/MeasureView";
import { ModelsView } from "./views/models/ModelsView";
import { NotFound } from "./views/NotFound";
import { Overview } from "./views/overview/Overview";
import { PlanView } from "./views/plan/PlanView";
import { RunRoute } from "./views/run/RunRoute";

export function Providers(props: { children: ReactNode; lang?: Lang; mode?: Mode; scheme?: "light" | "dark" }) {
  return (
    <MantineProvider theme={theme} cssVariablesResolver={cssVariablesResolver} defaultColorScheme={props.scheme ?? "light"}>
      <I18nProvider initial={props.lang}>
        <ModeProvider initial={props.mode}>{props.children}</ModeProvider>
      </I18nProvider>
    </MantineProvider>
  );
}

/** `/`: the Overview in advanced mode, the beginner start in beginner mode (web concept section 7, WEB-141). */
function Home() {
  return useMode().mode === "beginner" ? <StartView /> : <Overview />;
}

/** WEB-156: a page the beginner start covers goes to it in beginner mode. */
function ModePage({ page, children }: { page: PageId; children: ReactNode }) {
  const to = modeTarget(page, useMode().mode);
  return to ? <Navigate to={to} replace /> : children;
}

export function AppRoutes() {
  return (
    <>
      <Header />
      <ConnectionNotice />
      <ModeQuestion />
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/machine" element={<ModePage page="machine"><MachineView /></ModePage>} />
        <Route path="/models" element={<ModePage page="models"><ModelsView /></ModePage>} />
        <Route path="/plan" element={<ModePage page="plan"><PlanView /></ModePage>} />
        <Route path="/runs/:run" element={<RunRoute />} />
        <Route path="/runs/:run/measure" element={<MeasureView />} />
        <Route path="/runs/:run/evaluate" element={<EvaluateView />} />
        <Route path="/runs/:run/result" element={<ResultView />} />
        <Route path="/runs/:run/attempts/:attempt" element={<AttemptView />} />
        <Route path="/export" element={<ModePage page="export"><ExportView /></ModePage>} />
        <Route path="*" element={<NotFound />} />
      </Routes>
    </>
  );
}
