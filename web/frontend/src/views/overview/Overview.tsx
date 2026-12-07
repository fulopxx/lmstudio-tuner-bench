// Overview (advanced mode): the active run, the machine in short and the run list. The state of the active run is
// asked every 3 s while the page is open (WEB-40); the run list is read again when that state changes. "New measurement"
// opens the Plan step (WEB-150); in beginner mode `/` is the beginner start instead (step F4, App.tsx).
import { Plus } from "lucide-react";
import { Link } from "react-router";
import { getDoc } from "../../api/client";
import type { RunsDoc, StatusDoc } from "../../api/types";
import { POLL_MS, usePoll } from "../../api/usePoll";
import { PageHead } from "../../components/PageHead";
import { useI18n } from "../../i18n/i18n";
import { ActiveRun, isActive } from "./ActiveRun";
import { MachineShort } from "./MachineShort";
import { RunList } from "./RunList";

export function Overview({ pollMs = POLL_MS }: { pollMs?: number }) {
  const { t } = useI18n();
  const status = usePoll(() => getDoc<StatusDoc>("/runs/current"), pollMs);
  const st = status.data;
  const runs = usePoll(() => getDoc<RunsDoc>("/runs"), null, `${st?.run ?? ""}:${st?.state ?? ""}:${st?.finished ?? ""}`);
  return (
    <main className="page">
      <PageHead title={t("overview.title")} subtitle={t("overview.subtitle")} />
      <div className="btn-row">
        <Link className="btn primary" to="/plan"><Plus size={14} aria-hidden="true" /> {t("overview.newMeasurement")}</Link>
      </div>
      <div className="cols c-3-2">
        <ActiveRun status={st} error={status.error} />
        <MachineShort runActive={isActive(st)} />
      </div>
      <RunList runs={runs.data?.runs ?? null} error={runs.error} />
    </main>
  );
}
