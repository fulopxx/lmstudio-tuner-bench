# Testing

[Magyar](testing.hu.md)

How the project is tested, and why it is tested this way: the principles, the test layers, what CI runs, how the web
tests replace the command line, how live checks are done and recorded, and how tests are tied to the requirements.
Started on 2026-12-06. The tool choices of the plan are in [requirements](requirements.md), section 2; the web test
layers in [architecture](architecture.md), section 11.8.

## 1. Goal and principles

The tests answer one question: does a change break something that worked? They answer it on any machine, also on one
without the GPU and the LM Studio installation the project measures with. What they cannot answer is left to live
checks (chapter 5) and is written down as not verified.

- **Offline by default.** Every test that CI runs needs no GPU, no LM Studio and no live measurement (CI-07). A model
  is replaced by scripted answers, a run by recorded results.
- **No hidden dependencies.** A test does not read a file that is not in the repository: no local settings, no results
  of real runs (CI-14). A test that starts the agent harness fails in CI instead of being skipped when the harness
  cannot start (CI-08).
- **Live checks are manual.** A check with a real model is started by hand, on a small model, and never while a
  measurement is running, because it would change the measurement.
- **Every state is marked.** A requirement is verified by tests, by a live check, by review or by measurement; what
  was only tested offline is marked and listed as not tried live, so a green test run is never read as "works on the
  real machine".
- **The documents are tested too.** The English and the Hungarian version of every document must have the same
  structure, and the interface of the command line is read from the command line itself.

## 2. Test layers

### 2.1 The layers

| Layer | Tool | Where | What it protects | CI job |
|---|---|---|---|---|
| Core and command line | `unittest` | `tests/` | The logic of sweeps, runs, state, control, results, failure rules and the export; the JSON output and its schema versions; the self-describing command line | `test` |
| Agent harness, Python side | `unittest` with scripted model answers | `tests/test_agent*.py` | The agent run, its traces and the rebuild of attempts after a killed harness | `test` |
| Agent harness, TypeScript | `node --test`, `tsc` | `harness/` | Loading of the configuration, the agent loop; the type check | `test` |
| Document pairs | `unittest` | `tests/test_doc_pairs.py` | The same structure of the English and the Hungarian document | `test` |
| Web server | `unittest` with the FastAPI test client | `web/tests/test_server.py`, `web/tests/test_exports.py`, `web/tests/test_launcher.py` | Routes, error mapping, request checks; the command line is replaced by a fake (chapter 4) | `web` |
| Parity and coverage | `unittest` | `web/tests/test_parity.py`, `web/tests/test_coverage.py` | Every route names an existing command and only its options; nothing in `web/` imports the core; every command and option is classified (WEB-54 to WEB-56) | `web` |
| Fixtures | `unittest` | `web/tests/test_fixtures.py` | The recorded documents equal the answers of the real command line (WEB-53) | `web` |
| Interface components | Vitest with React Testing Library, `tsc` | `web/frontend/` | Views and components with recorded documents; every text in both languages | `web` |
| End to end | Playwright | `web/frontend/e2e/` | Every state of the control table (architecture 11.9) in the built interface with the real web server and the fake command line, in the pinned Chromium and the installed Chrome; no request to another host (WEB-148, WEB-149) | `web` |
| Live test | a script, started by hand | `tests/live_control_test.py` | Pause, resume and stop on a real model; the machine is clean afterwards | none |

![Test layers and the CI job that runs them](img/testing_layers.svg)

### 2.2 What a layer does not prove

- The server tests prove that the server handles a document correctly, not that the core still prints that document;
  the fixture check closes this gap (section 4.5).
- Offline tests prove the logic against scripted answers, not how LM Studio and a real model behave; this is the
  purpose of the live checks.
- Component tests render in a test environment, not in the browser of a user; the look is checked by hand. The
  end-to-end tests run a real browser, but against the fake command line, so they prove the interface, not the core.
- The live test file is not found by the test discovery of CI: its name does not start with `test`.

## 3. CI

### 3.1 The jobs

GitHub Actions runs two jobs on every push and every pull request (CI-01, CI-02), on a Windows runner hosted by
GitHub, with no secrets and with read access to the repository only (CI-06, CI-12). A run is stopped after 20 minutes
(CI-13).

| Job | What it runs | Packages |
|---|---|---|
| `test` | All Python tests of `tests/` (the document pairs included), the harness tests and the harness type check | Harness: from the lock file without install scripts; the optional export package: from `requirements.txt`, exactly |
| `web` | The web server tests of `web/tests/` (parity, coverage and fixture check included), the type check, the tests of the interface and the end-to-end tests (CI-19: pinned Chromium decides, installed Chrome only warns) | Server: exactly from `web/server/requirements.txt`; interface: from the lock file without install scripts; Chromium (headless shell) of the pinned Playwright version |

### 3.2 Fixed versions and what CI does not do

