# Felületi lefedettség

[English](interface_coverage.md)

A `bench` 0.2.0 parancsai és opciói közül melyiket használják az egyes grafikus felületek. A `python -m web.coverage` írja a `bench commands --json` kimenetéből, a `web/server/routes.py` útvonaltáblából és a `web/coverage.py` besorolásából (WEB-54–WEB-56 követelmények); kézzel ne szerkeszd. A „használja” azt jelenti, hogy a szervernek van rá útvonala; az útvonalat olvasó nézetek lépésenként készülnek el (roadmap E és F).

Webes felület: 37 használt, 72 még nem használt, 5 szándékosan nem használt.

## bench

| Opció | Web | Útvonal, lépés vagy indok |
|---|---|---|
| `--version` | szándékosan nem | a verzió a `bench commands --json` kimenetével jön (/commands útvonal) |

## bench run

| Opció | Web | Útvonal, lépés vagy indok |
|---|---|---|
| maga a parancs | még nem | F lépés |
| `--grid` | még nem | F lépés |
| `--models` | még nem | F lépés |
| `--where` | még nem | F lépés |
| `--dry-run` | még nem | F lépés |
| `--repeats` | még nem | F lépés |
| `--gen-tokens` | még nem | F lépés |
| `--prompt-lines` | még nem | F lépés |
| `--load-timeout` | még nem | F lépés |
| `--gen-timeout` | még nem | F lépés |
| `--min-free-mib` | még nem | F lépés |
| `--max-util` | még nem | F lépés |
| `--busy-retry` | még nem | F lépés |
| `--json` | még nem | F lépés |

## bench status

| Opció | Web | Útvonal, lépés vagy indok |
|---|---|---|
| maga a parancs | használja | `GET /api/v1/runs/current`, `GET /api/v1/runs/{run}/status` |
| `--run` | használja | `GET /api/v1/runs/{run}/status` |
| `--watch` | szándékosan nem | a felület maga kérdezi le az állapotot 3 mp-enként (WEB-40) |
| `--jobs` | használja | `GET /api/v1/runs/current`, `GET /api/v1/runs/{run}/status` |
| `--json` | használja | a szerver mindig JSON-t kér |

## bench pause

| Opció | Web | Útvonal, lépés vagy indok |
|---|---|---|
| maga a parancs | még nem | F lépés |
| `--now` | még nem | F lépés |
| `--source` | még nem | F lépés |
| `--json` | még nem | F lépés |

## bench stop

| Opció | Web | Útvonal, lépés vagy indok |
|---|---|---|
| maga a parancs | még nem | F lépés |
| `--now` | még nem | F lépés |
| `--source` | még nem | F lépés |
| `--json` | még nem | F lépés |

## bench resume

| Opció | Web | Útvonal, lépés vagy indok |
|---|---|---|
| maga a parancs | még nem | F lépés |
| `--run` | még nem | F lépés |
| `--from` | még nem | F lépés |
| `--redo-failed` | még nem | F lépés |
| `--allow-env-change` | még nem | F lépés |
| `--source` | még nem | F lépés |
| `--json` | még nem | F lépés |

## bench evaluate

| Opció | Web | Útvonal, lépés vagy indok |
|---|---|---|
| maga a parancs | használja | `GET /api/v1/runs/{run}/evaluation` |
| `--run` | használja | `GET /api/v1/runs/{run}/evaluation` |
| `--in-tokens` | használja | `GET /api/v1/runs/{run}/evaluation` |
| `--out-tokens` | használja | `GET /api/v1/runs/{run}/evaluation` |
| `--no-write` | használja | `GET /api/v1/runs/{run}/evaluation` |
| `--json` | használja | a szerver mindig JSON-t kér |

## bench check

| Opció | Web | Útvonal, lépés vagy indok |
|---|---|---|
| maga a parancs | használja | `GET /api/v1/machine/check` |
| `--min-free-mib` | használja | `GET /api/v1/machine/check` |
| `--max-util` | használja | `GET /api/v1/machine/check` |
| `--json` | használja | a szerver mindig JSON-t kér |

## bench export

| Opció | Web | Útvonal, lépés vagy indok |
|---|---|---|
| maga a parancs | használja | `GET /api/v1/exports/formats`, `POST /api/v1/exports` |
| `runs` | használja | `POST /api/v1/exports` |
| `--format` | használja | `POST /api/v1/exports` |
| `--out` | használja | `POST /api/v1/exports` |
| `--lang` | használja | `POST /api/v1/exports` |
| `--with-events` | használja | `POST /api/v1/exports` |
| `--in-tokens` | még nem | E lépés |
| `--out-tokens` | még nem | E lépés |
| `--list-formats` | használja | `GET /api/v1/exports/formats` |
| `--json` | használja | a szerver mindig JSON-t kér |

## bench rules

| Opció | Web | Útvonal, lépés vagy indok |
|---|---|---|
| maga a parancs | használja | `GET /api/v1/rules` |
| `--json` | használja | a szerver mindig JSON-t kér |

## bench runs

| Opció | Web | Útvonal, lépés vagy indok |
|---|---|---|
| maga a parancs | használja | `GET /api/v1/runs` |
| `--json` | használja | a szerver mindig JSON-t kér |

## bench grids

| Opció | Web | Útvonal, lépés vagy indok |
|---|---|---|
| maga a parancs | használja | `GET /api/v1/grids` |
| `--json` | használja | a szerver mindig JSON-t kér |

