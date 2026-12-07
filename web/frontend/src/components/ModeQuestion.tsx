// WEB-139, WEB-140: while the browser has no stored mode, the interface asks for it before the first view, Beginner
// preselected (wireframe of concept v2.1, section 6.5). The page behind stays unusable until a mode is chosen; the
// header switch changes the mode later.
import { Modal } from "@mantine/core";
import { useState } from "react";
import { useI18n, type TextKey } from "../i18n/i18n";
import { useMode, type Mode } from "../mode";

const MODES: readonly Mode[] = ["beginner", "advanced"];

export function ModeQuestion() {
  const { t } = useI18n();
  const { chosen, setMode } = useMode();
  const [pick, setPick] = useState<Mode>("beginner");
  return (
    <Modal opened={!chosen} onClose={() => {}} withCloseButton={false} closeOnEscape={false} closeOnClickOutside={false}
      centered size="lg" title={t("modeQuestion.title")}>
      <fieldset className="mode-question" aria-label={t("modeQuestion.title")}>
        {MODES.map((m) => (
          <label key={m} className={`mode-choice${pick === m ? " on" : ""}`}>
            <input type="radio" name="mode" value={m} checked={pick === m} onChange={() => setPick(m)} />
            <span>
              <strong>{t(`mode.${m}` as TextKey)}</strong>
              <span className="note">{t(`modeQuestion.${m}` as TextKey)}</span>
            </span>
          </label>
        ))}
      </fieldset>
      <p className="note">{t("modeQuestion.note")}</p>
      <div className="btn-row end">
        <button type="button" className="btn primary" onClick={() => setMode(pick)}>{t("modeQuestion.continue")}</button>
      </div>
    </Modal>
  );
}
