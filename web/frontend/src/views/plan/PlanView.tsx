// The Plan step (`/plan`, step F2; requirements WEB-121 to WEB-127, WEB-129, WEB-130, WEB-42, WEB-12): the kind, the
// grid, the models, the task set and the options of the command line, the plan of its `--dry-run` and the start. The
// options, their defaults and descriptions come from `bench commands --json`; an empty field is the core's default.
// The core judges the options: its refusal of the dry-run or of the start is shown as it is. Unfinished runs are listed
// first, with their actions, until the user goes on without them (WEB-128, step F3).
import { Play, TriangleAlert } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router";
import { ApiError, getDoc, postDoc } from "../../api/client";
import type {
  CommandsDoc, GridsDoc, Kind, ModelsDoc, PlanDoc, RunsDoc, StartDoc, StatusDoc, TaskSetDoc, TaskSetsDoc,
} from "../../api/types";
import { POLL_MS, usePoll } from "../../api/usePoll";
import { ApiErrorNote } from "../../components/ApiErrorNote";
import { PageHead } from "../../components/PageHead";
import { Segmented } from "../../components/Segmented";
import { StepBar } from "../../components/StepBar";
import { useI18n, type TextKey } from "../../i18n/i18n";
import { isActive } from "../overview/ActiveRun";
import { Fields, ModelPick, PlanPreview } from "./PlanParts";
import { unfinished, Unfinished } from "./Unfinished";
import {
  bodyOf, defaultText, EMPTY_CHOICE, fieldsOf, gridOf, missingModels, optionOf, PLAN_ROUTE, START_ROUTE, type Choice,
} from "./plan";

/** Decision D3 of step F2: the dry-run runs by itself this long after the last change */
export const PREVIEW_MS = 800;
const KINDS: readonly Kind[] = ["sweep", "agent", "sequence"];

type Preview = { key: string; doc: PlanDoc | null; error: ApiError | null };

function apiError(e: unknown, route: string): ApiError {
  return e instanceof ApiError ? e : new ApiError(String(e), route, null, "network");
}

