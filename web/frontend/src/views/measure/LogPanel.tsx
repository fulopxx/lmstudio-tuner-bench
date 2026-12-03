// The log panel: the last lines of the run's progress.log in a scrolling box that follows the end, unless the reader
// has scrolled up. New lines are asked for every 3 s while the run is alive; a finished run is read once.
import { SquareTerminal } from "lucide-react";
import { useEffect, useRef } from "react";
import { MAX_LINES, useLog } from "../../api/useLog";
import { ApiErrorNote } from "../../components/ApiErrorNote";
import { useI18n } from "../../i18n/i18n";

export function LogPanel({ run, alive, pollMs }: { run: string | null; alive: boolean; pollMs: number }) {
  const { t } = useI18n();
  const log = useLog(run, alive ? pollMs : null);
  const box = useRef<HTMLPreElement>(null);
  const follow = useRef(true);

  useEffect(() => {
    const el = box.current;
    if (el && follow.current) el.scrollTop = el.scrollHeight;
  }, [log.lines]);

  return (
    <section className="panel">
      <div className="panel-head">
        <SquareTerminal size={16} aria-hidden="true" /><h2>{t("measure.log")}</h2>
        <span className="sub">{t("measure.logSub", { n: MAX_LINES })}</span>
      </div>
      {log.error && <ApiErrorNote error={log.error} />}
      {log.missing && <p className="muted">{t("measure.noLog")}</p>}
      {!log.missing && (
        <pre
          ref={box}
          className="log"
          tabIndex={0}
          aria-label={t("measure.log")}
          onScroll={(e) => {
            const el = e.currentTarget;
            follow.current = el.scrollHeight - el.scrollTop - el.clientHeight < 24;
          }}
        >
          {log.lines.length ? log.lines.join("\n") : t("measure.logEmpty")}
        </pre>
      )}
    </section>
  );
}
