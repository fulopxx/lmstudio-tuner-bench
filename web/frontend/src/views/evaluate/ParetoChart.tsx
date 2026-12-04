// The Pareto chart of a sweep (requirements section 1, WEB-72): per model, peak VRAM against the estimated seconds of
// a request, both smaller is better; the point size is the context length. Which configurations are on the front is
// decided by the core (`pareto`, IF-60); the page only draws it. Entries without an estimate or a VRAM peak (jobs that
// did not finish ok) have no place on the chart and are counted under it. The detailed table is its table view.
import { useComputedColorScheme } from "@mantine/core";
import { LineChart, ScatterChart } from "echarts/charts";
import { GridComponent, TooltipComponent } from "echarts/components";
import * as echarts from "echarts/core";
import { SVGRenderer } from "echarts/renderers";
import ReactEChartsCore from "echarts-for-react/lib/core";
import { ChartScatter } from "lucide-react";
import { useMemo, useState } from "react";
import type { EvalRow } from "../../api/types";
import { useI18n } from "../../i18n/i18n";

echarts.use([ScatterChart, LineChart, GridComponent, TooltipComponent, SVGRenderer]);

export type ChartColors = {
  front: string; other: string; text: string; muted: string; grid: string; surface: string; font?: string;
};

/** The colours of the chart from the theme tokens of the page (they change with light and dark). */
function themeColors(): ChartColors {
  const css = getComputedStyle(document.documentElement);
  const v = (name: string, fallback: string) => css.getPropertyValue(name).trim() || fallback;
  return {
    front: v("--chart-1", "#2f6f9f"), other: v("--chart-2", "#b0651f"), text: v("--text", "#1d2329"),
    muted: v("--text-muted", "#56606b"), grid: v("--chart-grid", "#e1e6eb"), surface: v("--surface", "#ffffff"),
    font: getComputedStyle(document.body).fontFamily, // the axis texts in the font of the page
  };
}

const escape = (s: string) =>
  s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c] ?? c);

/** Point size by the rank of the context length among the model's entries: 8, 11, 14 ... px (at least 8, WEB-72). */
export function sizeOf(rows: EvalRow[]): (ctx: number | null) => number {
  const ctxs = [...new Set(rows.map((r) => r.ctx).filter((c): c is number => c !== null))].sort((a, b) => a - b);
  return (ctx) => 8 + 3 * Math.max(0, ctx === null ? 0 : ctxs.indexOf(ctx));
}

type Texts = { front: string; other: string; x: string; y: string; ctx: string; kv: string; offload: string; flags: string;
  seconds: string; mib: string };

/** The ECharts option of one model; pure, so that the tests can read it. */
export function paretoOption(rows: EvalRow[], c: ChartColors, tx: Texts) {
  const placed = rows.filter((r) => r.est_s !== null && r.vram_peak !== null);
  const size = sizeOf(placed);
  const point = (r: EvalRow) => ({ value: [r.vram_peak, r.est_s], symbolSize: size(r.ctx), row: r });
  const front = placed.filter((r) => r.pareto).sort((a, b) => (a.vram_peak ?? 0) - (b.vram_peak ?? 0));
  const other = placed.filter((r) => !r.pareto);
  const ring = { borderColor: c.surface, borderWidth: 2 }; // 2px surface ring where points overlap
  const axis = (name: string) => ({
    type: "value" as const, name, nameLocation: "middle" as const, nameGap: 32, scale: true,
    nameTextStyle: { color: c.muted }, axisLabel: { color: c.muted }, axisLine: { lineStyle: { color: c.grid } },
    splitLine: { lineStyle: { color: c.grid, width: 1 } },
  });
  return {
    animation: false,
    textStyle: { fontFamily: c.font || "sans-serif" },
    grid: { left: 64, right: 24, top: 16, bottom: 48 },
    tooltip: {
      trigger: "item" as const, backgroundColor: c.surface, borderColor: c.grid, textStyle: { color: c.text },
      formatter: (p: { data?: { row?: EvalRow } }) => {
        const r = p.data?.row;
        if (!r) return "";
        return `<strong>${r.est_s} ${escape(tx.seconds)}</strong> · ${r.vram_peak} ${escape(tx.mib)}<br/>${escape(r.config)}<br/>`
          + `${escape(tx.ctx)} ${r.ctx ?? "–"} · ${escape(tx.kv)} ${escape(r.kv ?? "–")} · ${escape(tx.offload)} ${r.offload ?? "–"}`
          + (r.flags.length ? `<br/>${escape(tx.flags)}: ${escape(r.flags.join(", "))}` : "");
      },
    },
    xAxis: axis(tx.x),
    yAxis: { ...axis(tx.y), nameGap: 44, nameRotate: 90 },
    series: [
      { name: tx.front, type: "line" as const, data: front.map((r) => [r.vram_peak, r.est_s]), step: "end" as const,
        lineStyle: { width: 2, color: c.front }, symbol: "none", silent: true, tooltip: { show: false } },
      { name: tx.front, type: "scatter" as const, data: front.map(point), itemStyle: { color: c.front, ...ring },
        emphasis: { scale: 1.4 } },
      { name: tx.other, type: "scatter" as const, data: other.map(point), itemStyle: { color: c.other, ...ring },
        emphasis: { scale: 1.4 } },
    ],
  };
}

export function ParetoChart({ analysis, first }: { analysis: Record<string, EvalRow[]>; first?: string }) {
  const { t } = useI18n();
  const scheme = useComputedColorScheme("light");
  const models = Object.keys(analysis);
  const [chosen, setChosen] = useState<string | null>(null);
  const model = chosen && analysis[chosen] ? chosen : first && analysis[first] ? first : models[0];
  const rows = analysis[model] ?? [];
  const missing = rows.filter((r) => r.est_s === null || r.vram_peak === null).length;
  const option = useMemo(() => paretoOption(rows, themeColors(), {
    front: t("evaluate.chart.front"), other: t("evaluate.chart.other"), x: t("evaluate.col.vramPeak"),
    y: t("evaluate.col.est"), ctx: t("evaluate.col.ctx"), kv: t("evaluate.col.kv"), offload: t("evaluate.col.offload"),
    flags: t("evaluate.col.flags"), seconds: t("unit.seconds"), mib: t("unit.mib"),
  }), [rows, scheme, t]); // the scheme changes the colours

  if (!models.length) return null;
  return (
    <section className="panel">
      <div className="panel-head">
        <ChartScatter size={16} aria-hidden="true" /><h2>{t("evaluate.chart.title")}</h2>
        <span className="sub">{t("evaluate.chart.sub")}</span>
        <div className="actions">
          <label className="field">
            {t("measure.col.model")}
            <select className="select" value={model} onChange={(e) => setChosen(e.target.value)}>
              {models.map((m) => <option key={m} value={m}>{m}</option>)}
            </select>
          </label>
        </div>
      </div>
      {/* the legend in HTML: the text of the page, measured by the browser */}
      <ul className="chart-legend">
        <li><span className="key line front" aria-hidden="true" />{t("evaluate.chart.front")}</li>
        <li><span className="key dot other" aria-hidden="true" />{t("evaluate.chart.other")}</li>
      </ul>
      <div role="img" aria-label={t("evaluate.chart.label", { model })}>
        <ReactEChartsCore echarts={echarts} option={option} notMerge style={{ height: 320 }} opts={{ renderer: "svg" }} />
      </div>
      <p className="note">
        {t("evaluate.chart.note")}
        {missing > 0 && ` ${t("evaluate.chart.missing", { n: missing })}`}
      </p>
    </section>
  );
}
