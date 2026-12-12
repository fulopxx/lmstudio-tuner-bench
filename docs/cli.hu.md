# Parancsreferencia

[English](cli.md)

A `bench` 0.3.0 parancsai és opciói (harness 0.3.0). A `tools/make_cli_docs.py` írja a `bench commands --json` kimenetéből; kézzel ne szerkeszd. A leírások angolok, mert a kódból származnak. Egy parancs súgója: `bench <parancs> --help`.

## bench

measure and compare local LLMs in LM Studio: speed sweeps over load settings, an agent harness and the model registry

Alparancsok: `bench run`, `bench status`, `bench pause`, `bench stop`, `bench resume`, `bench evaluate`, `bench check`, `bench export`, `bench rules`, `bench runs`, `bench grids`, `bench close`, `bench sequence`, `bench agent`, `bench models`, `bench commands`

| Opció | Érték | Alapérték | Leírás |
|---|---|---|---|
| `--version` | — | — | print the program and harness versions and exit |

## bench run

start a sweep: measure every model of the grid with every load configuration

| Opció | Érték | Alapérték | Leírás |
|---|---|---|---|
| `--grid` | `GRID` (str) | configs/quick.local.json if it exists, else configs/quick.json | grid file with the models and load configurations |
| `--models` | `MODELS` (str) | the models of the grid | comma separated model keys |
| `--where` | `WHERE` (str) | — | capability filter on the model registry, comma separated terms that all must hold: name (true), !name (false), name=value; e.g. tool_use,!vision or architecture=qwen3. Selects from --models if given, otherwise from every registered model |
| `--dry-run` | — | — | list the jobs of the run without starting anything |
| `--repeats` | `REPEATS` (int) | `2` | measurements per job |
| `--gen-tokens` | `GEN_TOKENS` (int) | `200` | tokens generated per measurement |
| `--prompt-lines` | `PROMPT_LINES` (int) | `60` | lines of the generated test prompt |
| `--load-timeout` | `LOAD_TIMEOUT` (int) | `240` | seconds allowed for loading a model |
| `--gen-timeout` | `GEN_TIMEOUT` (int) | `180` | seconds allowed for one generation, in total and between two chunks |
| `--min-free-mib` | `MIN_FREE_MIB` (int) | `3500` | free VRAM in MiB the machine check requires |
| `--max-util` | `MAX_UTIL` (int) | `30` | GPU load in percent above which the machine check fails |
| `--busy-retry` | `BUSY_RETRY_S` (int) | `90` | seconds between automatic re-checks while paused for a busy GPU (0: wait for resume) |
| `--json` | — | — | print the result as one JSON document (IF-01) |

## bench status

the state of the active run (sweep, agent or sequence), otherwise of the latest sweep

| Opció | Érték | Alapérték | Leírás |
|---|---|---|---|
| `--run` | `RUN` (str) | the active run, otherwise the latest sweep | run id (see `bench runs`); its state with the same fields, active or not (WEB-31) |
| `--watch` | — | — | refresh every 3 s until no runner is alive |
| `--jobs` | — | — | list every job of the sweep with its status |
| `--json` | — | — | print the result as one JSON document (IF-01) |

## bench pause

ask the running sweep to pause; the GPU is freed (model unloaded, a server started by the run stopped)

| Opció | Érték | Alapérték | Leírás |
|---|---|---|---|
| `--now` | — | — | pause at once instead of after the current job |
| `--source` | `SOURCE` (str) | `cli` | the source recorded with the request: the command line or the web interface |
| `--json` | — | — | print the result as one JSON document (IF-01) |

## bench stop

ask the active run to stop; a sweep can be resumed later, also after a reboot

| Opció | Érték | Alapérték | Leírás |
|---|---|---|---|
| `--now` | — | — | stop at once instead of after the current job |
| `--source` | `SOURCE` (str) | `cli` | the source recorded with the request: the command line or the web interface |
| `--json` | — | — | print the result as one JSON document (IF-01) |

## bench resume

continue a sweep or a sequence: the same process if it is paused, otherwise restart it from disk

