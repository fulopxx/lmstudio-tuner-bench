// The view of one run. Step E3 has the frame only, so that the links of the Overview lead somewhere; the Measure
// and Evaluate views of each kind come in steps E4 and E5.
import { useParams } from "react-router";
import { PageHead } from "../../components/PageHead";
import { useI18n } from "../../i18n/i18n";

export function RunView() {
  const { t } = useI18n();
  const { run = "" } = useParams();
  return (
    <main className="page">
      <PageHead title={t("run.title", { run })} />
    </main>
  );
}
