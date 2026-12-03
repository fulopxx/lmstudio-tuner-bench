// The log panel: the last lines of the run's progress.log in a scrolling box. New lines are asked for every 3 s while
// the run is alive; a finished run is read once. While the last line is in view the box follows new lines (WEB-57);
// when the reader has scrolled up, new lines do not move the box (WEB-48), and the number of new lines is shown with
// a button that goes to the last line (WEB-49).
import { ArrowDownToLine, SquareTerminal } from "lucide-react";
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { MAX_LINES, useLog } from "../../api/useLog";
import { ApiErrorNote } from "../../components/ApiErrorNote";
import { useI18n } from "../../i18n/i18n";

/** How close to the bottom, in pixels, still counts as "at the last line". */
export const AT_END_PX = 24;

export function LogPanel({ run, alive, pollMs }: { run: string | null; alive: boolean; pollMs: number }) {
  const { t } = useI18n();
  const log = useLog(run, alive ? pollMs : null);
  const box = useRef<HTMLPreElement>(null);
  const [follow, setFollow] = useState(true);
  const [seen, setSeen] = useState(0); // lines received while the last line was in view
  const fresh = follow ? 0 : Math.max(0, log.received - seen);

  const toEnd = () => {
    const el = box.current;
    if (el) el.scrollTop = el.scrollHeight;
  };

  useLayoutEffect(() => {
    if (follow) {
      toEnd();
      setSeen(log.received);
    } else if (log.received < seen) {
      setSeen(0); // the log was read again from its start (the run ended)
    }
  }, [log.lines, log.received, follow, seen]);

  useEffect(() => setFollow(true), [run]);

  return (
    <section className="panel">
      <div className="panel-head">
        <SquareTerminal size={16} aria-hidden="true" /><h2>{t("measure.log")}</h2>
        <span className="sub">{t("measure.logSub", { n: MAX_LINES })}</span>
        {!follow && (
          <div className="actions">
            <button type="button" className="btn small" onClick={() => { setFollow(true); toEnd(); }}>
              <ArrowDownToLine size={14} aria-hidden="true" />
              {fresh ? t("measure.toEndNew", { n: fresh }) : t("measure.toEnd")}
            </button>
          </div>
        )}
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
            const atEnd = el.scrollHeight - el.scrollTop - el.clientHeight < AT_END_PX;
            if (atEnd !== follow) {
              setFollow(atEnd);
              if (atEnd) setSeen(log.received);
            }
          }}
        >
          {log.lines.length ? log.lines.join("\n") : t("measure.logEmpty")}
        </pre>
      )}
    </section>
  );
}
