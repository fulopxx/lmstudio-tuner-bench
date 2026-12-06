# Testing

[Magyar](testing.hu.md)

How the project is tested, and why it is tested this way: the principles, the test layers, what CI runs, how the web
tests replace the command line, how live checks are done and recorded, and how tests are tied to the requirements.
Started on 2026-12-06. Chapter 4 is written; the other chapters are still to be written. The tool choices of the plan
are in [requirements](requirements.md), section 2; the web test layers in [architecture](architecture.md), section
11.8.

## 1. Goal and principles

To be written.

## 2. Test layers

To be written.

## 3. CI

To be written.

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

Diagram (to be drawn): the two chains side by side.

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
machine and of the temporary folder that recorded it.

Diagram (to be drawn): prepared state and the copied code in a temporary folder → real `bench` → the script writes
the fixtures, or with `--check` compares them and fails on a difference; next to it the hand-written fixtures with
their reasons.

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

## 5. Live checks

To be written.

## 6. Requirements and tests

To be written.