- The runner image, Python, Node.js and every action are fixed, actions by commit hash, so a result does not change
  without a commit (CI-10).
- CI never runs a live test, a probe, a sweep or an agent run with a real model (CI-07).
- A green CI run says that the offline tests pass on a clean checkout; it says nothing about the live checks of
  chapter 5.

## 4. The fake command line of the web tests and its fixtures

### 4.1 Why a fake command line

The web server never imports the core. For every request it runs `bench <command> --json` as a separate process and
passes the JSON document on ([architecture](architecture.md), section 11.1, decision 1; WEB-01, WEB-02). The real
command line needs data a test machine does not have: a GPU, LM Studio and the results of real runs. So the server
tests run against a fake command line, `web/tests/fake_bench.py`, which computes nothing: it answers each call with a
document recorded before (WEB-52).

| Side | Chain |
|---|---|
| Real use | browser → web server → `bench <command> --json` → core → state and result files |
| Server tests | test → web server → `fake_bench.py` → a fixture of `web/fixtures/` |

![Real use and server tests side by side](img/testing_chains.svg)

### 4.2 Fixtures

A fixture is one JSON file in `web/fixtures/`: the arguments of one call, its exit code and the document it prints,
for example `runs.json` for `bench runs --json`. When a test makes the server run that call, the fake prints this
document and exits with this code. A call without a fixture ends with exit code 2 and no document, as an argument
error of the real parser would.

The risk of a fake is that it keeps answering as the command line did when the fixture was written. When the core
changes an output (a new field, a renamed one), the web tests stay green while the real interface may already be
wrong. WEB-53 closes this gap.

### 4.3 Recording from the real command line (WEB-53)

`web/tests/record_fixtures.py` writes the fixtures by running the real command line:

```
python -m web.tests.record_fixtures           # writes the recorded fixtures
python -m web.tests.record_fixtures --check   # exit code 1 if one differs from the real answer
```

**Prepared state.** Many answers come from the files of the runs (`state/`, `results/`) and from the model registry
(`state/models.json`). The files of the development machine change with every run, and CI has none. So the recording
uses a small, fixed state that is committed with the tests, `web/fixtures/prepared/`: the answers on it are the same
on every machine and in CI. It holds:

- one sequence of the development machine with its two runs: sweep `20261203_065828` (four jobs of `qwen3-1.7b`) and
  agent run `20261203_070224` (four attempts of `qwen3-1.7b`, with traces);
- `state/latest.txt`, naming the sweep that `bench status` shows without `--run`;
- a model registry snapshot with three models: `qwen3-1.7b`, `qwen3-8b`, `qwen3-vl-8b-instruct`.

Two things were changed when the runs were copied in: the paths of the traces and sandboxes in the result rows, and
the report paths in the progress logs, are relative to the repository instead of absolute paths of the development
machine. The core opens the traces by the path of the row, so the state works in any folder.

**A temporary repository.** The core finds its folders next to its own code and has no option for another place. The
script therefore copies the code as git tracks it (`bench/`, `configs/`, `tasks/`, `harness/`; no local files such as
`*.local.json`, no `node_modules`) into a temporary folder, puts the prepared state next to it and runs
`python -m bench.cli <command> --json` there. Nothing of the core is imported (WEB-02). Every text file is copied
with the line ends git stores (LF): a Windows checkout may hold CRLF, and the core hashes some files byte by byte,
such as the task set hash of `bench agent tasks`, so the answer would otherwise depend on the checkout.

**One change to an answer.** A text that starts with the temporary folder (some commands, such as `bench agent
tasks`, print absolute paths) is written relative to it with `/`. Otherwise the fixture would hold the path of the
machine and of the temporary folder that recorded it. The script uses the resolved path of the temporary folder:
Windows may give it by a short 8.3 name (in CI `C:\Users\RUNNER~1\...`), while the core prints the long one, and the
prefix would not be found.

![Recording the fixtures from the real command line](img/testing_recording.svg)

### 4.4 Hand-written fixtures

Some fixtures cannot come from the prepared state. `HAND_WRITTEN` in the script lists each with its reason, and a test
fails on a fixture that is neither recorded nor listed, the same rule as for the interface coverage (WEB-56).

| Fixture | Why it is written by hand |
|---|---|
| `check_not_ready.json` | `bench check` reads the GPU and LM Studio of the machine, so its answer differs per machine |
| `export_formats.json` | Depends on whether XlsxWriter is installed where it runs |
| `models_slow.json` | An answer delayed by 5 s for the time limit of the interface; the real command answers at once |
| `agent_report_failed.json` | A failed step of `bench agent report` (exit code 3); the prepared runs report without one |
| `agent_show_nested_error.json` | An attempt with a nested `error` field (WEB-05); no prepared attempt has one |
| `evaluate_argument_error.json` | An argument error without a JSON document (WEB-07) |
| `plan_sweep.json`, `plan_agent.json`, `plan_sequence.json` | The plans need LM Studio (`lms ls`) or Node.js; taken from the development machine |
| `start_sweep.json`, `start_agent.json`, `start_sequence.json` | A run that takes the GPU lock; a real run needs the GPU |
| `start_refused.json`, `start_silent.json` | A start refused while another run is active, and one that neither takes the lock nor ends in time; the prepared state has no active run |
| `resume_paused.json`, `pause_ok.json`, `stop_now_ok.json`, `close_stopped.json` | Requests a living or stopped run accepts; the prepared state has none |
| `models_refresh.json` | Reads the model list of LM Studio, which differs per machine |

