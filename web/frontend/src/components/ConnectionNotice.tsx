// One notice for the page while the server does not answer (WEB-61), instead of an error in every panel: since when,
// that the runs go on without it, how to start it, whether the page still asks (WEB-59, WEB-62), and a button that
// asks again at once (WEB-63). The page cannot start the server itself (connection.ts).
import { RefreshCw, Unplug } from "lucide-react";
import { retryNow, useConnection } from "../api/connection";
import { clock } from "../format";
import { useI18n } from "../i18n/i18n";

export function ConnectionNotice() {
  const { t, lang } = useI18n();
  const c = useConnection();
  if (c.since === null) return null;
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
