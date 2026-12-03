import { ArrowLeft } from "lucide-react";
import { Link } from "react-router";
import { PageHead } from "../components/PageHead";
import { useI18n } from "../i18n/i18n";

export function NotFound() {
  const { t } = useI18n();
  return (
    <main className="page">
      <PageHead title={t("notfound.title")} subtitle={t("notfound.subtitle")} />
      <p>
        <Link to="/"><ArrowLeft size={14} aria-hidden="true" /> {t("notfound.back")}</Link>
      </p>
    </main>
  );
}