### 4.5 The check in CI, and what to do when it fails

`web/tests/test_fixtures.py` runs in the CI job `web`. It fails when:

- a recorded fixture differs from what the real command line answers on the prepared state now;
- a fixture is neither recorded nor hand-written, or both;
- a file of the prepared state holds a drive letter or a user folder of a machine.

When the check fails after a change of the core:

1. Run `python -m web.tests.record_fixtures`.
2. Review the change of each fixture with `git diff web/fixtures`: is the new answer intended?
3. Run the web tests; a view whose test now fails has to follow the new output.
4. Commit the fixtures together with the change that made them differ.

### 4.6 Rules for the prepared state

- Small: only the runs the tests need.
- No machine paths and no personal data; the test of 4.5 checks the paths.
- Model names only of the models the project measures.
- Changed only together with the fixtures recorded from it.

### 4.7 The end-to-end tests (WEB-148, WEB-149)

`web/frontend/e2e/` opens the built interface in a browser with Playwright. The real web server serves it on port
8771, and its command line is the fake of this chapter. The fake reads a working copy of `web/fixtures/` in the temporary
folder of the machine, never the recorded files themselves.

- **What they check.** For every state of architecture section 11.9 (sweep, agent run, sequence) the Measure view
  offers exactly the actions of the table, in advanced mode and in the beginner column. The expected labels are written
  in the test from the table, not taken from the code that implements it. A test writes the status document of its
  state into the working copy before it opens the page, so the tests run one after the other.
- **No outside request.** Every test fails when its page asks a host other than its server; such a request is aborted
  before it leaves the machine. One test makes such a request on purpose and shows that the check sees it, and the
  main views are opened once each (WEB-45).
- **Two browsers.** The Chromium pinned with Playwright is the reference. The installed Google Chrome shows that the
  interface also works in the browser the user has; it updates by itself, so in CI its failure only warns.
- **Running them.** `npm run e2e` in `web/frontend/` builds the interface and runs both browsers. It needs the pinned
  Chromium once per Playwright version (`npx playwright install chromium`) and the Python of the web server (the
  virtual environment of `web/README.md`, or `BENCH_E2E_PYTHON`). Not during a measurement.
- **Shown to fail.** On 2026-12-07 one row of the advanced table and one of the beginner column were changed on
  purpose; the tests of exactly those rows failed (the advanced row also in the sequence), and passed again after the
  change was undone.

## 5. Live checks

### 5.1 When and how

A live check is needed when a change touches what the offline tests only imitate: LM Studio, the GPU, the real
harness with a real model, or a real stop and resume. It is started by hand, on a small model, and not while a
measurement is running. Recent live checks used `qwen3-1.7b`; the control test uses a very small model.

### 5.2 The live control test

`tests/live_control_test.py` drives the command line as a user would: pause, resume, stop and resume again on a real
model, for a few minutes of GPU time. After every transition it checks that the machine is clean: no model loaded and
the LM Studio configuration folder byte-identical to its state before the test.

### 5.3 Recording what was not tried

- Every path that was not tried live is written into the roadmap, in the section "Stability and testing", in the rows
  "Not tried live" (sweep, agent harness, sequence, web export).
- A row says what is covered by offline tests only and, when something was tried live, on which date and with which
  model.
- When a live check passes, the path leaves the row and the State column of the requirement changes (chapter 6).

## 6. Requirements and tests

### 6.1 Requirement IDs

Requirements have IDs in [requirements](requirements.md) (for example `CI-07`, `WEB-53`, `EX-16`). A test names the
IDs it covers in its description, so a reader can go from a requirement to its tests and back. New requirements say how
they are verified: `test`, `live`, `review` or `measurement`.

### 6.2 The State column

The State column of the requirements shows how far a requirement is implemented and verified, which is not the same as
the status of a roadmap task:

- ✅ implemented and verified, live where a model is involved;
- 🧪 implemented, but a part is verified by offline tests only (the note says which);
- 🟡 partly implemented;
- ⚪ not implemented.

### 6.3 Traceability check

`python tools/check_requirements.py` compares the requirements with the tests: duplicate or unknown identifiers,
differences between the languages, and requirements verified by test that no test names. It runs with the unit tests
(`tests/test_requirements.py`); rules and commands are in [traceability](traceability.md).
