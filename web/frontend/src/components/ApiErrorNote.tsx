// What a view shows instead of its data when an answer cannot be used (WEB-44 for an unknown document version).
import { TriangleAlert } from "lucide-react";
import type { ApiError } from "../api/client";
import { useI18n } from "../i18n/i18n";

export function ApiErrorNote({ error }: { error: ApiError }) {
  const { t } = useI18n();
  if (error.kind === "network") return null; // no answer from the server: one notice for the page (WEB-61)
  const text =
    error.kind === "version"
      ? t("error.version", { route: error.route, detail: error.message })
      : t("error.refused", { route: error.route, detail: error.message });
  return (
    <p className="error-note" role="alert">
      <TriangleAlert size={16} aria-hidden="true" />
      <span>{text}</span>
    </p>
  );
}
