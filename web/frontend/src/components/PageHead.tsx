// Page head on every screen (T2, T3): the mode above, a larger title with the kind where it applies, a subtitle.
// Internal screen codes (H1, K2, ...) are never shown (T3).
import { useI18n } from "../i18n/i18n";
import { useMode } from "../mode";

export function PageHead({ title, subtitle }: { title: string; subtitle?: string }) {
  const { t } = useI18n();
  const { mode } = useMode();
  return (
    <div className="page-head">
      <p className="eyebrow">{t(mode === "beginner" ? "mode.beginner.eyebrow" : "mode.advanced.eyebrow")}</p>
      <h1 className="page-title">{title}</h1>
      {subtitle && <p className="subtitle">{subtitle}</p>}
    </div>
  );
}
