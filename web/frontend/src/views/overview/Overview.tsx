// Overview (advanced mode): the active run, the machine in short and the run list. The state of the active run is
// asked every 3 s while the page is open (WEB-40); the run list is read again when that state changes.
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
      <div className="cols c-3-2">
        <ActiveRun status={st} error={status.error} />
        <MachineShort runActive={isActive(st)} />
      </div>
      <RunList runs={runs.data?.runs ?? null} error={runs.error} />
    </main>
  );
}
