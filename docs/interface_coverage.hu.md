# Felületi lefedettség

[English](interface_coverage.md)

A `bench` 0.3.0 parancsai és opciói közül melyiket használják az egyes grafikus felületek. A `python -m web.coverage` írja a `bench commands --json` kimenetéből, a `web/server/routes.py` útvonaltáblából és a `web/coverage.py` besorolásából (WEB-54–WEB-56 követelmények); kézzel ne szerkeszd. A „használja” azt jelenti, hogy a szervernek van rá útvonala; az útvonalat olvasó nézetek lépésenként készülnek el (roadmap E és F).

Webes felület: 111 használt, 2 még nem használt, 5 szándékosan nem használt.

## bench

| Opció | Web | Útvonal, lépés vagy indok |
|---|---|---|
| `--version` | szándékosan nem | a verzió a `bench commands --json` kimenetével jön (/commands útvonal) |

## bench run

| Opció | Web | Útvonal, lépés vagy indok |
|---|---|---|
| maga a parancs | használja | `POST /api/v1/plans`, `POST /api/v1/runs` |
| `--grid` | használja | `POST /api/v1/plans`, `POST /api/v1/runs` |
| `--models` | használja | `POST /api/v1/plans`, `POST /api/v1/runs` |
| `--where` | használja | `POST /api/v1/plans`, `POST /api/v1/runs` |
| `--dry-run` | használja | `POST /api/v1/plans` |
| `--repeats` | használja | `POST /api/v1/plans`, `POST /api/v1/runs` |
| `--gen-tokens` | használja | `POST /api/v1/plans`, `POST /api/v1/runs` |
| `--prompt-lines` | használja | `POST /api/v1/plans`, `POST /api/v1/runs` |
| `--load-timeout` | használja | `POST /api/v1/plans`, `POST /api/v1/runs` |
| `--gen-timeout` | használja | `POST /api/v1/plans`, `POST /api/v1/runs` |
| `--min-free-mib` | használja | `POST /api/v1/plans`, `POST /api/v1/runs` |
| `--max-util` | használja | `POST /api/v1/plans`, `POST /api/v1/runs` |
| `--busy-retry` | használja | `POST /api/v1/plans`, `POST /api/v1/runs` |
| `--json` | használja | a szerver mindig JSON-t kér |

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
| maga a parancs | használja | `POST /api/v1/runs/current/pause` |
| `--now` | használja | `POST /api/v1/runs/current/pause` |
| `--source` | használja | `POST /api/v1/runs/current/pause` |
| `--json` | használja | a szerver mindig JSON-t kér |

## bench stop

| Opció | Web | Útvonal, lépés vagy indok |
|---|---|---|
| maga a parancs | használja | `POST /api/v1/runs/current/stop` |
| `--now` | használja | `POST /api/v1/runs/current/stop` |
| `--source` | használja | `POST /api/v1/runs/current/stop` |
| `--json` | használja | a szerver mindig JSON-t kér |

## bench resume

| Opció | Web | Útvonal, lépés vagy indok |
|---|---|---|
| maga a parancs | használja | `POST /api/v1/runs/{run}/resume` |
| `--run` | használja | `POST /api/v1/runs/{run}/resume` |
| `--from` | használja | `POST /api/v1/runs/{run}/resume` |
| `--redo-failed` | használja | `POST /api/v1/runs/{run}/resume` |
| `--allow-env-change` | használja | `POST /api/v1/runs/{run}/resume` |
| `--source` | használja | `POST /api/v1/runs/{run}/resume` |
| `--json` | használja | a szerver mindig JSON-t kér |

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
| maga a parancs | használja | `POST /api/v1/runs/{run}/close` |
| `run` | használja | `POST /api/v1/runs/{run}/close` |
| `--reason` | használja | `POST /api/v1/runs/{run}/close` |
| `--json` | használja | a szerver mindig JSON-t kér |

## bench sequence

