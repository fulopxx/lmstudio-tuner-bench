// One notice for the page while the server does not answer (WEB-61), instead of an error in every panel: since when,
// that the runs go on without it, how to start it, whether the page still asks (WEB-59, WEB-62), and a button that
// asks again at once (WEB-63). The page cannot start the server itself (connection.ts). When the server serves a newer
// build than the one this page runs, the notice offers a reload (WEB-75); it never reloads by itself, because a value
// typed into the page would be lost.
import { RefreshCw, RotateCw, Unplug } from "lucide-react";
import { retryNow, useConnection } from "../api/connection";
import { clock } from "../format";
import { useI18n } from "../i18n/i18n";

export function ConnectionNotice({ reload = () => window.location.reload() }: { reload?: () => void }) {
  const { t, lang } = useI18n();
  const c = useConnection();
  if (c.since === null) {
    if (!c.stale) return null;
    return (
      <div className="connection stale" role="status">
        <RotateCw size={18} aria-hidden="true" />
        <p>{t("connection.stale")}</p>
        <button type="button" className="btn small" onClick={reload}>
          <RefreshCw size={14} aria-hidden="true" /> {t("connection.reload")}
        </button>
      </div>
    );
  }
  return (
    <div className="connection" role="alert">
      <Unplug size={18} aria-hidden="true" />
      <div>
        <p><strong>{t("connection.lost", { time: clock(c.since / 1000, lang) })}</strong> {t("connection.runsGoOn")}</p>
        <p>
          {t("connection.start")} <code>python -m web.server</code>
          {" · "}
          {t(c.gaveUp ? "connection.stopped" : "connection.asking")}
        </p>
      </div>
      <button type="button" className="btn small" onClick={retryNow}>
        <RefreshCw size={14} aria-hidden="true" /> {t("connection.retry")}
      </button>
    </div>
  );
}