| Opció | Érték | Alapérték | Leírás |
|---|---|---|---|
| `--run` | `RUN` (str) | the latest sweep | run id (see `bench runs`) |
| `--from` | `N` (int) | — | redo job N and every job after it |
| `--redo-failed` | — | — | measure the failed jobs again |
| `--allow-env-change` | — | — | continue even if the runtime or driver differs from the one the run started with |
| `--source` | `SOURCE` (str) | `cli` | the source recorded with the request: the command line or the web interface |
| `--json` | — | — | print the result as one JSON document (IF-01) |

## bench evaluate

rank configurations of a finished sweep (offline)

| Opció | Érték | Alapérték | Leírás |
|---|---|---|---|
| `--run` | `RUN` (str) | the latest sweep | run id (see `bench runs`) |
| `--in-tokens` | `IN_TOKENS` (int) | `2000` | prompt tokens of the request the ranking estimates the time of |
| `--out-tokens` | `OUT_TOKENS` (int) | `500` | generated tokens of the request the ranking estimates the time of |
| `--no-write` | — | — | print the evaluation without writing the report file |
| `--json` | — | — | print the result as one JSON document (IF-01) |

## bench check

the machine check of a run, without measuring (IF-20)

| Opció | Érték | Alapérték | Leírás |
|---|---|---|---|
| `--min-free-mib` | `MIN_FREE_MIB` (int) | `3500` | free VRAM in MiB the machine check requires |
| `--max-util` | `MAX_UTIL` (int) | `30` | GPU load in percent above which the machine check fails |
| `--json` | — | — | print the result as one JSON document (IF-01) |

## bench export

the tables of one or more runs as xlsx, csv, md or json (EX-01)

| Opció | Érték | Alapérték | Leírás |
|---|---|---|---|
| `runs` | `runs` (str) | — | run ids (see `bench runs`); a sequence id stands for its two runs |
| `--format` | `FORMAT` (str) | — | the file format |
| `--out` | `OUT` (str) | a new folder report/export_<time> | the folder to write into |
| `--lang` | `LANG` (str) | — | language of the summary text (xlsx and md only; default en) |
| `--with-events` | — | — | also export the events of the traces (large) |
| `--in-tokens` | `IN_TOKENS` (int) | `2000` | prompt tokens of the request the estimated seconds refer to |
| `--out-tokens` | `OUT_TOKENS` (int) | `500` | generated tokens of the request the estimated seconds refer to |
| `--list-formats` | — | — | list the formats with their availability instead of exporting |
| `--json` | — | — | print the result as one JSON document (IF-01) |

## bench rules

every failure rule with its English and Hungarian description (IF-66)

| Opció | Érték | Alapérték | Leírás |
|---|---|---|---|
| `--json` | — | — | print the result as one JSON document (IF-01) |

## bench runs

every sweep, agent run and sequence with its state (IF-21, IF-42)

| Opció | Érték | Alapérték | Leírás |
|---|---|---|---|
| `--json` | — | — | print the result as one JSON document (IF-01) |

## bench grids

every grid file of configs/ with its number of jobs, or why a run would refuse it (WEB-32)

| Opció | Érték | Alapérték | Leírás |
|---|---|---|---|
| `--json` | — | — | print the result as one JSON document (IF-01) |

## bench close

mark an unfinished run or sequence as closed (IF-22, IF-48)

| Opció | Érték | Alapérték | Leírás |
|---|---|---|---|
| `run` (kötelező) | `run` (str) | — | run id (see `bench runs`) |
| `--reason` | `REASON` (str) | — | why the run is closed (kept in its status) |
| `--json` | — | — | print the result as one JSON document (IF-01) |

## bench sequence

start a sweep and, when it is done, an agent run, with one start; one process holds the GPU for both (IF-34)

