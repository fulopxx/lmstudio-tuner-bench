# Roadmap and decisions

[Magyar](roadmap.hu.md)

Last updated: 2026-12-05. Goal: tune and compare downloaded local models on your own hardware, for your own use cases,
using LM Studio.

Related documents: [requirements](requirements.md) (interface, testing, agent harness, speculative decoding, bias investigation, task sets, core and result format, control interface, web interface; export, run annotations, model overview and advisor), [testing](testing.md) (how the project is tested) and
[measurement findings](findings.md).

## 1. Tasks

Status: ✅ **done** (verified by running), 🟡 **partial**, 🔵 **in progress**, ⚪ **open**.

| # | Task | Status |
|---|---|---|
| 1 | Speed and memory tuning (context, GPU offload, flash attention, batch, KV quantization, threads) | 🟡 partial (clean sweeps of 2026-11-26 evaluated and recommended settings recorded; open: cases near the VRAM limit, filled context, quality effect of KV quantization, presets; see [findings](findings.md)) |
| 2 | Smoke test | ✅ done |
| 3 | Live status, pause, stop, resume from a given step | 🟡 partial (see section 4) |
| 4 | Selectable models, handling of new downloads (model registry, auto discovery) | 🟡 partial (model registry with `bench models` and new-download detection, 2026-11-27; picking up new models automatically during a run open) |
| 5 | Test suite filtering by model capability (e.g. image captioning only on vision models) | 🟡 partial (`--where` capability filter for runs, 2026-11-27; test suites that declare the capabilities they need open, see requirements TS-01) |
| 6 | Quality suites: coding; git handling; Hungarian language; image recognition and captioning; decisions and explanations based on application screenshots; game and 3D design (Unreal, Blender); cybersecurity | ⚪ open |
| 7 | MCP / tool use: format, tool selection, parameters, result handling, multi-step chains, parallel calls; instruction following at three levels of detail (goal, numbered steps, one step at a time) | 🟡 partial (M1 task set, measured live on four models: tool selection, arguments, error and result handling, chains of up to four steps, tasks that need no tool; open: parallel calls, the three instruction levels, a real MCP server) |
| 8 | Tool timeout behaviour as a **model capability**: no endless retrying, stops after a limit and tells the user | 🟡 partial (M1 tasks with a tool timeout and a transient error: whether the model reports the problem or retries; endless retrying shows as `loop`; a limit set by the model itself is not measured) |
| 9 | Skill use: picking the right skill, following its steps and prohibitions | ⚪ open |
| 10 | Narrowly scoped frontier-model grading in the final round | ⚪ open (decision pending) |
| 11 | Web UI and dashboard; a simple Excel evaluation sheet with Excel charts. The workbook and the other export formats: [requirements](requirements.md), section 13 (EX-01 to EX-21, agreed 2026-12-05); `bench export` writes csv, md, json and xlsx since 2026-12-06 (the workbook is not yet seen in Excel) | ⚪ open |
| 12 | Show and measure the browser's GPU usage | ⚪ open |
| 13 | Project shareable on git | ✅ done (public on GitHub since 2026-11-27) |
| 14 | Secondary NiceGUI control panel | ⚪ open, low priority |
| 15 | Bilingual (English primary, Hungarian) documentation and UI with language switching | 🟡 partial (documents done, no UI yet) |
| 16 | Agent harness: a small tool loop (files, search, git, shell) in a sandbox, with interruption, recovery and context handling (see [requirements](requirements.md), section 3) | 🟡 partial (M1 harness: file read and mock tools, limits, stop, trace; search, git, shell, recovery and context handling open) |
| 17 | Failure analysis: full trace per run, FMEA-style failure taxonomy, trace-based diagnostics, report per model (see [requirements](requirements.md), section 3) | 🟡 partial (taxonomy v2, rule-based categorizer with evidence, per-model report with intervals, manual review done; open: transition graph, value provenance, LLM judge) |
| 18 | Try the official LM Studio SDK on the installed version; if it works, replace the config file edits with it | ✅ done |
| 19 | Model-specific tool-call differences and repair methods (retry, schema constraint, grammar) | ⚪ open |
| 20 | Fixed, reproducible evaluation task set with pass/fail checks and repeated runs | ✅ done (M1 task set, 2026-11-27: 20 tasks with reference solutions, repeated runs; further sets come with task 6) |
| 21 | Interrupt and recovery tests: stop during a tool call, truncated output, resume | ⚪ open |
| 22 | Context management measurements: truncation, summarization, tool result size limits, behaviour as context grows | ⚪ open |
| 23 | Investigation: is a model biased? Factors, test prompts, per-model measurement (see [requirements](requirements.md), section 4) | ⚪ open (not examined yet) |
| 24 | Speculative decoding as an optimization dimension: draft model and MTP compared with speculation off, per task type (see [requirements](requirements.md), section 5) | 🔵 in progress (phase 0 done; phase 1 open) |
| 25 | Requirement traceability: tests name the requirement IDs they cover; a script builds the matrix (requirement → tests → offline, live, not covered) and fails on unknown IDs or on IDs that differ between the languages | ⚪ open |
| 26 | Requirement quality: review the existing requirements against the writing rules of the [requirements](requirements.md) and add the verification column | ⚪ open |
| 27 | Statistical comparison of models: task-level intervals (bootstrap over tasks), paired per-task differences with a "practically equivalent" result, `pass@k`, and a "run more?" advisor that estimates the run time and says whether more repeats or more tasks would narrow the result. The Wilson interval treats attempts as independent; on the ten-repeat M1 run the task-level intervals were about twice as wide (2026-11-27, [findings](findings.md)) | ⚪ open (after the public release) |
| 28 | Read-only MCP server over the measurement results: a thin layer over the core, every tool matching a CLI command; stdio transport first, tried with the MCP Inspector. The SDK version is checked before adoption and installed by the owner with a pinned version. Mock tools served over MCP belong to task 7 | ⚪ open (after the public release) |
| 29 | Model overview: one readable document over every model tested so far, with what we know and measured about it (capabilities and their source: LM Studio or the model card; model card facts; sampling profile; own tags; speed and recommended load settings; agent and quality results with their uncertainty), so that for a given problem the recommended models, and the best one where there is one, can be read from it. Generated by the core from the registry, every result and the run annotations (task 32) on every call, so new models and runs count at once; shown by the CLI first | ⚪ open (requirements written 2026-12-05: [requirements](requirements.md), section 13, MO-01 to MO-09) |
| 30 | Self-describing command line: `bench --version` (and the harness version), every command and subcommand lists its subcommands and options with a one-line description and the default value, and a machine-readable dump of the whole command tree for a given version, so the documentation can record the commands per release. Requirements written 2026-12-03 ([requirements](requirements.md), section 9, CL-01 to CL-10) | ✅ done (2026-12-03: `bench --version`, full help with defaults, `bench commands`, [command reference](cli.md); CL-03 and CL-10 checked at release 0.2.0) |
| 31 | Continuous integration: the offline tests (Python unit tests, document pair test, harness tests) run on GitHub Actions on every push and pull request, on a hosted Windows runner without GPU and LM Studio. Live measurements stay manual: no self-hosted runner on the measuring machine, because a public repository would let foreign pull requests run code on it. Requirements: [requirements](requirements.md), section 11 (CI-01 to CI-14, agreed 2026-12-03); workflow `.github/workflows/offline-tests.yml` written 2026-12-03 (`fab2755`), first run `47069041024` passed; extended on 2026-12-04 by the web tests in a job of their own (CI-15 to CI-17); every requirement verified on 2026-12-03 (fresh clone, test pull request [lmstudio-tuner-bench#1](https://github.com/fulopxx/lmstudio-tuner-bench/pull/1) closed without merge) | ✅ done (2026-12-03) |
| 32 | Run annotations: pin, label and exclusion of a run or of one model of a run with a required reason, reversible and recorded; result files stay unchanged; runs that may not be comparable are flagged by the core, excluded only by the owner. Core and CLI first, then a web view for managing them ([requirements](requirements.md), section 13, RA-01 to RA-09) | ⚪ open (requirements written 2026-12-05) |
| 33 | Advisor: for a task profile chosen from a list (several profiles later), the recommended models from the installed ones, every measured one or a given subset, with settings, reasons, advantages and disadvantages, weaknesses, and whether each measure was measured, indirect or from the model card; built on the model overview (task 29). Core and CLI first, then a web page reached directly from the Overview ([requirements](requirements.md), section 13, AD-01 to AD-10) | ⚪ open (requirements written 2026-12-05) |
| K | **Separate task:** porting agent skills (e.g. session export) so that they work compatibly in LM Studio | ⚪ open (not examined yet) |

### Planned improvements

- Result format: schema version and hardware fingerprint (GPU, driver, LM Studio and runtime version). Both are in the
  result rows since step C3 (`machine.fingerprint()`); `bench check --json` shows it in the field `environment` (IF-64, 2026-12-06).
- Recommended preset per model, compared with the current LM Studio settings. Applied only after confirmation. Also
  as an export file that the user imports into LM Studio ([requirements](requirements.md), section 13, decision 2).
- Later: tuning of sampling parameters.
- After M1 (task 17): an aggregated tool transition graph over many attempts (edge weight = frequency; loops and
  departures from the correct chain), filterable by model, task and category, exported by the core as DOT.

## 2. Order of work

### Milestone M1: first public release

M1 comes first: one thin slice that works end to end. The A–L table below applies to the work after it.

| M1 step | Content | Status |
|---|---|---|
| 1 | SDK trial on the installed LM Studio (task 18) | ✅ done |
| 2 | Clean sweep, evaluation, recommended settings per model | ✅ done |
| 3 | Repository preparation, license, public release | ✅ done (2026-11-27: checks for secrets, personal data and paths including the git history, install from a fresh clone, public repository, release `v0.1.0`) |
| 4 | Minimal TypeScript harness: 1–2 tools (file read and mock, no shell), timeout, interrupt, trace | ✅ done (2026-11-26: `bench agent run`, 4/4 example tasks live on one model; Ctrl+C stop tested offline only) |
| 5 | 10–20 fixed tasks, repeated runs, failure category report | ✅ done (2026-11-27: task set, report, live runs with 4 models × 20 tasks × 5 and × 10, manual review of the failures, taxonomy v2) |
| 6 | Result table in the README | ✅ done (2026-11-27, ten-repeat M1 run) |

After M1: web dashboard, quality suites, context management measurements, NiceGUI.

### Full order

| Step | Content | Status |
|---|---|---|
| A | Evaluate the trial sweep, final round | ✅ done (trial and clean sweeps evaluated) |
| B | Repository preparation, English and Hungarian documents | ✅ done (bilingual documents; public since 2026-11-27) |
| C | Split core and CLI, versioned result format, model registry | ✅ done (2026-11-27: [requirements](requirements.md), section 7: C1 package layout, C2 core functions, C3 result format and machine settings, C4 model registry) |
| D | Finalize `docs/architecture.md`: data formats, control interface | ✅ done (2026-11-27: [architecture](architecture.md), section 10, control interface and data formats; [requirements](requirements.md), section 8) |
| D2 | Control interface in the core and the CLI ([requirements](requirements.md), section 8, IF-01 to IF-23), before E | ✅ done (2026-11-27; D2a done 2026-11-27 with offline tests: `bench/core/runstate.py`, `state/runs/<id>/` for sweep and agent runs, lock `state/active.json`; live check with a sweep passed 2026-11-27: an agent run refused during the sweep, pause, resume, stop and `resume --from` on per-run state, lock freed at the end. D2b done 2026-11-27 with offline tests: every progress line in `progress.log`, the source of every request (`cli`, `web`, `runner`) in `control.json` and `bench status`, `bench stop` for agent runs through the control file; live check passed 2026-11-27 (agent run `20261127_220023`, `qwen3-1.7b`: lock and own state, sweep and pause refused, stop reached the harness after 0.47 s, state `stopped`, lock freed, no model left loaded). D2c done 2026-11-27 with offline tests: `--json` on every command, one document with `schema_version` 1, errors as JSON with the same exit code, progress on standard error; `evaluate` and `agent report` also return structured data. D2d done 2026-11-27 with offline tests: `bench check` (read-only machine check, exit code 1 if a run could not start; run live), `bench runs` (every run with its state, older runs included), `bench close` with the new state `closed` (agreed with a diagram first; files stay, never resumed; tried live on the stopped agent run `20261127_220023`). Agent runs from before D2a count as `done` when none of their attempts was stopped. D2e done 2026-11-27: `schema_version` 1 in plan, status, control and lock files and in `report/agent_<run>.json`; files without it still read, newer versions stop the reading. Plan agreed 2026-11-27: D2a state per run and one GPU run at a time, IF-10, IF-11, IF-13; D2b progress log, request source, agent stop through the control file, IF-12, IF-14, IF-15; D2c `--json`, IF-01; D2d `bench check`, `bench runs`, `bench close` (the state machine change shown to the owner first), IF-20 to IF-22; D2e schema versions, IF-23. The API requirements IF-02 to IF-04 come with the API) |
| E | HTML dashboard and Excel export (after D); before the web interface, the core and CLI extensions of [requirements](requirements.md), section 10 (IF-24 to IF-48): implemented on 2026-12-03 with offline tests (`bench agent run --dry-run`, `bench agent tasks`, agent details in the run state and `bench status`, `bench sequence`); live checks of IF-28 to IF-31, IF-34, IF-36, IF-42, IF-43, IF-45 and IF-46 passed on 2026-12-03 with `qwen3-1.7b`. Planned on 2026-12-03: [architecture](architecture.md), section 11 (decisions, components, routes, diagrams) and [requirements](requirements.md), section 12 (WEB-01 to WEB-99); E covers the reading views, F the control; the core extensions WEB-31 and WEB-32 come before E, WEB-30 before F. The export: [requirements](requirements.md), section 13 (EX-01 to EX-21, 2026-12-05); `bench export` in the core and CLI before the Export view | ⚪ open |
| F | Web control UI. Its tests include the sequence (IF-34 to IF-48) as the interface shows it: state stripe and buttons for every sequence state (running in the sweep and in the agent phase, paused, stopped and aborted with their phase, process gone, closed); pause offered only in the sweep phase; resume offered only where T10 allows it ([architecture](architecture.md), section 5); the sequence and its two runs in the run list. The core behaviour itself is tested through the CLI ("Not tried live (sequence)"). Planned on 2026-12-06 (F0): [requirements](requirements.md) WEB-119 to WEB-149, states and actions in [architecture](architecture.md), section 11.9; F1 server, F2 Plan step, F3 control, F4 beginner mode, F5 end-to-end tests, F6 live check. F1 done on 2026-12-06. F2 (Plan step, WEB-121 to WEB-127, WEB-129, WEB-130, WEB-150) done on 2026-12-06. Decisions of F2: an empty field is the core's default, no grid or task set chosen in advance; models required only where the core needs them (WEB-124 amended); the dry-run asked 0.8 s after the last change; WEB-128 moved to F3; option descriptions in English from the core on both pages; "New measurement" of the Overview opens the Plan step in both modes until F4. F3 (control, WEB-47, WEB-128, WEB-131 to WEB-138) done on 2026-12-06; the two pauses are told apart by `paused_by` of the core (IF-74). Decisions of F3: the controls are in the Measure view of the run (the Overview keeps its link); the unfinished runs are listed on every opening of the Plan step and hidden only for that visit; only closing and stopping an agent run (or a sequence in its agent phase) are confirmed After the owner's manual test (2026-12-06): the chosen models as tags above a boxed list, their rows marked and their size shown; a chosen task set with every task ticked (`--only` only for a part); the dry-run panel named Preview; tables as high as about 60 % of the window (WEB-58 amended); a default rule only below its field; the UX findings go to step N. F4 (beginner mode, WEB-139 to WEB-147, WEB-151 new) done on 2026-12-07. Decisions of F4: `/` is the beginner start in beginner mode and the Overview in advanced mode; a finished sweep opens its result cards at `/runs/<id>/result` in beginner mode; one card per model with one row per context length of the core's recommendations (the interface chooses none); the setup rows of the core with LM Studio's names, the Hungarian description on the Hungarian page; an agent run, a sequence or a run of unknown state is shown in advanced mode; the machine is checked when the start page opens, not while a run is active; no "Done, I set it" marks. F5 (end-to-end tests, WEB-148, WEB-149; WEB-45 and WEB-52 completed) done on 2026-12-07. Decisions of F5: Playwright 1.65.2 with two browsers, the Chromium pinned with Playwright (the reference) and the installed Google Chrome; in CI the Chromium decides and the Chrome only warns; one server with a working copy of the fixtures that each test writes its state into; the expected actions written from the table, not from the code | ⚪ open (F6 left) |
| N | UX review of the web interface after E and F: a manual review by the owner and an automated one, over every view, in both languages and modes, at several window sizes. Collected so far (owner's manual test, 2026-12-06): the latest attempts of an agent run (the core keeps 5; more, or all of them, in the Measure view); sorting and filtering models by size (with the VRAM a context needs in mind); the layout of the Plan step (empty space beside the model list, the option fields, narrow windows); the core's English texts on the Hungarian page ("Language of the core's texts" in section 4); from step F4: every model ticked at first makes a long beginner run on a large model registry (98 models and 294 jobs seen on 2026-12-07); the beginner text of the `spill?` flag speaks of GPU memory also for a CPU-only configuration; the texts and values of the result cards (for example GPU offload as a ratio) | ⚪ open (after F) |
| G | Agent harness: tool loop, sandbox, trace log, CLI | 🟡 partial (M1 harness: tool loop, sandbox, trace, `bench agent`; search, git and shell tools open) |
| H | Tool calling, timeout and instruction following suite, running on the harness | 🟡 partial (tool calling and timeout in the M1 task set; instruction following open) |
| I | Failure analysis: categories and per-model report | ✅ done (taxonomy v2 and per-model report, 2026-11-27) |
| J | Quality suites | ⚪ open |
| L | Secondary NiceGUI panel (low priority) | ⚪ open (low priority) |
| K | Skill porting (separate task) | ⚪ open (separate task) |

E–F and G–J can proceed in parallel. **Designing** the web UI (views, wireframes) without code can start earlier.
The views of the export, the run annotations, the model overview and the advisor, and the Overview redrawn with an
entry to the advisor, get wireframes in English and Hungarian approved by the owner before code (WD-01, WD-02).

Task 24 (speculative decoding): the short trial (phase 0) comes before M1 step 4, the integration after M1 together
with step C.

## 3. Decisions

### Measurement and runner

| Topic | Decision |
|---|---|
| Per-model LM Studio config files | Not edited; the runner loads through the SDK |
| LM Studio access | Official TypeScript SDK for loading (verified); CPU threads through the llama.cpp argument override; used by the sweep runner |
| Error handling | Failed steps are not retried automatically; abort after two consecutive timeouts; pause when the GPU is busy, re-check every 90 s and continue by itself (a manual pause stays) |
| Statistics | Median and spread, Pareto front, adjustable weighted score, bootstrap confidence intervals; Elo / Bradley–Terry for pairwise grading. No ML/DL needed |
| Speculative decoding switch | Only at load, through the SDK load fields (`speculativeDraftMtp`; `speculativeDraftSimple` with `speculativeDraftModel`); measured over REST, which returns the draft counters (phase 0, 2026-11-26) |
| Speculative decoding | Speculation off stays the baseline and may be the recommendation; LM Studio only for now, a second backend (`llama-server`) is decided later if results justify it |

### Architecture and interfaces

| Topic | Decision |
|---|---|
| CLI parity | The terminal version comes first: it must be able to do everything, graphical interfaces cannot do more. New features appear in the core and CLI first |
| GUI layer | A thin layer over the core, without its own measurement or evaluation logic; the data behind charts is also available from the CLI. A test checks that every API operation has a CLI counterpart |
| Frontend | React + Vite + TypeScript, Mantine, Apache ECharts |
| Backend | FastAPI, `127.0.0.1` only |
| Web development | Starts after step D and lives in the `web/` folder; the core interface is agreed first |
| Agent harness | Own module with failure analysis, written in TypeScript from the start. The first version has no shell tool |
| Harness interface | One harness process per model and task set, JSON spec on stdin, `RESULT:` summary, JSONL trace; checks and categories in the core; own tool loop with an SDK and a scripted backend (2026-11-26; [requirements](requirements.md), section 3) |
| Agent result views | The core produces the tables and graph models, the CLI exports them (JSON; DOT when the first graph view is built); interfaces only draw. No third interface (no tkinter). A graph library (`networkx`) or the Graphviz binary only by a separate decision, when a graph algorithm is needed (2026-11-26) |
| Export and model overview | One export data model in the core (tables with column metadata), written as `xlsx`, `csv`, `md` and `json` by `bench export`; XlsxWriter as an optional, pinned dependency. The model overview and the advisor are computed on every call from all results; exclusions are reversible annotations, never changes of result files (2026-12-05; [requirements](requirements.md), section 13) |

### Language and documentation

| Topic | Decision |
|---|---|
| Language | English is primary; everything also gets a Hungarian version (documents, README, UI). The English README links to the Hungarian one |
| File naming | `name.md` is English, `name.hu.md` is Hungarian; PDFs follow the same pattern |
| Hungarian wording | Technical terms that are commonly used in English, or lack a good Hungarian equivalent, stay in English, especially in the UI |
| Code | Code and comments in English |

### Project

| Topic | Decision |
|---|---|
| Focus | Failure taxonomy and trace-based diagnostics are what sets the project apart; speed benchmarking is the base |
| License | MIT |
| Releases | A release comes when a roadmap step is finished, its content is written from the commits at release time; v0.3.0 = step F (web control UI) done, with E if it is ready by then; 0.2.x only for fixes in between. Every release follows the release checklist (2026-12-03) |
| Containers | No container for the measuring core: it uses LM Studio and the GPU on the Windows host. Docker is examined with the web interface (web server, Linux test environment); Kubernetes is not planned, the project runs on one machine (2026-12-03) |

## 4. Open technical items

### Measurement

| Item | Current knowledge | Status |
|---|---|---|
| Spill into shared GPU memory | The `near_vram_limit` flag is not enough (in the clean sweep a slow configuration stayed below its threshold). The `spill?` flag of the evaluation infers it from speed; shared GPU memory is not measured | ⚪ open |
| Filled context | The sweeps have no prompts that actually fill the context | ⚪ open |
| Background VRAM use | Speed measurements are only valid on an idle GPU. A way to hold or record the background use when comparing configurations near the VRAM limit is missing | ⚪ open |
| CLI `lms load` | Its relation to the per-model default config values has not been measured | ⚪ open |
| Speculative decoding | Phase 0 trial done on 2026-11-26 ([requirements](requirements.md), section 5): switched at load only, counters in the SDK and REST. Open for phase 1: compatibility check of draft pairs, max draft tokens, why greedy outputs differ from the baseline | ⚪ open |
| Value provenance in agent traces | A graph of where each argument and answer value comes from (prompt, earlier tool results) could replace the text search behind `wrong_arguments/invented_value` and show how a tool error reaches the answer. Defining the edges is uncertain, since models rephrase values; to be tried after M1 | ⚪ open |
| LLM judge for the heuristic rules | Keyword lists are never complete: the first live M1 run showed four gaps (2026-11-27). Proposal for after M1, next to task 10: a second opinion only for the heuristic decisions (did the answer report the error or the limit, did it invent a value), with a written scoring rubric and a judge model other than the measured one, run offline after a run. The rule stays the primary decision; the report shows where judge and rule disagree, and only those cases go to manual review. Before use, the judge is calibrated against manual labels (agreement such as Cohen's kappa); its own bias is a known risk | ⚪ open |
| Per-call match of expected calls | The core pairs each expected call with the call that matched it (`subsequence_prefix` in `bench/core/failures.py`: in order, extra calls allowed, FA-04), but uses the pairing only inside its rules; `bench agent show` does not give it, so the attempt detail lists expected and actual calls separately. A per-step record (expected step, matching call or none, reason of the mismatch) would serve an aligned view, step-level metrics and failure analysis. Deferred to the quality suites (2026-12-04): their new matching rules (unordered or optional calls, several accepted paths, partial credit) decide the shape of the record | ⚪ open |
| Sampling profile patterns | The Qwen3 pattern of `configs/sampling.json` misses decimal sizes (`qwen3-1.7b` got the fallback profile in a live run, 2026-11-27) and would give the non-thinking `Qwen3-4B-Instruct-2507` the thinking profile. Fix after the downloads: profiles from the model cards, and a test of model key → profile Checked again after the downloads on 2026-11-27: `ministral-3-8b-instruct-2512` got a profile (its card asks for a temperature below 0.1, so repeats differ little); `granite-3.3-8b-instruct` and `phi-4-mini-instruct` stay on the fallback, because their cards give no sampling values. Both state function calling, which LM Studio does not mark: an own `tool_use` tag selects them for `--where tool_use`. | ✅ done (2026-11-27: decimal sizes match, a profile for `Qwen3-4B-Instruct-2507` from its card, a test of model key → profile; the 0.5B coder card names repeat penalty 1.05 against 1.1 of the 7B, kept at 1.1 because the 0.5B serves as a draft model) |
| Model registry: new models by date | Two snapshots make "new" disappear at the next refresh. Proposal (2026-11-27): a `first_seen` date per model instead of the previous snapshot, `bench models list --new` and `--refresh` instead of `bench models new`, a refresh before runs with `--where` when LM Studio is reachable (stored snapshot and a warning otherwise); `refresh` stays a separate writing operation for the API | ✅ done (2026-11-27: `first_seen` per model, `bench models list --new` and `--refresh`, refresh before runs with `--where`) |
| LM Studio setting names (1.2.4) | The names of the rows of the load panel in `docs/lmstudio_load_parameters.md` were read from files saved by the LM Studio UI in version 1.2.0; the app is 1.2.4 since 2026-12-04 and the names have not been rechecked. IF-70 keeps a name `null` where it is not documented (the rows for the evaluation batch size, the parallel predictions and the KV cache offload have none yet). Check by hand in the load panel before the names reach the beginner result card | ⚪ open |
| Task file hash and line ends | The hash of a task file (`bench/core/agent.py`, `load_tasks`) is the SHA-256 of the raw bytes, so the same task set gets a different hash on a checkout with other line ends (found 2026-12-06 by the fixture check of the web tests). Result rows, the report and the export then carry different hashes for the same tasks. Options: hash the text with normalized line ends, or force `eol=lf` for `tasks/` in `.gitattributes`; old result rows keep their hash, so the decision also says how rows of the two kinds compare | ⚪ open |
| Model cards as stored sources | The Hugging Face README (model card) of a downloaded model holds data the tools do not use at download time: recommended sampling and load settings, sometimes several alternative settings with their benchmark results (for example greedy versus a recommended sampling), limitations and usage notes. A card can change or disappear from the Hub. Proposal (2026-12-06): keep a local copy per model key (text, URL, commit hash, date of retrieval) in an untracked folder, never in the repository (the text belongs to its authors), and let the model overview (MO-02, MO-09) and the advisor read from it, so that several selectable parameter sets per model, each with its source, become possible. A card may name several sampling sets by mode (for example thinking, non-thinking, greedy for code) with their own benchmark results, while FA-20 knows one profile per model family: a model with several named profiles, chosen by mode, is a candidate requirement (to be worded with task 29, not before). Retrieval only on request, with the Hub rate limit in mind. To be planned together with task 29 | ⚪ open |

### Stability and testing

| Item | Current knowledge | Status |
|---|---|---|
| Not tried live (sweep) | `stop --now`; automatic pause on a busy GPU and the automatic resume after it (offline tests only); a connection breaking during generation (offline tests only); Ctrl+C; load timeout; `--redo-failed`; the warning for a runtime without GPU support. Resume after a reboot was used once on 2026-11-26; a `configs/machine.local.json` with LM Studio in another folder (offline tests only). Step D2a (offline tests only): a stale lock after a killed run. The `paused_by` field (IF-74) of a really paused sweep, by a request and by a busy machine (offline tests with a mocked runner and status files only) | ⚪ open |
| Not tried live (agent harness) | Stop of a real run: Ctrl+C (the stop through the control file, `bench stop`, was tried live on 2026-11-27), the second Ctrl+C that kills the harness and the trace it leaves; `--run-timeout`; attempt time limit with a real model; a tool call the SDK reports as unparsable (`onToolCallRequestFailure`, never seen); removal of a `bench-agent` instance left over from a killed run; a context other than 8192; a real model trying to read outside the sandbox. All but the last three are covered by offline tests. New in step 5a, offline only: mock answers by call count (`sequence`); the rebuild of attempts from traces after a killed harness; a real context overflow stopped by `stopAtLimit`. Tried live on 2026-11-27: the sampling profile and `stopAtLimit` are applied (LM Studio reports them back, recorded in the trace), and the categorizer on real runs; tried live on 2026-11-27: `--models` with four models, the M1 task set, `report` and `show` on a real run; `--repeats` 5 and 10 with the profile temperatures, and the round limit with the final round without tools. New on 2026-12-04, offline only: waiting for the machine before a model (IF-52 to IF-56), its stop, and the sweep's check before a job (IF-49, IF-51). Tried live on 2026-12-03: the `ATTEMPT:` lines of the harness (0.3.0) and the agent details in the run state and `bench status` (IF-28 to IF-31) with `qwen3-1.7b` | ⚪ open |
| Not tried live (sequence) | `bench sequence` (IF-34 to IF-48), offline tests only: a second GPU run refused in the moment between the two runs; resume after a reboot (gone in the sweep phase); pause and automatic pause in the sweep phase; stop between the two runs and in the agent phase. Tried live on 2026-12-03 with `qwen3-1.7b`: a whole sequence, a second run refused in both phases, pause refused in the agent phase, stop in the sweep phase and resume, the `bench runs` rows | ⚪ open |
| Not tried live (web export) | The Export view (WEB-100 to WEB-116), offline tests only: a format not available (XlsxWriter missing); a refusal of the core (a starting or running run); an export long enough to see the disabled control; adding and removing runs in the view; the Origin check of the export route; a download refused for a foreign id; the download dialog of the browser itself. Tried live on 2026-12-06: the four formats, two runs with a partial one, the zip of the CSV files, md in Hungarian. Not checked yet: the dark theme and a window wider than 800 px | ⚪ open |
| Not tried live (web control) | The control routes of step F1 (WEB-10 to WEB-12, WEB-119, WEB-120), offline tests with the fake command line only: a real sweep, agent run, sequence or resume started from the web; the run id found in the lock of a real run; a run going on after the server is stopped; the breakaway from the job object of the server; pause, stop, close and models refresh against the real command line. From step F2 (Plan step): the start and its refusal from the Plan step (WEB-129, WEB-130) and the Plan step while a run is active (WEB-127); its dry-run plans were tried live. From step F3 (control): every request of the controls (pause, stop, cancel, resume with its options, close) against a real run, a pause for a busy machine, the models refresh; the unfinished runs list and the close confirmation were seen live, nothing sent. Tried live on 2026-12-06 by the owner from Chrome: a sweep and an agent run started from the Plan step; pause after the job, its cancel, pause now, resume, stop and resume to the end; the stop of the agent run with its confirmation. From step F4 (beginner mode): the start of a beginner sweep, its Measure view while running, paused and stopped, the result cards of a run of the beginner grid; the mode question, the start page with its dry-run and the result cards of an earlier sweep were tried in the browser. Still open: a sequence, close, resume from job N, redo failed, the new environment, a pause for a busy machine, a run going on after the server is stopped. Planned for the live check of step F6 | ⚪ open |
| Late heartbeat | During the sweeps of 2026-11-26 `status --watch` reported "process gone" several times although the run went on. The view no longer ends on a late heartbeat of a living process; why the heartbeat was late is unknown (not reproduced) | 🟡 partial |
| Display freeze | Once during those sweeps the display stopped responding (Windows reported `explorer.exe` waiting on `dwm.exe`) while the runner was still writing its heartbeat; the machine had to be reset and `resume` continued the run. No display driver reset or hardware error was logged; the cause is unknown | ⚪ open |
| Tests without the harness dependencies | In a fresh clone without the harness packages, three Python tests that start the harness failed with a broken pipe. Fixed on 2026-11-27: they are skipped with a message, `bench agent run` stops with the install command, and the README has an install section for a fresh clone (checked in a fresh clone with and without the packages) | ✅ done |
| LM Studio internal path repeated | The path of the internal LM Studio files (`~\.lmstudio\...`, `lms.exe`) is built separately in six TypeScript files; the Python code reads it from one module since step C3 (CR-15). A shared setting for the TypeScript probes would make other installations easier. After the public release | ⚪ open |
| Compatibility of core and web interface | Core and web interface live in one repository and one commit, and CI runs both on every push; the JSON documents carry `schema_version` (IF-01, IF-23). A separate compatibility version of core and interface is therefore not needed now (2026-12-04). Look at it again when the API (IF-02 to IF-04) gets outside clients or the web interface is released separately | ⚪ open |
| Shell sandbox decision | Needed before the first shell, git or code-running tool (task 16), for running generated code in the bias investigation (task 23) and for the 3D and cybersecurity task sets (task 6); today a throwaway folder per task without network. Candidate since 2026-12-05: NVIDIA OpenShell (open source, policy files for files, network and processes; alpha; on Windows needs WSL 2 and a container runtime), with only the tool execution in the sandbox and the harness and LM Studio on the host, optionally a fresh sandbox per attempt. An investigation comes first, compared with a plain container without network ([requirements](requirements.md), section 3, Open) | ⚪ open |
| Review of the Excel workbook | The workbook of `bench export` was only looked over by the owner (2026-12-06). After the web control interface is complete, its content and structure are reviewed in full: one agreed definition of what goes into each sheet, and how it is tested and checked (EX-06 to EX-09); the checks may use the planned verification table of requirements section 13 | ⚪ open |
| Time limit of a web export | The export route of the web server stops `bench export` after 300 s (WEB-100); an export with `--with-events` may need longer. The answer then names the folder that may hold incomplete files. To be solved later (owner, 2026-12-06), for example a longer limit for `--with-events` or a detached export | ⚪ open |
| Cleanup of `report/web/` | Every export from the web gets its own folder below `report/web/` (WEB-102) and nothing removes them. To be solved later (owner, 2026-12-06): a later `bench` command or a documented manual delete, not an automatic deletion (main session's proposal) | ⚪ open |
| Language of the core's texts | The texts the core gives to the user (option descriptions and default rules of `bench commands`, the `reason` of a run state, refusals) are English only; the web interface shows them unchanged on the Hungarian page as well, since it may not translate them (owner's manual test, 2026-12-06). Hungarian texts would be a request to the core, as for the rule texts (IF-66); to be decided in the UX review (step N) | ⚪ open |

### Dependencies

Dependency advisory in `harness/` (the same one GitHub Dependabot alert 1 shows): `npm audit` reports
[GHSA-mrhx-c7xc-m3w5](https://github.com/advisories/GHSA-mrhx-c7xc-m3w5) (memory exhaustion in `zod` below 4.6.6),
pulled in by `@lmstudio/sdk` 2.1.0, which requires `zod ^3.22.4`. Assessed as low risk for local use (availability
only; input comes from the local server and from model output, so limit tool argument sizes). Do not run
`npm audit fix --force` (it downgrades the SDK) and do not force zod 4 (reported to break the SDK). Already raised
upstream in [lmstudio-js issue 362](https://github.com/lmstudio-ai/lmstudio-js/issues/362); check again on every SDK
update.

Fixed versions in the CI workflow (`.github/workflows/offline-tests.yml`, requirement CI-10): runner image
`windows-2025`, Python 3.15.2, Node.js 26.13.0, and the actions `checkout`, `setup-python` and `setup-node` by commit
hash (2026-12-03). They are not updated automatically. Check them when GitHub warns about a deprecated image or action
in a run, and at every release; an update is a separate commit with its reason, and its first run must pass.