export function PlanView({ pollMs = POLL_MS, previewMs = PREVIEW_MS }: { pollMs?: number; previewMs?: number }) {
  const { t } = useI18n();
  const navigate = useNavigate();
  const [kind, setKind] = useState<Kind>("sweep");
  const [choice, setChoice] = useState<Choice>(EMPTY_CHOICE);
  const [agentTouched, setAgentTouched] = useState(false);
  const [preview, setPreview] = useState<Preview | null>(null);
  const [busy, setBusy] = useState(false);
  const [startError, setStartError] = useState<ApiError | null>(null);

  const commands = usePoll(() => getDoc<CommandsDoc>("/commands"), null);
  const grids = usePoll(() => getDoc<GridsDoc>("/grids"), null);
  const taskSets = usePoll(() => getDoc<TaskSetsDoc>("/task-sets"), null);
  const models = usePoll(() => getDoc<ModelsDoc>("/models"), null);
  const status = usePoll(() => getDoc<StatusDoc>("/runs/current"), pollMs); // WEB-127
  const runs = usePoll(() => getDoc<RunsDoc>("/runs"), null); // WEB-128
  const [skipped, setSkipped] = useState(false);
  const open = unfinished(runs.data?.runs ?? []);
  const listing = !skipped && open.length > 0;
  const ready = !!runs.data || !!runs.error;
  const setName = taskSets.data?.task_sets.find((s) => s.file === choice.tasks)?.name ?? "";
  const taskSet = usePoll<TaskSetDoc | null>(
    () => (setName ? getDoc<TaskSetDoc>(`/task-sets/${encodeURIComponent(setName)}`) : Promise.resolve(null)),
    null, setName);

  const fields = useMemo(() => fieldsOf(commands.data, kind), [commands.data, kind]);
  // B5 of the owner's manual test: a chosen set starts with every task ticked; --only goes out only for a part of it
  const setTasks = choice.tasks && taskSet.data ? taskSet.data.tasks.map((x) => x.id) : null;
  const loadedSet = taskSet.data?.name ?? "";
  useEffect(() => {
    if (loadedSet) setChoice((c) => ({ ...c, only: taskSet.data?.tasks.map((x) => x.id) ?? [] }));
  }, [loadedSet]); // only when another set has loaded
  const noTasks = kind !== "sweep" && setTasks !== null && choice.only.length === 0;
  const sent = useMemo(() => (setTasks && choice.only.length === setTasks.length ? { ...choice, only: [] } : choice),
    [choice, setTasks]);
  const { body, invalid } = useMemo(() => bodyOf(kind, sent, fields), [kind, sent, fields]);
  const key = JSON.stringify([kind, body]);
  const missing = missingModels(kind, choice, grids.data?.grids ?? null);
  const blocked = missing !== null || invalid.length > 0 || noTasks || listing || !ready;

  // WEB-125: the plan of the current options, asked again after each change (decision D3)
  useEffect(() => {
    if (blocked) return;
    let cancelled = false;
    const route = PLAN_ROUTE[kind];
    const timer = setTimeout(() => {
      postDoc<PlanDoc>(route, body)
        .then(({ doc }) => { if (!cancelled) setPreview({ key, doc, error: null }); })
        .catch((e: unknown) => { if (!cancelled) setPreview({ key, doc: null, error: apiError(e, route) }); });
    }, previewMs);
    return () => { cancelled = true; clearTimeout(timer); };
  }, [key, blocked, previewMs]); // key stands for kind and body

  const st = status.data;
  const active = isActive(st);
  const current = preview?.key === key ? preview : null;
  const reason: TextKey | null =
    active ? "plan.reason.active"
      : missing === "sweepModels" ? "plan.reason.gridModels"
        : missing === "agentModels" ? "plan.reason.agentModels"
          : noTasks ? "plan.reason.noTasks"
            : invalid.length ? "plan.reason.invalid"
            : !current ? "plan.reason.preview"
              : current.error ? "plan.reason.refused" : null;
  const canStart = !busy && reason === null;

  const update = (change: Partial<Choice>) => {
    setChoice((c) => ({ ...c, ...change }));
    setStartError(null);
  };
  const setValue = (k: string, v: string) =>
    update({ values: { ...choice.values, [kind]: { ...choice.values[kind], [k]: v } } });
  const setModels = (m: string[]) => update(agentTouched ? { models: m } : { models: m, agentModels: m });

  const start = async () => {
    if (!canStart) return;
    setBusy(true);
    setStartError(null);
    const route = START_ROUTE[kind];
    try {
      const { doc } = await postDoc<StartDoc>(route, body);
      if (doc.run) navigate(`/runs/${doc.run}/measure`); // WEB-129
      else setStartError(new ApiError(t("plan.noRun"), route, null, "error"));
    } catch (e) {
      setStartError(apiError(e, route)); // WEB-130: the options stay as they are
    } finally {
      setBusy(false);
      status.reload();
    }
  };

  const grid = gridOf(grids.data?.grids ?? null, choice.grid);
  const gridDefault = defaultText(optionOf(commands.data, kind === "agent" ? "sweep" : kind, "--grid"));
  const tasksDefault = defaultText(optionOf(commands.data, kind, kind === "sequence" ? "--agent-tasks" : "--tasks"));
  const onlyDefault = defaultText(optionOf(commands.data, kind, kind === "sequence" ? "--agent-only" : "--only"));
  const allModels = models.data?.models ?? null;

  const sweepPanel = kind !== "agent" && (
    <section className="panel plan-part">
      <div className="panel-head"><h2>{t(kind === "sequence" ? "plan.sweepPart" : "plan.sweep")}</h2></div>
      {/* WEB-122: the grids of `bench grids`; one with a problem cannot be chosen */}
      <label className="field stacked">
        <span>{t("plan.grid")}</span>
        <select className="select" aria-label={t("plan.grid")} value={choice.grid} onChange={(e) => update({ grid: e.target.value })}>
          <option value="">{t("plan.default", { value: gridDefault })}</option>
          {grids.data?.grids.map((g) => (
            <option key={g.file} value={g.file} disabled={!!g.problem}>
              {g.problem ? t("plan.gridProblem", { name: g.name, problem: g.problem }) : g.name}
            </option>
          ))}
        </select>
      </label>
      {grids.error && <ApiErrorNote error={grids.error} />}
      {grid && (
        <p className="note">
          {t(grid.models === null ? "plan.gridNoModels" : "plan.gridSize", { name: grid.name, models: grid.models ?? 0,
            configs: grid.configs ?? 0 })}
          {grid.note && <> {grid.note}</>}
        </p>
      )}
      {grids.data?.grids.filter((g) => g.problem).map((g) => (
        <p key={g.file} className="note" role="note">{t("plan.gridProblem", { name: g.name, problem: g.problem ?? "" })}</p>
      ))}
      <ModelPick label={t("plan.models")} models={allModels} chosen={choice.models} onChange={setModels}
        empty={grid?.models === null ? t("plan.modelsNeeded") : t("plan.modelsOfGrid", { n: grid?.models ?? 0 })} />
      {models.error && <ApiErrorNote error={models.error} />}
      <Fields fields={fields.filter((f) => !f.agentPart)} values={choice.values[kind]} invalid={invalid}
        onChange={setValue} />
    </section>
  );

  const agentPanel = kind !== "sweep" && (
    <section className="panel plan-part">
      <div className="panel-head"><h2>{t(kind === "sequence" ? "plan.agentPart" : "plan.agent")}</h2></div>
      {kind === "agent" ? (
        <ModelPick label={t("plan.models")} models={allModels} chosen={choice.models} onChange={setModels}
          empty={t("plan.modelsNeeded")} />
      ) : (
        <ModelPick label={t("plan.agentModels")} models={allModels} chosen={choice.agentModels}
          onChange={(m) => { setAgentTouched(true); update({ agentModels: m }); }}
          empty={t("plan.modelsNeeded")} note={agentTouched ? undefined : t("plan.agentFollows")} />
      )}
      {kind === "agent" && models.error && <ApiErrorNote error={models.error} />}
      {/* WEB-123: the task sets of `bench agent tasks` */}
      <label className="field stacked">
        <span>{t("plan.tasks")}</span>
        <select className="select" aria-label={t("plan.tasks")} value={choice.tasks} onChange={(e) => update({ tasks: e.target.value, only: [] })}>
          <option value="">{t("plan.default", { value: tasksDefault })}</option>
          {taskSets.data?.task_sets.map((s) => (
            <option key={s.file} value={s.file} disabled={!!s.problem}>
              {s.problem ? t("plan.gridProblem", { name: s.name, problem: s.problem })
                : t("plan.taskSet", { name: s.name, n: s.tasks ?? 0 })}
            </option>
          ))}
        </select>
      </label>
      {taskSets.error && <ApiErrorNote error={taskSets.error} />}
      {choice.tasks && taskSet.data && (
        <fieldset className="plan-only">
          <legend>{t("plan.only")}</legend>
          <p className="note">{t("plan.default", { value: onlyDefault })}</p>
          <div className="plan-checks">
            {taskSet.data.tasks.map((task) => (
              <label key={task.id} className="check mono">
                <input type="checkbox" checked={choice.only.includes(task.id)}
                  onChange={(e) => update({ only: e.target.checked ? [...choice.only, task.id]
                    : choice.only.filter((x) => x !== task.id) })} />
                {task.id}
              </label>
            ))}
          </div>
        </fieldset>
      )}
      {taskSet.error && <ApiErrorNote error={taskSet.error} />}
      <Fields fields={fields.filter((f) => f.agentPart)} values={choice.values[kind]} invalid={invalid}
        onChange={setValue} />
    </section>
  );

  return (
    <>
      <StepBar active="plan" links={{ machine: "/machine", models: "/models" }} />
      <main className="page">
        <PageHead title={t("plan.title")} subtitle={t("plan.subtitle")} />
        {commands.error && <ApiErrorNote error={commands.error} />}
        {status.error && <ApiErrorNote error={status.error} />}
        {active && st && (
          <div className="flag warn" role="status">
            <TriangleAlert size={16} aria-hidden="true" />
            <span>{t("plan.active", { kind: st.kind ?? "", run: st.run ?? "" })}</span>
            <Link className="btn small" to={`/runs/${st.run}/measure`}>{t("overview.openMeasurement")}</Link>
          </div>
        )}

        {runs.error && <ApiErrorNote error={runs.error} />}
        {listing && <Unfinished runs={open} onChanged={runs.reload} onSkip={() => setSkipped(true)} />}
        {ready && !listing && (<>
          {/* WEB-121: the three kinds of a start */}
          <div className="btn-row">
            <strong>{t("plan.kind")}</strong>
            <Segmented label={t("plan.kind")} value={kind}
              options={KINDS.map((k) => ({ value: k, label: t(`plan.kind.${k}` as TextKey) }))}
              onChange={(k) => { setKind(k); setStartError(null); }} />
          </div>
          <p className="note">{t(`plan.kind.${kind}.desc` as TextKey)}</p>
          <p className="note">{t("plan.optionsNote")}</p>

          <div className={kind === "sequence" ? "cols c-1-1" : "cols"}>
            {sweepPanel}
            {agentPanel}
          </div>

          {/* WEB-125, WEB-126: the plan of the dry-run */}
          <section className="panel">
            <div className="panel-head"><h2>{t("plan.preview")}</h2><span className="sub">{t("plan.previewNote")}</span></div>
            {blocked ? <p className="note">{t("plan.previewBlocked")}</p>
              : !current ? <p className="note" role="status">{t("plan.previewing")}</p>
                : current.error ? <ApiErrorNote error={current.error} />
                  : current.doc && <PlanPreview kind={kind} doc={current.doc} />}
          </section>

          {/* WEB-127, WEB-129, WEB-130: the start */}
          <div className="btn-row end">
            {reason && <span className="note" role="status">{t(reason)}</span>}
            <Link className="btn" to="/">{t("plan.back")}</Link>
            <button type="button" className="btn primary" disabled={!canStart} onClick={() => void start()}>
              <Play size={14} aria-hidden="true" /> {t(busy ? "plan.starting" : "plan.start")}
            </button>
          </div>
          {startError && <ApiErrorNote error={startError} />}
        </>)}
      </main>
    </>
  );
}