| Opció | Érték | Alapérték | Leírás |
|---|---|---|---|
| `--grid` | `GRID` (str) | configs/quick.local.json if it exists, else configs/quick.json | grid file with the models and load configurations |
| `--models` | `MODELS` (str) | the models of the grid | comma separated model keys |
| `--where` | `WHERE` (str) | — | capability filter on the model registry, comma separated terms that all must hold: name (true), !name (false), name=value; e.g. tool_use,!vision or architecture=qwen3. Selects from --models if given, otherwise from every registered model |
| `--dry-run` | — | — | print the plans of the sweep and of the agent run without starting anything (IF-39) |
| `--repeats` | `REPEATS` (int) | `2` | measurements per job |
| `--gen-tokens` | `GEN_TOKENS` (int) | `200` | tokens generated per measurement |
| `--prompt-lines` | `PROMPT_LINES` (int) | `60` | lines of the generated test prompt |
| `--load-timeout` | `LOAD_TIMEOUT` (int) | `240` | seconds allowed for loading a model |
| `--gen-timeout` | `GEN_TIMEOUT` (int) | `180` | seconds allowed for one generation, in total and between two chunks |
| `--min-free-mib` | `MIN_FREE_MIB` (int) | `3500` | free VRAM in MiB the machine check requires |
| `--max-util` | `MAX_UTIL` (int) | `30` | GPU load in percent above which the machine check fails |
| `--busy-retry` | `BUSY_RETRY_S` (int) | `90` | seconds between automatic re-checks while paused for a busy GPU (0: wait for resume) |
| `--agent-model` | `MODEL` (str) | — | agent part: model key from `lms ls` |
| `--agent-models` | `MODELS` (str) | — | agent part: comma separated model keys, run one after another (FA-40) |
| `--agent-where` | `WHERE` (str) | — | agent part: capability filter on the model registry, comma separated terms that all must hold: name (true), !name (false), name=value; e.g. tool_use,!vision or architecture=qwen3. Selects from --agent-models if given, otherwise from every registered model |
| `--agent-tasks` | `TASKS` (str) | tasks/examples.json in the program folder | agent part: task set file |
| `--agent-only` | `ONLY` (str) | every task of the set | agent part: comma separated task ids |
| `--agent-repeats` | `REPEATS` (int) | `5` | agent part: attempts per task |
| `--agent-context` | `CONTEXT` (int) | `8192` | agent part: context length the model is loaded with |
| `--agent-offload` | `OFFLOAD` (float) | `1.0` | agent part: GPU offload ratio the model is loaded with, from 0 (CPU only) to 1 (everything on the GPU) |
| `--agent-threads` | `THREADS` (at_least_one) | `8` | agent part: CPU threads the model is loaded with |
| `--agent-temperature` | `TEMPERATURE` (float) | the temperature of the sampling profile | agent part: overrides the temperature of the model's sampling profile |
| `--agent-load-timeout` | `LOAD_TIMEOUT` (int) | `240` | agent part: seconds allowed for loading a model |
| `--agent-run-timeout` | `RUN_TIMEOUT` (int) | computed: per attempt the wall time limit of its task + 5 s, times --agent-repeats, plus 120 s | agent part: seconds per model for the whole task set |
| `--agent-min-free-mib` | `MIN_FREE_MIB` (int) | `3500` | agent part: free VRAM in MiB the machine check requires |
| `--agent-max-util` | `MAX_UTIL` (int) | `30` | agent part: GPU load in percent above which the machine check fails |
| `--agent-busy-retry` | `BUSY_RETRY_S` (at_least_one) | `90` | agent part: seconds between the machine checks while the run waits for a busy machine (IF-53) |
| `--agent-scripted` | `SCRIPTED` (str) | — | agent part: JSON file with scripted replies per task id (offline, no model) |
| `--json` | — | — | print the result as one JSON document (IF-01) |

## bench agent

the agent harness: run task sets on models, report and show the results

Alparancsok: `bench agent run`, `bench agent tasks`, `bench agent report`, `bench agent show`

### bench agent run

run a task set on one or more models through the harness