## bench close

| Opció | Web | Útvonal, lépés vagy indok |
|---|---|---|
| maga a parancs | még nem | F lépés |
| `run` | még nem | F lépés |
| `--reason` | még nem | F lépés |
| `--json` | még nem | F lépés |

## bench sequence

| Opció | Web | Útvonal, lépés vagy indok |
|---|---|---|
| maga a parancs | még nem | F lépés |
| `--grid` | még nem | F lépés |
| `--models` | még nem | F lépés |
| `--where` | még nem | F lépés |
| `--dry-run` | még nem | F lépés |
| `--repeats` | még nem | F lépés |
| `--gen-tokens` | még nem | F lépés |
| `--prompt-lines` | még nem | F lépés |
| `--load-timeout` | még nem | F lépés |
| `--gen-timeout` | még nem | F lépés |
| `--min-free-mib` | még nem | F lépés |
| `--max-util` | még nem | F lépés |
| `--busy-retry` | még nem | F lépés |
| `--agent-model` | még nem | F lépés |
| `--agent-models` | még nem | F lépés |
| `--agent-where` | még nem | F lépés |
| `--agent-tasks` | még nem | F lépés |
| `--agent-only` | még nem | F lépés |
| `--agent-repeats` | még nem | F lépés |
| `--agent-context` | még nem | F lépés |
| `--agent-temperature` | még nem | F lépés |
| `--agent-load-timeout` | még nem | F lépés |
| `--agent-run-timeout` | még nem | F lépés |
| `--agent-min-free-mib` | még nem | F lépés |
| `--agent-max-util` | még nem | F lépés |
| `--agent-busy-retry` | még nem | F lépés |
| `--agent-scripted` | szándékosan nem | mint a `bench agent run --scripted` (WEB-12) |
| `--json` | még nem | F lépés |

## bench agent run

| Opció | Web | Útvonal, lépés vagy indok |
|---|---|---|
| maga a parancs | még nem | F lépés |
| `--model` | még nem | F lépés |
| `--models` | még nem | F lépés |
| `--where` | még nem | F lépés |
| `--tasks` | még nem | F lépés |
| `--only` | még nem | F lépés |
| `--repeats` | még nem | F lépés |
| `--context` | még nem | F lépés |
| `--temperature` | még nem | F lépés |
| `--load-timeout` | még nem | F lépés |
| `--run-timeout` | még nem | F lépés |
| `--min-free-mib` | még nem | F lépés |
| `--max-util` | még nem | F lépés |
| `--busy-retry` | még nem | F lépés |
| `--scripted` | szándékosan nem | tesztelési eszköz; a szkriptelt futás nem foglal zárat, így az azonosítója nem található meg (WEB-12) |
| `--dry-run` | még nem | F lépés |
| `--json` | még nem | F lépés |

## bench agent tasks

| Opció | Web | Útvonal, lépés vagy indok |
|---|---|---|
| maga a parancs | használja | `GET /api/v1/task-sets`, `GET /api/v1/task-sets/{name}` |
| `name` | használja | `GET /api/v1/task-sets/{name}` |
| `--json` | használja | a szerver mindig JSON-t kér |

## bench agent report

| Opció | Web | Útvonal, lépés vagy indok |
|---|---|---|
| maga a parancs | használja | `GET /api/v1/agent-runs/{run}/report` |
| `--run` | használja | `GET /api/v1/agent-runs/{run}/report` |
| `--tasks` | használja | `GET /api/v1/agent-runs/{run}/report` |
| `--k` | használja | `GET /api/v1/agent-runs/{run}/report` |
| `--reliable` | használja | `GET /api/v1/agent-runs/{run}/report` |
| `--no-write` | használja | `GET /api/v1/agent-runs/{run}/report` |
| `--json` | használja | a szerver mindig JSON-t kér |

## bench agent show

| Opció | Web | Útvonal, lépés vagy indok |
|---|---|---|
| maga a parancs | használja | `GET /api/v1/agent-runs/{run}/attempts/{attempt}` |
| `run` | használja | `GET /api/v1/agent-runs/{run}/attempts/{attempt}` |
| `attempt` | használja | `GET /api/v1/agent-runs/{run}/attempts/{attempt}` |
| `--model` | használja | `GET /api/v1/agent-runs/{run}/attempts/{attempt}` |
| `--json` | használja | a szerver mindig JSON-t kér |

## bench models refresh

| Opció | Web | Útvonal, lépés vagy indok |
|---|---|---|
| maga a parancs | még nem | F lépés |
| `--json` | még nem | F lépés |

## bench models list

| Opció | Web | Útvonal, lépés vagy indok |
|---|---|---|
| maga a parancs | használja | `GET /api/v1/models` |
| `--where` | használja | `GET /api/v1/models` |
| `--new` | használja | `GET /api/v1/models` |
| `--refresh` | szándékosan nem | a frissítésnek saját útvonala van (POST /models/refresh, F lépés), így a lista sosem írja a nyilvántartást |
| `--json` | használja | a szerver mindig JSON-t kér |

## bench commands

| Opció | Web | Útvonal, lépés vagy indok |
|---|---|---|
| maga a parancs | használja | `GET /api/v1/commands` |
| `--json` | használja | a szerver mindig JSON-t kér |
