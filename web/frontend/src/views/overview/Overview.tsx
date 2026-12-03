// Overview (advanced mode): the active run, the machine in short and the run list. Step E1 has the frame only; the
// panels come with the routes of step E3.
import { PageHead } from "../../components/PageHead";
import { useI18n } from "../../i18n/i18n";

export function Overview() {
  const { t } = useI18n();
  return (
    <main className="page">
      <PageHead title={t("overview.title")} subtitle={t("overview.subtitle")} />
    </main>
  );
}