| Opció | Érték | Alapérték | Leírás |
|---|---|---|---|
| `--model` | `MODEL` (str) | — | model key from `lms ls` |
| `--models` | `MODELS` (str) | — | comma separated model keys, run one after another (FA-40) |
| `--where` | `WHERE` (str) | — | capability filter on the model registry, comma separated terms that all must hold: name (true), !name (false), name=value; e.g. tool_use,!vision or architecture=qwen3. Selects from --models if given, otherwise from every registered model |
| `--tasks` | `TASKS` (str) | tasks/examples.json in the program folder | task set file |
| `--only` | `ONLY` (str) | every task of the set | comma separated task ids |
| `--repeats` | `REPEATS` (int) | `5` | attempts per task |
| `--context` | `CONTEXT` (int) | `8192` | context length the model is loaded with |
| `--offload` | `OFFLOAD` (float) | `1.0` | GPU offload ratio the model is loaded with, from 0 (CPU only) to 1 (everything on the GPU) |
| `--threads` | `THREADS` (at_least_one) | `8` | CPU threads the model is loaded with |
| `--temperature` | `TEMPERATURE` (float) | the temperature of the sampling profile | overrides the temperature of the model's sampling profile |
| `--load-timeout` | `LOAD_TIMEOUT` (int) | `240` | seconds allowed for loading a model |
| `--run-timeout` | `RUN_TIMEOUT` (int) | computed: per attempt the wall time limit of its task + 5 s, times --repeats, plus 120 s | seconds per model for the whole task set |
| `--min-free-mib` | `MIN_FREE_MIB` (int) | `3500` | free VRAM in MiB the machine check requires |
| `--max-util` | `MAX_UTIL` (int) | `30` | GPU load in percent above which the machine check fails |
| `--busy-retry` | `BUSY_RETRY_S` (at_least_one) | `90` | seconds between the machine checks while the run waits for a busy machine (IF-53) |
| `--scripted` | `SCRIPTED` (str) | — | JSON file with scripted replies per task id (offline, no model) |
| `--dry-run` | — | — | print the plan of the run (models, tasks, attempts, sampling, time limit) without starting anything (IF-24) |
| `--json` | — | — | print the result as one JSON document (IF-01) |

### bench agent tasks

the task sets of tasks/ with their number of tasks and hash, or the tasks of one set (IF-32, IF-33)

| Opció | Érték | Alapérték | Leírás |
|---|---|---|---|
| `name` | `[name]` (str, elhagyható: None) | — | name of a task set (file name without .json) or a task file path; without it every task set is listed |
| `--json` | — | — | print the result as one JSON document (IF-01) |

### bench agent report

aggregate one or more runs: pass rates, categories, chains (offline)

| Opció | Érték | Alapérték | Leírás |
|---|---|---|---|
| `--run` (ismételhető) | `RUN` (str) | the latest agent run | run id (repeatable) |
| `--tasks` | `TASKS` (str) | the copy in the run folder | judge with this task file instead of the copy in the run folder |
| `--k` | `K` (int) | `5` | k of pass^k |
| `--reliable` | `RELIABLE` (float) | `0.8` | pass rate a chain length needs to count as reliable |
| `--no-write` | — | — | print the report without writing its files |
| `--json` | — | — | print the result as one JSON document (IF-01) |

### bench agent show

the steps of one attempt with the evidence of its category (offline)

| Opció | Érték | Alapérték | Leírás |
|---|---|---|---|
| `run` (kötelező) | `run` (str) | — | run id |
| `attempt` (kötelező) | `attempt` (str) | — | <task>-<number>, e.g. chain-3a-2 |
| `--model` | `MODEL` (str) | — | model key, when the run has several models |
| `--json` | — | — | print the result as one JSON document (IF-01) |

## bench models

the model registry: installed models with their capability fields and own tags

Alparancsok: `bench models refresh`, `bench models list`

### bench models refresh

update the registry from the installed models (`lms ls`)

| Opció | Érték | Alapérték | Leírás |
|---|---|---|---|
| `--json` | — | — | print the result as one JSON document (IF-01) |

### bench models list

every installed model with its capability fields, own tags and the new flag

| Opció | Érték | Alapérték | Leírás |
|---|---|---|---|
| `--where` | `WHERE` (str) | — | capability filter on the model registry, comma separated terms that all must hold: name (true), !name (false), name=value; e.g. tool_use,!vision or architecture=qwen3. Selects from --models if given, otherwise from every registered model |
| `--new` | `[DAYS]` (int, elhagyható: 7) | — | only models first seen within DAYS days (DAYS without a value: 7) |
| `--refresh` | — | — | update the registry first |
| `--json` | — | — | print the result as one JSON document (IF-01) |

## bench commands

the whole command tree: every command with its options and defaults (CL-08)

| Opció | Érték | Alapérték | Leírás |
|---|---|---|---|
| `--json` | — | — | print the result as one JSON document (IF-01) |
