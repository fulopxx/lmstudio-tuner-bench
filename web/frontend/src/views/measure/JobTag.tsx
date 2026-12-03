// The status of a job or an attempt as a tag (T5: colour, dot and text). Known statuses are translated; an unknown
// one is shown as the core wrote it, so a new status of the core is never hidden.
import { useI18n, type TextKey } from "../../i18n/i18n";
import { NONE } from "../../format";

const STYLE: Record<string, string> = {
  ok: "done", done: "done", running: "run", fail: "fail", timeout: "fail", error: "fail", invalidated: "stop",
  stopped: "stop",
};

export function JobTag({ status }: { status: string | null | undefined }) {
  const { t } = useI18n();
  if (!status) return <span className="muted">{NONE}</span>;
  const label = status in STYLE ? t(`job.${status}` as TextKey) : status;
  return <span className={`tag ${STYLE[status] ?? "stop"}`}>{label}</span>;
}