| Opció | Web | Útvonal, lépés vagy indok |
|---|---|---|
| maga a parancs | használja | `POST /api/v1/sequence-plans`, `POST /api/v1/sequences` |
| `--grid` | használja | `POST /api/v1/sequence-plans`, `POST /api/v1/sequences` |
| `--models` | használja | `POST /api/v1/sequence-plans`, `POST /api/v1/sequences` |
| `--where` | használja | `POST /api/v1/sequence-plans`, `POST /api/v1/sequences` |
| `--dry-run` | használja | `POST /api/v1/sequence-plans` |
| `--repeats` | használja | `POST /api/v1/sequence-plans`, `POST /api/v1/sequences` |
| `--gen-tokens` | használja | `POST /api/v1/sequence-plans`, `POST /api/v1/sequences` |
| `--prompt-lines` | használja | `POST /api/v1/sequence-plans`, `POST /api/v1/sequences` |
| `--load-timeout` | használja | `POST /api/v1/sequence-plans`, `POST /api/v1/sequences` |
| `--gen-timeout` | használja | `POST /api/v1/sequence-plans`, `POST /api/v1/sequences` |
| `--min-free-mib` | használja | `POST /api/v1/sequence-plans`, `POST /api/v1/sequences` |
| `--max-util` | használja | `POST /api/v1/sequence-plans`, `POST /api/v1/sequences` |
| `--busy-retry` | használja | `POST /api/v1/sequence-plans`, `POST /api/v1/sequences` |
| `--agent-model` | használja | `POST /api/v1/sequence-plans`, `POST /api/v1/sequences` |
| `--agent-models` | használja | `POST /api/v1/sequence-plans`, `POST /api/v1/sequences` |
| `--agent-where` | használja | `POST /api/v1/sequence-plans`, `POST /api/v1/sequences` |
| `--agent-tasks` | használja | `POST /api/v1/sequence-plans`, `POST /api/v1/sequences` |
| `--agent-only` | használja | `POST /api/v1/sequence-plans`, `POST /api/v1/sequences` |
| `--agent-repeats` | használja | `POST /api/v1/sequence-plans`, `POST /api/v1/sequences` |
| `--agent-context` | használja | `POST /api/v1/sequence-plans`, `POST /api/v1/sequences` |
| `--agent-offload` | használja | `POST /api/v1/sequence-plans`, `POST /api/v1/sequences` |
| `--agent-threads` | használja | `POST /api/v1/sequence-plans`, `POST /api/v1/sequences` |
| `--agent-temperature` | használja | `POST /api/v1/sequence-plans`, `POST /api/v1/sequences` |
| `--agent-load-timeout` | használja | `POST /api/v1/sequence-plans`, `POST /api/v1/sequences` |
| `--agent-run-timeout` | használja | `POST /api/v1/sequence-plans`, `POST /api/v1/sequences` |
| `--agent-min-free-mib` | használja | `POST /api/v1/sequence-plans`, `POST /api/v1/sequences` |
| `--agent-max-util` | használja | `POST /api/v1/sequence-plans`, `POST /api/v1/sequences` |
| `--agent-busy-retry` | használja | `POST /api/v1/sequence-plans`, `POST /api/v1/sequences` |
| `--agent-scripted` | szándékosan nem | mint a `bench agent run --scripted` (WEB-12) |
| `--json` | használja | a szerver mindig JSON-t kér |

## bench agent run

| Opció | Web | Útvonal, lépés vagy indok |
|---|---|---|
| maga a parancs | használja | `POST /api/v1/agent-plans`, `POST /api/v1/agent-runs` |
| `--model` | használja | `POST /api/v1/agent-plans`, `POST /api/v1/agent-runs` |
| `--models` | használja | `POST /api/v1/agent-plans`, `POST /api/v1/agent-runs` |
| `--where` | használja | `POST /api/v1/agent-plans`, `POST /api/v1/agent-runs` |
| `--tasks` | használja | `POST /api/v1/agent-plans`, `POST /api/v1/agent-runs` |
| `--only` | használja | `POST /api/v1/agent-plans`, `POST /api/v1/agent-runs` |
| `--repeats` | használja | `POST /api/v1/agent-plans`, `POST /api/v1/agent-runs` |
| `--context` | használja | `POST /api/v1/agent-plans`, `POST /api/v1/agent-runs` |
| `--offload` | használja | `POST /api/v1/agent-plans`, `POST /api/v1/agent-runs` |
| `--threads` | használja | `POST /api/v1/agent-plans`, `POST /api/v1/agent-runs` |
| `--temperature` | használja | `POST /api/v1/agent-plans`, `POST /api/v1/agent-runs` |
| `--load-timeout` | használja | `POST /api/v1/agent-plans`, `POST /api/v1/agent-runs` |
| `--run-timeout` | használja | `POST /api/v1/agent-plans`, `POST /api/v1/agent-runs` |
| `--min-free-mib` | használja | `POST /api/v1/agent-plans`, `POST /api/v1/agent-runs` |
| `--max-util` | használja | `POST /api/v1/agent-plans`, `POST /api/v1/agent-runs` |
| `--busy-retry` | használja | `POST /api/v1/agent-plans`, `POST /api/v1/agent-runs` |
| `--scripted` | szándékosan nem | tesztelési eszköz; a szkriptelt futás nem foglal zárat, így az azonosítója nem található meg (WEB-12) |
| `--dry-run` | használja | `POST /api/v1/agent-plans` |
| `--json` | használja | a szerver mindig JSON-t kér |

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
| maga a parancs | használja | `POST /api/v1/models/refresh` |
| `--json` | használja | a szerver mindig JSON-t kér |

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
