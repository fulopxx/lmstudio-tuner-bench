// The Models view (`/models`, web concept H2, step E7): the model registry as `bench models list` gives it (WEB-96).
// The capability filters go to the core as `--where` and `--new` and stay in the address (WEB-97); the search by part
// of the key only narrows the rows shown (WEB-98). "Refresh" runs `bench models refresh` and lists the registry again
// (WEB-138, step F3); the models are chosen in the Plan step.
import { Boxes, Check, ChevronLeft, Minus, RefreshCw } from "lucide-react";
import { useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router";
import { ApiError, getDoc, postDoc } from "../../api/client";
import type { CommandNode, CommandsDoc, ModelRow, ModelsDoc, RefreshDoc } from "../../api/types";
import { usePoll } from "../../api/usePoll";
import { ApiErrorNote } from "../../components/ApiErrorNote";
import { PageHead } from "../../components/PageHead";
import { StepBar } from "../../components/StepBar";
import { NONE } from "../../format";
import { useI18n } from "../../i18n/i18n";

/** The fields of the registry (bench/core/models.py); every other field of a model is an own tag. */
export const REGISTRY_FIELDS = new Set(["key", "type", "vision", "tool_use", "architecture", "params", "quantization",
  "max_context", "size_bytes", "first_seen", "baseline", "new"]);

/** The own tags of a model as "name" (true) or "name=value". */
export function ownTags(m: ModelRow): string[] {
  return Object.entries(m)
    .filter(([k, v]) => !REGISTRY_FIELDS.has(k) && v !== false && v !== null && v !== undefined)
    .map(([k, v]) => (v === true ? k : `${k}=${String(v)}`));
}

/** The `--where` value of the capability filters, or undefined. */
export function whereOf(vision: boolean, toolUse: boolean): string | undefined {
  const terms = [vision && "vision", toolUse && "tool_use"].filter(Boolean);
  return terms.length ? terms.join(",") : undefined;
}

/** The days `--new` takes without a value, from `bench commands --json` (no copy of the core's default). */
export function newDaysOf(doc: CommandsDoc | null): number | null {
  const find = (node: CommandNode, path: string): CommandNode | undefined =>
    node.path === path ? node : node.commands.map((c) => find(c, path)).find(Boolean);
  const opt = doc ? find(doc, "bench models list")?.options.find((o) => o.name === "--new") : undefined;
  return typeof opt?.const === "number" ? opt.const : null;
}

function Yes({ value }: { value: boolean | undefined }) {
  const { t } = useI18n();
  return value ? <Check size={14} aria-label={t("models.yes")} /> : <Minus size={14} aria-label={t("models.no")} />;
}

export function ModelsView() {
  const { t, lang } = useI18n();
  const [params, setParams] = useSearchParams();
  const vision = params.get("vision") === "1";
  const toolUse = params.get("tool_use") === "1";
  const onlyNew = params.get("new") === "1";
  const query = params.get("q") ?? "";
  const set = (name: string, value: string | null) => {
    const next = new URLSearchParams(params);
    if (value) next.set(name, value); else next.delete(name);
    setParams(next, { replace: true });
  };

  const commands = usePoll(() => getDoc<CommandsDoc>("/commands"), null);
  const newDays = newDaysOf(commands.data);
  const where = whereOf(vision, toolUse);
  const days = onlyNew && newDays !== null ? newDays : undefined;
  const list = usePoll(() => getDoc<ModelsDoc>("/models", { where, new: days }), null, `${where ?? ""}:${days ?? ""}`);
  const models = list.data?.models ?? [];
  const shown = useMemo(() => {
    const q = query.trim().toLowerCase();
    return q ? models.filter((m) => m.key.toLowerCase().includes(q)) : models;
  }, [models, query]);
  const filtered = !!where || days !== undefined;
  // a refusal of the core (no model matches, no registry yet) is its answer, not a failure of the view
  const refusal = list.error?.status === 409 ? list.error.message : null;
  // WEB-138: `bench models refresh`, then the list again
  const [refreshing, setRefreshing] = useState(false);
  const [refreshed, setRefreshed] = useState<RefreshDoc | null>(null);
  const [refreshError, setRefreshError] = useState<ApiError | null>(null);
  const refresh = async () => {
    setRefreshing(true);
    setRefreshed(null);
    setRefreshError(null);
    try {
      setRefreshed((await postDoc<RefreshDoc>("/models/refresh", {})).doc);
    } catch (e) {
      setRefreshError(e instanceof ApiError ? e : new ApiError(String(e), "/models/refresh", null, "network"));
    } finally {
      setRefreshing(false);
      list.reload();
    }
  };
  const date = (iso?: string) => (iso ? new Date(iso).toLocaleDateString(lang === "hu" ? "hu-HU" : "en-GB") : NONE);

  return (
    <>
      <StepBar active="models" links={{ machine: "/machine" }} />
      <main className="page">
        <PageHead title={t("models.title")} subtitle={t("models.subtitle")} />
        <div className="btn-row filters">
          <input className="input search" type="search" value={query} onChange={(e) => set("q", e.target.value)}
            placeholder={t("models.search")} aria-label={t("models.search")} />
          <span className="unit">{t("models.capability")}</span>
          <label className="check">
            <input type="checkbox" checked={vision} onChange={(e) => set("vision", e.target.checked ? "1" : null)} />{t("models.col.vision")}
          </label>
          <label className="check">
            <input type="checkbox" checked={toolUse} onChange={(e) => set("tool_use", e.target.checked ? "1" : null)} />{t("models.col.toolUse")}
          </label>
          <label className="check">
            <input type="checkbox" checked={onlyNew} disabled={newDays === null}
              onChange={(e) => set("new", e.target.checked ? "1" : null)} />
            {newDays === null ? t("models.newOnly") : t("models.newWithin", { n: newDays })}
          </label>
          {list.data && !refusal && <span className="muted">{t("models.shown", { n: shown.length, total: models.length })}</span>}
        </div>

        <section className="panel">
          <div className="panel-head">
            <Boxes size={16} aria-hidden="true" /><h2>{t("models.registry")}</h2>
            <button type="button" className="btn small push" disabled={refreshing} onClick={() => void refresh()}>
              <RefreshCw size={14} aria-hidden="true" /> {t(refreshing ? "models.refreshing" : "models.refresh")}
            </button>
          </div>
          {refreshed && (
            <p className="note" role="status">
              {t("models.refreshed", { n: refreshed.count })}
              {refreshed.appeared.length > 0 && <> {t("models.appeared", { keys: refreshed.appeared.join(", ") })}</>}
              {refreshed.disappeared.length > 0 && <> {t("models.disappeared", { keys: refreshed.disappeared.join(", ") })}</>}
            </p>
          )}
          {refreshError && <ApiErrorNote error={refreshError} />}
          {refusal && (
            <p className="flag info" role="status">
              <span>{refusal}</span>
              {!filtered && <span>{t("models.refreshHint")} <code>bench models refresh</code></span>}
            </p>
          )}
          {list.error && !refusal && <ApiErrorNote error={list.error} />}
          {list.data && !refusal && (
            <div className="scroll">
              <table className="table">
                <thead>
                  <tr>
                    <th>{t("models.col.model")}</th><th>{t("models.col.type")}</th>
                    <th className="num">{t("models.col.size")}</th><th className="num">{t("models.col.params")}</th>
                    <th>{t("models.col.quant")}</th><th className="num">{t("models.col.ctx")}</th>
                    <th className="center">{t("models.col.vision")}</th><th className="center">{t("models.col.toolUse")}</th>
                    <th>{t("models.col.firstSeen")}</th>
                  </tr>
                </thead>
                <tbody>
                  {shown.map((m) => (
                    <tr key={m.key}>
                      <td>
                        <span className="mono">{m.key}</span>
                        {m.new && <span className="tag run">{t("models.new")}</span>}
                        {ownTags(m).map((tag) => <span key={tag} className="tag closed" title={t("models.ownTag")}>{tag}</span>)}
                      </td>
                      <td>{m.type ?? NONE}</td>
                      <td className="num">{typeof m.size_bytes === "number" ? (m.size_bytes / 1e9).toFixed(1) : NONE}</td>
                      <td className="num">{m.params ?? NONE}</td>
                      <td className="mono">{m.quantization ?? NONE}</td>
                      <td className="num">{m.max_context ?? NONE}</td>
                      <td className="center"><Yes value={m.vision} /></td>
                      <td className="center"><Yes value={m.tool_use} /></td>
                      <td>{date(m.first_seen)}</td>
                    </tr>
                  ))}
                  {shown.length === 0 && <tr><td colSpan={9} className="muted">{t("models.noneShown")}</td></tr>}
                </tbody>
              </table>
            </div>
          )}
          <p className="note">{t("models.note")} <code>bench models list</code></p>
        </section>
        <div className="btn-row">
          <Link className="btn" to="/machine"><ChevronLeft size={14} aria-hidden="true" /> {t("models.back")}</Link>
        </div>
      </main>
    </>
  );
}
