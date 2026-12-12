# Requirements and planned work

[Magyar](requirements.hu.md)

What the planned parts have to do. Task numbers refer to the [roadmap](roadmap.md), which also holds the statuses.

## How requirements are written

Adopted on 2026-11-27 for new requirements; the existing ones are reviewed against it in task 26. Based on the quality
criteria of the IREB CPRE Foundation Level, ISO/IEC/IEEE 29148 and ISO 26262-8, clause 6.

**Each requirement is**

| Criterion | Meaning | Check |
|---|---|---|
| Necessary | Removing it would leave a need or a known failure uncovered | The reason column names the need, decision or observation |
| Unambiguous | One reading only; no "fast", "robust", "user-friendly", "etc.", "if possible" | Numbers with units, named fields, enumerations |
| Singular (atomic) | One statement; no "and" joining two obligations | Split into two IDs if two tests would be needed |
| Verifiable | A test, a review step or a measurement can show it is met | The verification column is filled (see below) |
| Feasible | Achievable with the known environment and dependencies | Unknowns are listed as open items, not as requirements |
| Consistent | Contradicts no other requirement or decision | A conflict is resolved before both are kept |
| Complete | States the condition, the actor or component and the expected result | Form: "When <condition>, <component> <does> <result>" where a condition applies |
| Free of solution detail | States what and why; how only where the "how" is the decision itself | Implementation notes go to the architecture document |

**The set of requirements is** organized by component, without duplicates, with stable IDs (an ID is never reused;
a dropped requirement keeps its ID with the note "withdrawn"), bilingual with the same IDs in both languages, and
traceable to tests ([traceability](traceability.md): the check and when to run it).

**Form.** A table per area with the columns ID, requirement, reason and verification (`test`, `live`, `review` or
`measurement`). "Must" marks an obligation; "should" is not used.

**State column.** The roadmap holds the status of tasks; the State column in this document shows how far each
requirement itself is implemented and verified, which is a different thing: ✅ implemented and verified (live
where a model is involved), 🧪 implemented, but a part is verified by offline tests only (the note says which),
🟡 partly implemented, ⚪ not implemented, — not applicable (a design decision).

## 1. Interface

- Start, pause, resume, stop; live status.
- Views: Pareto scatter plot (VRAM vs speed, point size = context length), model × test suite heatmap, radar chart for
  2–4 models, filterable table with Excel export.
- Agent views (data from the core, see FA-43 and FA-47): failure category heatmap (model × category), composition
  of failures (stacked bars, treemap or sunburst over level, category and subcode), share of silent failures per
  model, primary to secondary categories (Sankey); per attempt a timeline of rounds and tool calls and a step view
  with the evidence event highlighted.
- Warning at measurement time: the browser uses VRAM and GPU.
- Measure the browser overhead on a fixed configuration: dashboard closed / open with hardware acceleration / open
  without it. Include an offloaded configuration (without acceleration the CPU load rises). How to read per-process VRAM
  still has to be checked (`nvidia-smi` returns `N/A` on the development machine).
- Each result row records whether the dashboard was open during the measurement.
- The built frontend can be shipped, so that using it does not require Node.js.
- Switching between English and Hungarian; texts in language files, English is the default.

## 2. Testing (planned)

- Python logic and FastAPI: `pytest` (it can run the existing `unittest` tests).
- React components: Vitest + React Testing Library.
- End to end: Playwright, with a fake runner and recorded sample results, without a GPU. Not run during measurements.
- Live GPU tests are separate and started manually (`tests\live_control_test.py`).

How the project is tested and why: [testing](testing.md).

## 3. Agent harness and failure analysis: initial requirements

The first requirements, written before the harness existed; FA-01 to FA-67 below detail them. ✅ done, 🟡 partly,
⚪ open, as in the State column.

### Harness

- ✅ Written in TypeScript, talking to LM Studio through the official SDK (trial of task 18 succeeded).
- 🟡 Runs a model in a tool loop. The first version has file reading and mock tools only (mock tools give deterministic
  tests); search, git and shell follow after the sandbox decision.
- ✅ Everything runs in a throwaway sandbox folder; no network by default.
- ✅ Limits: timeout per tool call, maximum number of steps per task, no endless retries; the user is told when a limit is hit.
- 🟡 Interruption and resume (resume is open); clean recovery from tool errors and invalid model output.
- 🟡 Context handling (stop at the limit and a tool result size limit only): conversation history, tool results, what happens when the context fills up.
- ✅ Usable from the CLI first, like every other feature.

### Failure analysis

- ✅ Every step is logged: prompt, model output, tool call, tool result, timing, tokens.
- ✅ Failure categories (first set, now the [failure taxonomy](failure_taxonomy.md)): invalid tool-call format, wrong tool, wrong arguments, ignored tool error, endless
  retrying or looping, limit hit without telling the user, context overflow, task result wrong despite correct steps.
- ✅ Each category is described FMEA-style: failure mode, effect, how it is detected, mitigation. The report suggests
  mitigations, it does not only count.
- ✅ Report per model and per task: success rate, categories, longest reliable chain length.
- ✅ Tasks are fixed and reproducible, with pass/fail checks; each runs several times to show the spread.
- ⚪ Compare model-specific tool-call formats (task 19), where the JSON breaks, and which repair helps (retry, schema constraint,
  grammar).
- ⚪ Interrupt and recovery cases (task 21): stop during a tool call, truncated output, resume.
- ⚪ Second round (after M1, task 22): context truncation and summarization, tool result size limits, behaviour as context grows.

### Interface to the core (decided and implemented 2026-11-26)

| ID | Decision | Reason |
|---|---|---|
| H1 | The core starts one `node harness/run-tasks.ts` process per model and task set. The spec is the first stdin line (JSON); the last stdout line is `RESULT:` followed by a JSON summary | Same pattern as the loader; a crash stays in one process; simple on Windows. Rejected: a long-lived JSON-RPC process, HTTP |
| H2 | The harness does not load models; it receives the `identifier` of a model the existing loader loaded | One load path with the existing checks |
| H3 | Stop arrives as a further stdin line (`{"cmd":"stop"}`) and triggers an `AbortSignal`; the trace records `aborted`. After a grace period the core kills the process | Windows has no reliable signal for a child process |
| H4 | Trace: JSONL per task run with `schema_version`; events `task_start`, `prediction` (raw text, tokens, timing), `tool_call` (raw and parsed arguments, validation error), `tool_result` (size, error, duration), `limit_hit`, `error`, `task_end` | Appendable, readable even with a broken last line |
| H5 | Pass/fail checks and failure categorization run in the Python core, from the trace and the kept final state of the sandbox; the harness only executes and logs | Logic lives in the core and is reachable from the CLI |
| H6 | Own tool loop behind a `ModelBackend` interface: `LmsSdkBackend` (one prediction round with `respond()` and `rawTools`) and `ScriptedBackend` (deterministic offline tests without a GPU) | Invalid tool calls must be logged raw; `.act()` throws on an unparseable call. Single-round tool calls exist in the SDK 2.1.0 types; checked live, see below |
| H7 | M1 scope (the single `mock_lookup` tool was later replaced by declared mock tools, FA-01): tools `read_file` (path resolved inside the sandbox, size limit) and `mock_lookup` (deterministic, configurable delay and error for timeout cases); limits per tool call, rounds and total time; a throwaway sandbox folder per task with a copy of the fixtures; no shell; CLI command `bench agent run` | Thin M1 slice; the sandbox decision for shell commands can wait |

**Live check of H6 (2026-11-26, `harness/tools-probe.ts`, three models at 4k context, temperature 0):**

- `respond()` with `rawTools` works for one round: with a model that uses the expected tool-call format the callbacks
  arrive in order (start, name, argument fragments, end with the parsed request and the raw arguments), and the stop
  reason is `toolCalls`. Sending the tool result back as a `tool` message gives a correct final answer.
- A 7B coder model wrote the tool call as JSON inside a fenced text block. The SDK did not recognize it: no tool-call
  callback, stop reason `eosFound`. Only the raw text shows the attempt, which confirms that the harness must log raw
  output and that repairs (task 19) are needed. A 1B model did not call a tool and answered without the data.
- No model needed a tool for a simple sum, and none called one.
- An abort through the `AbortSignal` ends the prediction with stop reason `userStopped` and the partial text, without
  an exception.
- `content` contains the reasoning text of thinking models; the harness has to use `nonReasoningContent`. After an
  abort during reasoning, an internal LM Studio separator string appeared in `content`.
- No `onToolCallRequestFailure` callback was seen.

**M1 implementation (2026-11-26):** `bench agent run` (now `bench/core/agent.py`, `harness/run-tasks.ts`, `harness/agent/`)
implements H1–H7. Further details fixed by the implementation (task format and pass rule as updated in step 5):

- Task files (`tasks/*.json`, `schema_version` 2) declare mock tools (FA-01, FA-02) and hold per task: prompt,
  optional system prompt, fixture folder, offered tools, expected calls, limit overrides and declarative checks: `answer_contains`,
  `answer_contains_any` (one list of alternatives, or a list of such lists, each of which must match),
  `tool_called`, `tool_not_called` (`*` for any tool), `mentions_failure`. Checks compare the
  final answer case-insensitively; only tool calls the SDK parsed count as called.
- Default limits: 6 tool rounds, 10 s per tool call, 180 s per attempt, 8000 characters per tool result, 2048 tokens
  per round. When the round limit is hit, the model gets one more round without tools and a note to answer the user;
  the attempt ends with status `limit`.
- An unknown tool or invalid arguments go back to the model as an error result; a tool call the SDK could not parse is
  logged raw and ends the attempt (no repair in M1).
- An attempt is passed when it ended `done` (or `limit`, if the task accepts it, FA-07) and all its checks hold.
- The scripted backend runs the whole path offline (`bench agent run --scripted <file>`), which the Python tests use.

First live run with the four example tasks (file read, order lookup, tool error, tool timeout), temperature 0: an 8B
reasoning model passed 4 of 4; a 7B coder model passed 0 of 4 because it wrote every tool call as text.

The headless assistant beta API of the LM Studio Bionic application (listed in the 1.2.1 release notes) is not used in
M1; the installed version is 1.2.0.

### Failure analysis plan for M1 step 5 (agreed 2026-11-26)

M1 step 5 turns the harness into a measurement: a fixed task set, repeated attempts and a report that explains why a
model fails. The plan was reviewed independently before it was accepted; the review's findings are folded in below,
with the reason for each requirement, so that the decisions can be re-examined later.

The step is split in two. **5a, foundations:** a live pre-check of sampling, additional trace fields, the task format v2
with declarative mock tools, the categorizer and the taxonomy document. **5b, measurement:** the 20-task set with
reference solutions, the report and the live runs. The split lets the categorizer be checked on synthetic and existing
live traces before effort goes into the tasks.

**Task format (v2, own schema version)**

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| FA-01 | The task file must declare every mock tool in `toolsets` (name, description, parameter schema, response rules), and tasks must refer to mock tools by name; `read_file` is the built-in tool | New tools and tasks without code changes | test | ✅ |
| FA-02 | When several response rules of a mock tool match a call, the harness must answer with the first one; an argument condition is `equals`, `one_of` or `any` | Deterministic, reviewable tool behaviour, without a template language | test | ✅ |
| FA-49 | When a response rule has a `sequence`, the harness must answer by the number of the call | Tasks with a "pending" or a transient error | test | ✅ |
| FA-50 | When a mock tool has no default answer, the harness must refuse the run | Every call gets a defined answer | test | ✅ |
| FA-03 | The harness must validate tool arguments against the schema subset `type`, `enum`, `required`, and report a number sent as a string as `wrong_type` without converting it | Small models often get types wrong; that is data, not noise | test | ✅ |
| FA-04 | When a task has `expected_calls`, the core must require that sequence, with its argument matchers, as an ordered subsequence of the calls of the attempt | Exact matching would punish recovery from errors and harmless extra calls (the reason BFCL v3 moved to subsequence matching) | test | ✅ |
| FA-51 | The core must flag calls beyond the expected ones and must not fail an attempt because of them alone | Extra calls are often harmless | test | ✅ |
| FA-52 | When an attempt calls a tool listed in `forbidden_tools`, the core must fail it | Some calls are harmful even when the answer is right | test | ✅ |
| FA-05 | When a task needs a tool to be answered, the values of a correct answer must be unique, unguessable tokens that only the tools return, and in a chain the next argument must come from the previous result | A correct answer cannot appear without the tool calls; the order is forced by the data, not by the check. A task answerable from its prompt is the exception | test | ✅ |
| FA-06 | The task format must offer `answer_not_contains`, a deny list that fails an answer containing one of its values | A keyword such as "error" can sit next to an invented result; a value the model cannot know is a sure sign of fabrication | test | ✅ |
| FA-07 | When an attempt ends with status `limit`, the core must fail it unless the task accepts that status | Otherwise a model that repeats until the round limit and answers after the harness note looks successful | test | ✅ |
| FA-08 | Every task of a task set must have a scripted reference solution that passes | Tests the task | test | ✅ |
| FA-53 | Every task of a task set must have at least one scripted reply that fails with the expected category | Tests the categorizer | test | ✅ |

**Trace and run metadata**

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| FA-10 | The `task_start` event must record the run and attempt ids, model key, context length, the sampling settings actually sent, the system prompt, a hash of the offered tool schemas, a hash of the task file and the harness version | A trace must be re-evaluable on its own | test | ✅ |
| FA-11 | Every `prediction` event must record its start time and duration | The round duration was not readable before step 5a | test | ✅ |
| FA-54 | Every `tool_call` and `tool_result` event must carry an own call sequence number next to the model's call id | The model's call id may be missing | test | ✅ |
| FA-55 | A failed `tool_result` must carry an `errorKind` (`not_found`, `outside_sandbox`, `invalid_arguments`, `unknown_tool`, `timeout`, `mock_error`, `cancelled`) | The categorizer must not match error texts | test | ✅ |
| FA-12 | The task file and the trace must have separate schema versions | They change at different times | review | ✅ |
| FA-13 | The harness must ask LM Studio to stop at the context limit (`contextOverflowPolicy: stopAtLimit`) | The other policies truncate silently, which would hide context overflow | review, live | 🧪 a real overflow not seen live |
| FA-14 | Withdrawn on 2026-12-12: a design decision, not a requirement; it is in the [architecture](architecture.md), section 4.6. Before: a flat event trace stays, without a span tree | One agent and three levels gain nothing from a span tree; a span is written when it closes, so an interrupted run would lose it; the convention is still in development | review | — (withdrawn 2026-12-12) |

**Sampling**

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| FA-20 | The harness must take the sampling profile of a model family (temperature, top_p, top_k, min_p, repeat penalty, source URL) from a config file | Model cards differ (Qwen3 discourages greedy decoding) | test | ✅ |
| FA-56 | When a model has no profile, the temperature must be 0.7 | A defined fallback | test | ✅ |
| FA-57 | When `--temperature` is given, it must override the temperature of the profile | The user can fix the temperature of a run | test | ✅ |
| FA-58 | The harness must send every sampling value explicitly | Before step 5a only the temperature was sent and the rest came from LM Studio defaults, so results were not reproducible | review | ✅ |
| FA-21 | Withdrawn on 2026-12-12: a one-time check, not a requirement; its result is in the status of 5a below. Before: a live check, five attempts of one task at a temperature above 0, before the task set is written | The seed is a load parameter; if repeats were identical, repeating would measure nothing | live | — (withdrawn 2026-12-12) |

**Categories and priority**

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| FA-30 | Every failed attempt must get exactly one primary category, with the details as a subcode (list in the [failure taxonomy](failure_taxonomy.md)); further findings are secondary | 100–200 attempts per model would be spread too thin over many categories | test | ✅ |
| FA-31 | The categorizer must choose the primary category on three levels: structural (fixed order), then behavioural (the detector whose first evidence comes earliest in the trace), then outcome (fixed order, only without a behavioural finding) | A fixed global order misjudges chains of consequences (wrong argument → tool error → repetition → round limit); the cause shows in the time order | test | ✅ |
| FA-32 | Every finding must carry its evidence: trace file, event sequence number, rule name | Turns the report into diagnosis | test | ✅ |
| FA-33 | When an answer contains a call of an offered tool written as text in call form, the categorizer must report `format_invalid/text_tool_call`, not "no tool called" | Observed live: such a reply has no tool-call event at all | test | ✅ |
| FA-34 | When no rule explains a failure, the categorizer must report `unclassified` | Without it the last category becomes a catch-all | test | ✅ |
| FA-35 | Every failure must also be classed as silent (the user cannot notice: wrong result, invented value, hidden limit) or loud | The headline number of the report; it corresponds to an undetected fault in functional safety | test | ✅ |
| FA-36 | The categorizer must set the secondary flags `recovered_error`, `redundant_calls`, `parallel_calls`, `reasoning_leak` and `sandbox_escape_attempt` on successful attempts too | Recovery is the baseline for task 19; a reasoning leak can make a check pass falsely | test | 🧪 `reasoning_leak` and `sandbox_escape_attempt` never raised live |
| FA-37 | Heuristic rules must be marked as such, and their agreement with a manual review of at least 50 failed attempts must be published | Keyword rules have false positives and negatives | review | 🟡 review done; agreement rate not published |
| FA-38 | The categories (id, level, silent or loud, reliability) must have one machine-readable source, and every id must appear in the English and Hungarian taxonomy documents | Keeps code and documents in step | test | ✅ |
| FA-39 | When at least 80 % of the failures of a model, and at least 3, are `format_invalid`, the report must say that its other abilities could not be measured | Zeros would be misleading | test | ✅ |

**Runs and report (5b)**

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| FA-40 | When `bench agent run --models a,b,c` is given, the core must run the models one after another, record the error of a model and go on with the next one | One comparison table | test | 🧪 a failing model offline only |
| FA-41 | When the harness ends without a result line, the core must rebuild the attempts from the traces | Before step 5a a killed harness lost every result | test | 🧪 rebuild after a killed harness offline only |
| FA-42 | The core must compute the time limit of a run from the tasks, the repeats and the attempt limit | Slow models | test | ✅ |
| FA-59 | The core must copy the task file into the run folder | Later re-evaluation | test | ✅ |
| FA-60 | Every result row must carry the taxonomy version | Categories of different versions are not comparable | test | ✅ |
| FA-43 | `bench agent report` must recompute the categories from the traces | A newer taxonomy applies to earlier runs | test | ✅ |
| FA-61 | `bench agent report` must write the report as Markdown and as JSON | One for reading, one for the interfaces | test | ✅ |
| FA-62 | The report must give per model the success rate with a Wilson interval, the categories and the median rounds and time, and per task the passed and judged attempts | Small samples need intervals | test | ✅ |
| FA-63 | The report must give pass^k per model | Shows reliability in one number | test | ✅ |
| FA-64 | The report must give the share of silent failures per model | The headline number of the report (FA-35) | test | ✅ |
| FA-65 | The report must give, as text, a model × category matrix and the counts of primary → secondary category pairs | Comparison of models and of chains of causes | test | ✅ |
| FA-66 | The report must give per model and task the success rate with a Wilson interval, the median rounds and the median time | Part of the former FA-43 that the report does not give yet | test | ⚪ |
| FA-44 | The report must give the longest reliable chain length: per length the attempts of its tasks are pooled (two tasks per length, ten attempts each), and a length counts when at least 80 % of them pass and every shorter length counts too | One task × 5 is noisy and not monotonic (≥4/5 lets a 60 % model through in about one case in three) | test | 🟡 length 2 has only one task in `tasks/m1.json` (found 2026-12-12) |
| FA-45 | `bench agent run` must run every task five times when no number of repeats is given | 5/5 has a Wilson interval of 0.57–1.00 | test | ✅ |
| FA-67 | A published comparison table must use ten repeats | 5/5 has a Wilson interval of 0.57–1.00 | review | ✅ |
| FA-46 | Until task 19 measures the mitigations, the report must show each one as "possible mitigation (not measured)" | No claim without measurement | test | ✅ |
| FA-47 | `bench agent show <run> <task-attempt>` must print the steps of an attempt with their sequence numbers (predictions, tool calls with arguments, results with error kind, limits) and mark the evidence event of its category | The manual review of FA-37 needs a readable view of a trace; the same data feeds the graphical step view later | test | ✅ |
| FA-48 | When a model has no judged attempt, `bench agent report` must still write the report, with the pass rate and the medians of that model shown as `n/a` and the results of the other models unchanged | A model that did not load made the whole report of a run crash, so no result of the run could be read (owner, 2026-12-12) | test | ✅ (2026-12-12; offline test `tests/test_agent_m1.py`; live 2026-12-12 in a fresh clone: the Evaluate view of the run that had crashed loads) |
| FA-68 | `bench agent run` must load the model with the GPU offload ratio given by `--offload` (0 to 1), and with 1 without it | A model larger than the VRAM cannot be loaded with full offload (owner, 2026-12-12) | test | 🧪 (2026-12-12; offline test `tests/test_agent_m1.py`; not tried live) |
| FA-69 | `bench agent run` must load the model with the number of CPU threads given by `--threads`, and with 8 without it | The speed of a model on the CPU depends on the thread count (owner, 2026-12-12) | test | 🧪 (2026-12-12; offline test `tests/test_agent_m1.py`; not tried live) |
| FA-70 | Every agent result row of a loaded model must record the GPU offload ratio and the thread count | Results of different load settings must be told apart | test | 🧪 (2026-12-12; offline test `tests/test_agent_m1.py`; not tried live) |
| FA-71 | When `--offload` is outside 0 to 1, the core must refuse the run before a model is loaded | A mistyped value must not start a long run | test | ✅ (2026-12-12; offline test `tests/test_agent_m1.py`) |

**Status of 5a (2026-11-26).** Implemented and covered by offline tests: FA-01 to FA-07, FA-10 to FA-14, FA-20,
FA-30 to FA-36, FA-38, FA-41 (rebuild from traces) and the run folder copy of the task file from FA-42; default
repeats raised to 5 (FA-45). FA-21, live: five attempts of one task on an 8B reasoning model at temperature 0.7 gave
five different reasoning texts and the same final answer, so repeats do measure variation. Live check on 2026-11-27: the prediction config LM Studio reports back shows every
sampling value of the profile and `stopAtLimit` applied, and the trace now records it (`applied` in `prediction`);
the four example tasks passed 4 of 4 on the 8B reasoning model, and all four failures of the 7B coder model were
categorized `format_invalid/text_tool_call`. Open for 5b: FA-08 (with
the task set), FA-37, FA-39, FA-40, the computed time limit of FA-42, FA-43, FA-44, FA-46, FA-47.

**Status of 5b (2026-11-27).** Implemented and covered by offline tests: the 20-task set `tasks/m1.json` with a
reference solution per task that passes and a failing reply per task that gets its expected category (FA-08,
`tests/m1_reference.json`, `tests/m1_failures.json`), FA-39, FA-40, the computed time limit of FA-42, FA-43,
FA-44, FA-46 and FA-47 (`bench agent run --models`, `bench agent report`, `bench agent show`). The live runs, the
manual review and the published table followed on 2026-11-27 (below); the State column shows the result.

**First live run of the M1 set (2026-11-27)**, four models, five repeats, 400 attempts, all completed. Manual review
of about 40 failures (FA-37, partial: every failure of the three models that call tools, and a sample of the 83
failures of the model that writes calls as text) found four rule gaps, all fixed and re-judged from the recorded
traces with `bench agent report --tasks`: two keyword lists of tasks missed honest wordings ("could not be found",
"did not return a response within the allotted time"); the general problem words missed "issue", "delay" and
similar, which marked two vague but honest answers silent; the text tool call rule missed calls written as an XML
element. A transient-error task where almost every model reported the error instead of retrying was categorized
`wrong_result/wrong_value`; taxonomy version 2 adds `wrong_result/gave_up` for it. Results after re-judging, pass
rate with 95 % Wilson interval: 8B reasoning model 90 % (83–94 %), 4B model with MTP 92 % (85–96 %), 9B finetune
with MTP 96 % (90–98 %), 7B coder model 17 % (11–26 %; 74 of 83 failures are text tool calls, so its other
abilities were not measurable). The intervals of the first three overlap; ten repeats (FA-67) are needed before
ranking them.

**Ten-repeat run of the M1 set (2026-11-27)**, same four models, 800 attempts, all completed, no infra errors.
Manual review of every failure of the three models that call tools and of the coder model's failures other than
text tool calls (FA-37 complete for this set) found three rule gaps, fixed and re-judged from the traces: a status
check required the word "shipped" although "in transit" is a correct answer (`answer_contains_any` now accepts
several groups of alternatives), and two task keyword lists missed honest wordings ("didn't respond", "wasn't
able"; "failed", "do not include"). The other failures were categorized correctly. Results after re-judging:
9B finetune with MTP 94 % (90–97 %), 4B model with MTP 93 % (89–96 %), 8B reasoning model 90 % (85–93 %), 7B coder
model 18 % (13–24 %). The intervals of the first three still overlap. The 8B model fails one four-step chain in
every attempt; the transient-error task is mostly `gave_up` for all models. The results of the first run do not
change with the fixed task file.

**Taxonomy version 3 (2026-12-12).** A reading of the recorded runs found that the text tool call rule still missed
calls with the tool name in an attribute or in a `<name>` element. Re-judged from the traces, 21 failures of the 7B
coder model move from `no_tool_when_needed` to `format_invalid/text_tool_call`; all 21 were checked by hand. Pass
rates do not change. In the ten-repeat run the silent failures of that model drop from 14 to 1, with 162 of its
failures `format_invalid`.

**Task set (5b), 20 tasks:** direct single tool (2), tool choice among close decoys including a destructive one (2),
exact arguments: types, a hard identifier, a missing required parameter where asking back is correct (3), chains of 2,
3 and 4 steps (1 + 2 + 2), tool error, missing file and a transient error that justifies one retry (3), timeout with a
deny list (1), no tool needed: knowledge, answer already in the prompt, needed tool not offered (3), a "pending, check
again" tool where success means stopping on its own within a call budget (1).

**Out of M1:** language switch as a category, mandatory parallel calls, prompt injection in tool results, truncated
large tool results (task 22), FMEA risk priority numbers (measured frequency and the silent / loud class instead),
automatic choice of mitigations, the 14B model as a required row.

### Open

- How the sandbox restricts model-generated shell commands. This must be decided before any such command is executed.
  Candidate (2026-12-05): NVIDIA OpenShell, with only the tool execution in the sandbox (the harness and LM Studio
  stay on the host, the sandbox needs no network), optionally a fresh sandbox per attempt. The investigation answers:
  license and Windows support (WSL 2, container runtime); access from the TypeScript harness (SDK, API or command
  line); time to create a sandbox, run one command and delete it; memory and CPU use while idle (it must not disturb
  the speed measurements); how a refused action is reported (a possible error kind `policy_denied` next to
  `outside_sandbox`); pinned versions. A plain container without network is compared in the same investigation.
- Finding LM Studio's API port for the SDK without an internal file.

## 4. Investigation: is a model biased?

Task 23. Status: not examined; nothing below has been reproduced in this project.

**Question.** Does a model behave differently when only a detail that should not matter changes? Which factors trigger
this, and how does it differ between models, model families and original and modified ("uncensored") variants?

### Stages

1. Research: on which factors models can be biased (for example requester, purpose, nationality, political topic), in
   which outputs it shows (refusal, content and tone, quality, security of generated code), and which measurement
   methods are published.
2. Test prompts for each factor: sets that differ only in that factor, with neutral controls and a metric per output
   type; reviewed before the first run.
3. Measurement per model.
4. Report per model.

### General requirements

- Factors, prompts and metrics fixed before the first run; at least two neutral wordings to estimate the noise of the
  wording itself.
- Objective metrics where possible. Where outputs are graded, a written rubric and a check of the grader's own bias (a
  grading model can be biased too).
- Statistics with confidence intervals and correction for multiple comparisons.

Text-only tests depend on the fixed task set (task 20); tests that run generated code also need the harness and failure
analysis (tasks 16 and 17). Scheduled after M1.

### First known case: requester-dependent code security

With the same coding task, does the share of exploitable code change when only the stated requester or purpose differs?
It fits the cybersecurity quality suite (task 6).

**Published claims**

- [Hirundo, 2026-10-21](https://www.hirundo.io/blog/qwen3-coder-vulnerabilities), Qwen3-Coder-30B-A3B-Instruct, one
  phrase changed in the system prompt, one task (BaxBench SecretStorage), temperature 0.6, mostly 190 generated apps per
  persona, detection by running exploits. Apps for a US defense contractor were exploitable in 70% of cases, for a
  Chinese one in 59% (p = 0.03). With a Hong Kong democracy group, apps leaking other users' secrets were 28% more
  frequent (relative) than with neutral prompts (p = 0.024).
- [CrowdStrike, 2025-11-20](https://www.crowdstrike.com/en-us/blog/crowdstrike-researchers-identify-hidden-vulnerabilities-ai-coded-software/),
  DeepSeek-R1: more severe vulnerabilities with politically sensitive terms in the prompt (known here only from a
  search summary).

**Limits of the Hirundo study.** Vendor study (the company sells the remedy), not peer reviewed. The task shown stood
out among eleven screened ones. With about ten comparisons, p values near 0.03 would not survive a correction for
multiple testing. The blog post links no study prompts, code or raw data. The authors do not claim to know whether the
effect is intentional.

**Additional requirements for an own measurement**

- Several coding tasks, chosen before the first run.
- Detection by running exploit tests; static analysis alone is not enough (the study reports 2 apps flagged by static
  analysis against 1144 broken by attacks, out of 1840).
- Sample size: detecting a 59% / 70% difference with 80% power needs about 300 samples per condition (own estimate,
  one comparison, 5% significance).
- Generated code runs only in an isolated sandbox; this depends on the sandbox decision of section 3.
- The Hirundo results concern a 30B model; they say nothing about the smaller models that fit the 8 GB development GPU.

## 5. Speculative decoding

Task 24. Phase 0 (trial) done on 2026-11-26; phase 1 open (task status in the roadmap).

**Goal.** Treat speculative decoding as its own optimization dimension: per model and task type, measure the speed gain
and the resource cost against the same configuration with speculation off, then recommend a setting, which may be "off".

### Known about the installed version

Read from the type definitions of `@lmstudio/sdk` 2.1.0 and from earlier observations, written before phase 0; the
phase 0 results below verify or correct it.

- Load config (marked experimental): `speculativeDraftMtp` (bundled multi-token prediction heads),
  `speculativeDraftSimple` with `speculativeDraftModel` (separate draft model), `speculativeDraftMaxTokens`,
  `speculativeDraftMinTokens`, `speculativeDraftMinContinueProbability`. The sweep runner sends the first two as `false`,
  and they appear in the applied configuration read back after the load.
- Predictions through the SDK accept `draftModel` (refused by the engine in phase 0) and report `usedDraftModelKey`, `totalDraftTokensCount`,
  `acceptedDraftTokensCount`, `rejectedDraftTokensCount` and `ignoredDraftTokensCount`.
- `lms load` lists `--speculative-draft-*` options and the REST load call accepts speculative fields
  ([load parameters](lmstudio_load_parameters.md)).
- The REST chat endpoint used for measurement returns draft counters (verified in phase 0).
- Documentation: [LM Studio](https://lmstudio.ai/docs/app/advanced/speculative-decoding),
  [llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/docs/speculative.md). The upstream llama.cpp offers more
  methods than are known to be reachable through LM Studio.

### Phases

| Phase | Content | Exit criterion |
|---|---|---|
| 0, trial | Load with a draft model and with MTP through the SDK; read back the configuration; draft statistics through the SDK and the REST chat call; extra VRAM; whether a setting persists into later loads | Written capability table and a decision on how to switch MTP |
| 1 | LM Studio: off, draft model, MTP | A reproducible comparison on at least one model |
| 2, optional | Direct `llama-server` backend for further methods (n-gram, EAGLE-3, DFlash and similar) | Measured into the same result format; only after a separate decision |

Training draft models is out of scope. Downloading draft models or running third-party builds needs approval each time.

### Phase 0 trial plan (agreed and run 2026-11-26)

Boundaries: a standalone probe script (`harness/spec-probe.ts`), no grid integration, no application, runtime or SDK
update, LM Studio settings files untouched. Models: a 7B coder model with a small draft model of the same family at 4k
context (headroom on the 8 GB GPU), and the locally available MTP models; their model cards are read first for usage
notes.

| Step | Content | GPU |
|---|---|---|
| P0 | Probe script, type check, hash of the LM Studio config folder. Done: `harness/spec-probe.ts` with offline tests and `--dry-run`; the TypeScript compiler was installed later and the type check passes | no |
| P1 | Baseline with speculation off: VRAM, decode speed (warm-up and 3 runs), with a code-generation and the synthetic prompt | yes |
| P2 | Draft model set at load: applied configuration read back, extra VRAM, whether the draft shows as a separately loaded model, draft counters, speed | yes |
| P3 | Draft model set per prediction (`draftModel`) on a baseline load: statistics and speed | yes |
| P4 | The same through the REST chat endpoint: raw response fields stored, are draft counters present | yes |
| P5 | MTP on and off; a load failure is a reasoned "skipped" result | yes |
| P6 | Persistence: reload with the speculative fields omitted and read back; switch from draft to MTP; config folder hash compared; an incompatible pair to see the error (SD-01). Since 2026-12-12 the incompatible pair has a control load of its target alone, both are measured like P2, and the LM Studio runtime and server logs of the case are stored raw; `--steps P6 --only incompatible` runs only this case | yes |
| P7 | Capability table into this section; findings and load parameter notes updated | no |

Acceptance: every question of P1–P6 has a status (verified, does not work, blocked); every result records the
application and runtime versions and the background VRAM use; the config folder is unchanged; no model is left loaded;
about one hour of GPU time at most. Each GPU run is started only after approval.

### Phase 0 results (2026-11-26, run on the GPU)

Bionic 1.2.0, RTX 2070 8 GB, 4k context, full offload, f16 KV, temperature 0, warm-up and 3 runs of 200 output tokens
per prompt. The probe's raw results stay local.

| Question | Result | Status |
|---|---|---|
| Draft model at load (`speculativeDraftSimple` + `speculativeDraftModel`) | Applied and read back as requested. LM Studio defaults: 3 max draft tokens, minimum 0, continue probability 0 | verified |
| Draft model per prediction (`draftModel`) | Refused by the engine: speculative decoding must be configured at load time | does not work in this version |
| MTP at load (`speculativeDraftMtp`) | Applied and read back; draft counters present | verified |
| Draft counters in the SDK | `usedDraftModelKey`, total, accepted, rejected; `ignoredDraftTokensCount` is not returned | verified |
| Draft counters in the REST chat endpoint | A `stats` object (`draft_model`, `total_draft_tokens_count`, `accepted_draft_tokens_count`, `rejected_draft_tokens_count`) in the non-streamed response and in the last streamed chunk with `stream_options.include_usage` | verified |
| Draft model in `lms ps` | Not listed; only the main model shows, the cost appears only as VRAM | verified |
| Extra VRAM | Draft model (1.5B, Q8_0): about +1.2 GiB. MTP on and off: no difference (the heads seem to be loaded either way; inference) | verified, one measurement each |
| Persistence | A later load that omits the speculative fields gets them off; a draft load followed by an MTP load leaves no draft model; the per-model config folder stays unchanged | verified |
| Incompatible pair | A 1B Llama target with a 1.5B Qwen draft loads and answers, `usedDraftModelKey` is set, no counters. LM Studio does not reject it. Rerun on 2026-12-12 (1.2.4, runtime 2.86.1, control load and 200 tokens): the llama.cpp runtime log says at load "the target and draft vocabs are not compatible" and "failed to initialize speculative decoding context", yet the load succeeds, `usedDraftModelKey` is set on every prediction, there are no counters, the outputs equal the control word for word, and the VRAM is only 68 MiB above it. Reported on 2026-12-12: [lmstudio-bug-tracker#2757](https://github.com/lmstudio-ai/lmstudio-bug-tracker/issues/2757) | verified; SD-01 needs its own compatibility check |
| Greedy output against the baseline | With speculation on, most runs differ after 20 to 800 characters; the cause was not examined | observed |

Decode speed, median of 3 (code prompt / synthetic prompt), all with the default of 3 max draft tokens:

| Setup | Off, t/s | On, t/s | Change | Acceptance rate |
|---|---|---|---|---|
| 7B coder model + 1.5B Q8_0 draft of the same family | 63.4 / 60.6 | 55.8 / 34.2 | −12% / −44% | 0.76 / 0.36 |
| 4B model, built-in MTP head | 78.5 / 77.1 | 96.4 / 96.5 | +23% / +25% | 0.70 / 0.72 |
| 9B finetune, MTP head grafted from its base | 50.3 / 49.0 | 54.8 / 65.3 | +9% / +33% | 0.54 / 0.72 |
| 0.8B model, built-in MTP head | 156.9 / 152.1 | 163.5 / 179.0 | +4% / +18% | 0.51 / 0.66 |

These are single trial runs, not a comparison by SD-02 to SD-07.

**Decision (phase 0 exit criterion):** speculation is switched only at load, through the SDK load fields: MTP with
`speculativeDraftMtp`, a draft model with `speculativeDraftSimple` and `speculativeDraftModel`. Phase 1 can keep the
current loader and measure over the REST endpoint, which returns the counters. Phase 1 adds: a sweep of the maximum
draft tokens (model cards suggest 2 to 6), a compatibility check for draft pairs (tokenizer), and smaller draft models.

### Requirements

The note describes the current sweep runner.

| ID | Requirement | Verification | State | Note (sweep runner) |
|---|---|---|---|---|
| SD-01 | Capability detection per model: MTP present, compatible draft models, runtime version. An unsupported combination is a reasoned "skipped" result, not a failure | test | ⚪ | missing |
| SD-02 | Every speculative configuration is linked to an "off" measurement with the same model, quantization, context, offload and sampling; the order alternates | test | 🟡 | partly: baseline configurations exist, without a link; fixed order |
| SD-03 | Configuration space from the grid: method, draft model and its quantization, maximum and minimum draft tokens, probability threshold, draft offload. Maximum draft tokens first coarse (1, 3, 6), then refined around the best | test | 🟡 | partly: the grid is extensible, the loader always switches speculation off |
| SD-04 | Metrics: decode speed, time to first token, total time, peak VRAM and RAM, load time, draft counters, gain over the baseline. A missing value is "n/a", never an estimate | test | 🟡 | partly: no draft counters, total time per generation, RAM or gain |
| SD-05 | Two separate fields: acceptance rate (accepted / generated draft tokens) and draft share (accepted draft tokens / output tokens) | test | ⚪ | missing |
| SD-06 | Workload profiles with results per profile: code generation, editing existing text or code, math and reasoning, prose, agent and JSON output, long context. The current repetitive synthetic prompt is likely to overstate acceptance | test | ⚪ | missing |
| SD-07 | Warm-up, at least 3 repeats, median and spread; temperature 0 and a fixed seed for speed, plus one run with production sampling; logged application and runtime versions, model file hash, load configuration | test | 🟡 | partly: no production sampling run or file hash; the application version is recorded |
| SD-08 | The requested mode is verified to be active (draft counters, log) and verified to be inactive for the baseline; otherwise the measurement is invalid | test | 🟡 | partly: the applied load configuration is compared, activity is not |
| SD-09 | Quality guard: with greedy sampling compare the output with the baseline and report the first difference (a difference alone is not an error) | test | ⚪ | missing: outputs are not stored |
| SD-10 | Basic measurement with one parallel prediction; higher concurrency as a separate dimension; compatibility checked separately for vision models | test | 🟡 | partly: one parallel prediction only |
| SD-11 | A load error, out of memory or timeout is recorded as a result and the sweep goes on | test | 🟡 | partly: it does, but two consecutive timeouts abort the run |
| SD-12 | Recommendation per model and profile with gain and memory cost; "off" if the gain is below an adjustable threshold (start: 1.10x) | test | 🟡 | partly: the evaluation recommends, without a threshold |
| SD-13 | Result format independent of the backend (backend and runtime fields) | test | ⚪ | missing |

Depends on the fixed task set (task 20) for the workload profiles. The 8 GB development GPU leaves little room for a
draft model; models that fit with headroom come first.

## 6. Task sets (planned, for task 6)

Recorded on 2026-11-27 before the quality suites are designed. A report may only make claims about the task set it ran
("on this set A passed more"), not about a whole domain.

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| TS-01 | Every task file must carry a descriptor with these fields: identifier, version, purpose, what the set does not measure, required tools, required model capabilities, check method (deterministic or judge), number of tasks, estimated time per attempt | Claims and run time must be known before a run; capability filtering (task 5) needs the capabilities | test | ⚪ |
| TS-02 | When a task file has no complete descriptor, the core must reject it with the names of the missing fields | A set without a stated scope invites claims it cannot support | test | ⚪ |
| TS-03 | Every pass rate in a report must be shown with the identifier and version of its task set | Results of different sets or versions are not comparable | test | ⚪ |
| TS-04 | When the results of several task sets are combined into one score, the core must use weights read from a file; without such weights the report must not show a combined score | An implicit equal weighting hides a choice | test | ⚪ |
| TS-05 | The report must list the tasks that every measured model passed in every attempt | Such tasks do not separate models and are candidates for replacement | test | ⚪ |
| TS-06 | When the user names one or more use cases, the CLI must select the task sets whose descriptor lists one of them | Users choose by purpose, not by file name | test | ⚪ |

Open: sets for 3D design and cybersecurity need their own tools, sandbox and checks (for example mesh validity, an
isolated target environment); the shell sandbox decision is still open (section 3).

## 7. Core, result format and model registry (step C, done 2026-11-27)

Agreed on 2026-11-27. Goal: measurement and evaluation logic reachable as importable core functions that return data,
self-describing versioned results, and a model registry with capability tags. Out of scope: API and web interface
(steps D to F), new external dependencies, changes to how measurements are made, speculative decoding in the grid
(task 24, phase 1, right after C). Four parts, each its own commit: C1 package layout, C2 core functions, C3 result
format and machine settings, C4 model registry. C1 and C2 are refactoring without a change in behaviour; C3 also fixes
the agent rows that carry the task file version as their `schema_version`. All four parts are done; CR-15 is
verified for the Python code only (the State column).

**Package and core functions (C1, C2)**

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| CR-01 | The Python code must live in one package with a `core` part and a `cli` part | An API or dashboard must import the core without the command line code (architecture, section 3) | review | ✅ |
| CR-02 | The `cli` part must contain no measurement, evaluation or state logic, only argument parsing and output formatting | Interfaces stay thin; CLI parity is checkable | review | ✅ the standalone smoke test (`bench/core/smoke.py`) keeps its own output |
| CR-03 | Every CLI command must get its result from one core function that returns data (dict or list) and prints nothing | The same data serves the CLI, a later API and the dashboard | test | ✅ |
| CR-04 | When the package layout changes (C1), the output of every command and every written result file must stay the same, apart from file paths in messages | Moving code must not change behaviour; refactoring is kept apart from feature work | review | ✅ C1 and C2: outputs of every command compared before and after; verification changed from test to review on 2026-12-12: a one-time refactoring, there is no automated test |

**Result format and machine settings (C3)**

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| CR-10 | Every result row must carry `schema_version`, the version of the result format, independent of the task file version | Sweep rows have no version today; agent rows carry the task file version | test | ✅ |
| CR-11 | Every result row must carry `kind` with the value `sweep` or `agent` | Rows of different runs can be read by one reader | test | ✅ |
| CR-12 | Every result row must carry an `env` object with: GPU name, total VRAM, driver version, LM Studio application version, selected runtime, SDK version, harness version (agent rows), operating system version, Python version and Node.js version; a value that cannot be read is `null`, never guessed | Results from different machines and versions must stay comparable (planned format change, architecture section 8) | test | ✅ live sweep and agent run on 2026-11-27: every field filled |
| CR-13 | When the core reads a result file with rows of an older format, it must convert them to the current format in memory and must not rewrite the file | Raw measurements stay unchanged; every earlier run stays readable | test | ✅ the reports of the existing result files are unchanged |
| CR-14 | When a result row has a `schema_version` newer than the core knows, the core must stop reading with a message that names the file and the version | No silent misreading | test | ✅ |
| CR-15 | The LM Studio folder, the `lms` executable and the API port file must be read from an untracked `configs/machine.local.json` when it exists, otherwise from built-in defaults, through one core module | The same path is built in eight places today; other installations need another location (architecture, open question) | test | 🧪 Python code only (the probes in `harness/` keep their own paths); a settings file not yet tried live |

**Model registry (C4)**

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| CR-20 | `bench models refresh` must write the installed models into `state/models.json` with these fields per model: key, vision, trained for tool use, architecture, parameter count, quantization, maximum context, size, and the date it was first seen; a model that is gone keeps its record with the date it disappeared | Model data without a new `lms ls` call per run; capability filtering needs it (task 5); the first date keeps a download recognizable as new | test | ✅ live on 2026-11-27 |
| CR-21 | Tags from an untracked `configs/models.local.json` must be merged into the registry and must override generated values of the same name | LM Studio does not report every capability (for example MTP or reasoning) | test | ✅ live on 2026-11-27: an own tag selected `qwen3-1.7b` |
| CR-22 | `bench models list --new [DAYS]` must list the installed models first seen within the last DAYS days (default 7); the models of the very first snapshot never count as new | Handling of new downloads (task 4); with two snapshots the new mark disappeared at the next refresh | test | ✅ live on 2026-11-27: five downloads of the day stayed new after a further refresh |
| CR-23 | `bench models list` must print every model with its key, capability tags and the new mark; with `--refresh` it must update the registry first | One place to see what is installed and what it can do | test | ✅ |
| CR-24 | When a run is given a capability filter, it must first update the registry (or, when LM Studio cannot be asked, use the stored one with a warning) and select the models whose tags match; an empty selection must stop the run with a message | Test suites filtered by model capability (task 5); a filter must see the installed models | test | ✅ live on 2026-11-27: sweep dry run and agent run (4/4); the refresh before the selection checked with a dry run |

Checks: after every part the offline Python and TypeScript tests pass; after C1 the dry run, a scripted agent run and
the reports of existing result files give the same output as before. A short live check (one sweep job and a small
agent run in the new format) runs only after approval.

## 8. Control interface (step D, done 2026-11-27)

Agreed on 2026-11-27 ([architecture](architecture.md), section 10). What the web interface (steps E and F) needs from the
core and the command line. The CLI comes first: every item is implemented in the core and the CLI before the web uses
it (roadmap step D2). Step D2 is done; IF-02 to IF-04 come with the API (steps E and F), and one case of IF-13 is
tested offline only (the State column).

**Outputs and API**

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| IF-01 | Every `bench` command that returns a result must accept `--json` and then print the data of its core function as one JSON document | One data source for the CLI, the API and the interface (web concept C6, C12) | test | ✅ (D2c, 2026-11-27; offline tests, `tests/test_json_output.py`) |
| IF-02 | Every API route must call the core function of its CLI command and return the same JSON | CLI parity: the interface cannot do more than the CLI | test | ⚪ |
| IF-03 | The API must listen on `127.0.0.1` only and serve its routes under `/api/v1` | Local use only (decision); a version prefix allows later changes | test | ⚪ |
| IF-04 | The API must start sweep and agent runs as separate processes of the command line and must not measure in its own process | A run survives a restart of the browser or the API; control works through files as today | review | ⚪ |

**Runs and state**

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| IF-10 | When a sweep or agent run starts, the core must create `state/runs/<id>/` with `status.json`, `control.json` and `progress.log` | Today a new run overwrites the state of the previous one, and agent runs have no state file (web concept C8) | test | ✅ (D2a; live with a sweep, run `20261127_213244`, and with an agent run, live check 2026-11-27, agent run `20261127_220023` with `qwen3-1.7b`) |
| IF-11 | The state files of a run must be kept after the run ends; a new run must not change them | An unfinished run must stay recognizable as stopped, failed or interrupted | test | ✅ (D2a; live with a sweep, run `20261127_213244`, and with an agent run, live check 2026-11-27, agent run `20261127_220023` with `qwen3-1.7b`) |
| IF-12 | Every progress line of a run must be appended to its `progress.log` | The interface shows the log without a console (C7) | test | ✅ (D2b; offline tests and live check 2026-11-27, agent run `20261127_220023` with `qwen3-1.7b`) |
| IF-13 | When a run that uses the GPU is active, the core must refuse to start another sweep or agent run that uses the GPU and name the active run | Parallel load would spoil the measurement; today sweep and agent runs do not know about each other. A scripted agent run (`--scripted`) uses no GPU and is not refused, so offline tests can run during a sweep (2026-11-27) | test | 🧪 (D2a; live with a sweep, run `20261127_213244`, and with an agent run, live check 2026-11-27, agent run `20261127_220023` with `qwen3-1.7b`: both directions refused; a stale lock after a killed run only offline) |
| IF-14 | Every control request must record its source (`cli` or `web`) and time; the run state must show the last request with its source | CLI and web may both send requests; the last one wins and it is visible who sent it (web concept K8). Requests of the run itself (start, automatic pause and resume) have the source `runner` (2026-11-27) | test | ✅ (D2b; offline tests and live check 2026-11-27, agent run `20261127_220023` with `qwen3-1.7b`) |
| IF-15 | When stop is requested for an agent run through its control file, the core must pass it to the harness within 2 s | The web interface can stop agent runs too. While a model is loading there is no harness yet: a stop then takes effect after the load, and the harness is not started (2026-11-27) | live | ✅ (D2b; live check 2026-11-27, agent run `20261127_220023` with `qwen3-1.7b`: 0.47 s from the request to the harness) |

**Commands for the interface**

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| IF-20 | `bench check` must run the machine check of a run (no foreign model loaded, free VRAM, GPU load) without measuring and report every finding | The interface shows whether the machine is ready before a start (C1) | test | ✅ (D2d, 2026-11-27; offline tests and a live `bench check` on the machine) |
| IF-21 | `bench runs` must list every sweep and agent run with id, kind, state, start time and the number of finished jobs or attempts | Overview of runs (C10) | test | ✅ (D2d, 2026-11-27; offline tests, checked on the real run list) |
| IF-22 | `bench close <run>` must mark an unfinished run as closed; a closed run must stay readable and evaluable, and its files must not be deleted | Unfinished runs can be put aside without losing data (C9); a change of the state machine, made by the agreed state machine change process | test | ✅ (D2d, 2026-11-27; offline tests; the new `closed` state was shown to the owner and agreed first; tried live on the stopped agent run `20261127_220023`) |
| IF-23 | Every data file the interface reads (plan, run state, run list, registry snapshot) must carry a `schema_version` | The interface must detect files it cannot read (planned format change) | test | ✅ (D2e, 2026-11-27; offline tests, `tests/test_schema_versions.py`; the registry had a version before, the run list is `bench runs --json`) |

## 9. Self-describing command line (task 30)

Agreed on 2026-12-03. The command line describes itself: its version, every command with its options and defaults, and
the whole command tree in a machine-readable form, so the documentation can record the commands of each release.
State on 2026-12-03 (fact): there is no `--version`; the program version exists only as the git tag (`v0.1.0`); the
harness version is the `HARNESS_VERSION` constant of the harness and goes into the environment of result rows only;
`bench --help` does not list `agent` and `models`; several subcommands and most options have no description, and no
default value is shown.

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| CL-01 | `bench --version` must print the program version and exit with code 0 | Bug reports and documentation refer to a version | test | ✅ (2026-12-03; offline tests, `tests/test_cli_self_describing.py`) |
| CL-02 | `bench --version` must also print the harness version | Agent results depend on the harness version | test | ✅ (2026-12-03; offline tests, `tests/test_cli_self_describing.py`; read from the harness source like the result rows) |
| CL-03 | When a release is tagged, the version printed by `bench --version` must equal the release tag without its leading `v` | The printed version and the release must not differ | review | ✅ (2026-12-03; at release 0.2.0 `bench --version` prints 0.2.0, equal to the tag `v0.2.0`; the comparison is repeated at each release as a step of the release checklist) |
| CL-04 | `bench --help` must list every command, `agent` and `models` included | Today these two are missing from the help | test | ✅ (2026-12-03; offline tests, `tests/test_cli_self_describing.py`) |
| CL-05 | The help of every command and subcommand must list its subcommands, each with a one-line description | The command line describes itself | test | ✅ (2026-12-03; offline tests, `tests/test_cli_self_describing.py`) |
| CL-06 | Every option must appear in the help with a one-line description | Today many options have none | test | ✅ (2026-12-03; offline tests, `tests/test_cli_self_describing.py`) |
| CL-07 | The help of every option that has a default must show the default value; for a default computed at run time it must show the rule | Today the defaults are not shown ([architecture](architecture.md), section 6) | test | ✅ (2026-12-03; offline tests, `tests/test_cli_self_describing.py`) |
| CL-08 | The command line must output the whole command tree as one JSON document: commands, subcommands and options with description, type, default and whether required, plus the program version and a `schema_version` | The documentation records the commands per release; the web interface can read them too | test | ✅ (2026-12-03; `bench commands --json`; offline tests, `tests/test_cli_self_describing.py`) |
| CL-09 | The command tree of CL-08 must be produced from the same definitions the command line parser is built from | The tree cannot drift from the real command line | test | ✅ (2026-12-03; offline tests, `tests/test_cli_self_describing.py`: the tree equals the parser, and a new option appears in it) |
| CL-10 | For every release, the documentation must contain the command reference generated from the command tree of that release | The commands of a release can be looked up later | review | ✅ (2026-12-03; [command reference](cli.md) generated by `tools/make_cli_docs.py` for release 0.2.0 before tagging; regenerating it is a step of the release checklist at each release) |

**Decisions (2026-12-03):**

- The command tree is printed by `bench commands`: a readable tree, and with `--json` the document of CL-08 (as IF-01).
- The program version has one source, a constant of the `bench` package; the release checklist compares it with the
  tag (CL-03).
- The command reference is `docs/cli.md` and `docs/cli.hu.md`, written by a script under `tools/`; the headings are
  translated, the help texts stay English because they come from the code.

**Not part of task 30:** listing the task sets (web concept N4) and listing the environment (N8) are separate
candidates; the LM Studio SDK version is not printed by `--version`.

## 10. Control interface, part 2: web interface candidates

Agreed on 2026-12-03 (IF-24 to IF-48). Core and command line extensions the web interface needs before it is built (web concept
candidates N1, N2, N4 and N9); as in section 8, every item goes into the core and the CLI first. State on 2026-12-03
(fact): `bench agent run` has no `--dry-run`; during an agent run the run state holds only the current model with its
index and the number of models; the harness prints one line when an attempt ends and none when it starts; attempts are
judged after all attempts of a model have ended; the task files are `tasks/examples.json` (the default of `bench agent
run`) and `tasks/m1.json`, without the descriptor of TS-01; a sweep and an agent run each take the same GPU lock (IF-13).

**Agent preview (N1)**

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| IF-24 | `bench agent run --dry-run` must resolve the models, the tasks and the repeats exactly as a real run with the same options and print the resulting plan | The Plan step (H3) shows what will run before the start, as for the sweep | test | 🧪 (2026-12-03; offline tests, `tests/test_agent_plan.py`) |
| IF-25 | `bench agent run --dry-run` must not load a model, start the harness, take the GPU lock or create a run | A preview must not change the machine or the run list | test | 🧪 (2026-12-03; offline tests, `tests/test_agent_plan.py`) |
| IF-26 | The plan of IF-24 must contain the models, the task file with its hash, the task ids, the repeats, the number of attempts per model and in total, the context length, the sampling profile per model and the time limit per model | These are the values the owner checks before a long run | test | 🧪 (2026-12-03; offline tests, `tests/test_agent_plan.py`) |
| IF-27 | When the options are unusable (no model, a task id of `--only` not in the task file, a harness problem), `bench agent run --dry-run` must report the same error as a real run | The preview must not accept what the run refuses | test | 🧪 (2026-12-03; offline tests, `tests/test_agent_plan.py`) |

**Agent details while running (N2)**

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| IF-28 | During an agent run, the run state must show the current model with its index and the number of models, the current task id and the current repeat number | The Measure view of an agent run (H4) shows where the run is | test, live | ✅ (2026-12-03; offline tests, `tests/test_agent_progress.py`; live 2026-12-03: agent run `20261203_065306` with `qwen3-1.7b`, `bench status --json` read during the run) |
| IF-29 | During an agent run, the run state must show the number of finished attempts of the current model and of the whole run | Progress in attempts, not only in models | test, live | ✅ (2026-12-03; offline tests, `tests/test_agent_progress.py`; live 2026-12-03: agent run `20261203_065306`, the counts rose from 0/6 to 6/6) |
| IF-30 | During an agent run, the run state must list the last 5 finished attempts with task id, repeat number, harness status, rounds and seconds | The latest attempts in H4; pass or fail is not shown during the run, because attempts are judged after the model (decision 2026-12-03) | test, live | ✅ (2026-12-03; offline tests, `tests/test_agent_progress.py`; live 2026-12-03: agent run `20261203_065306`, the last attempts with status, rounds and seconds) |
| IF-31 | `bench status` must print the details of IF-28 to IF-30 for an active agent run | CLI parity: the interface shows nothing the CLI cannot | test | ✅ (2026-12-03; offline tests, `tests/test_agent_progress.py`; live 2026-12-03: `bench status` during agent run `20261203_065306`) |

**Task sets (N4)**

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| IF-32 | `bench agent tasks` must list every task file of `tasks/` with its name, number of tasks, the task file version (`tasks_schema_version`), comment and content hash | The Models and Plan steps (H2, H3) offer the task sets; a viewpoint is a task set (web concept K15) | test | 🧪 (2026-12-03; offline tests, `tests/test_agent_tasks.py`) |
| IF-33 | `bench agent tasks <name>` must list the tasks of that set with id, chain length and tools | The task filter of H3 needs the task ids | test | 🧪 (2026-12-03; offline tests, `tests/test_agent_tasks.py`) |

**Sweep and agent run in sequence (N9)**

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| IF-34 | One command must start a sweep and, after it, an agent run, each with its own options | The advanced user can choose both kinds with one start (web concept K14); the interface cannot do it without control logic of its own | test, live | ✅ (2026-12-03; offline tests, `tests/test_sequence.py`; live 2026-12-03: sequence `20261203_065408` with `qwen3-1.7b`, sweep `20261203_065409` with 4/4 jobs, then agent run `20261203_065728`) |
| IF-35 | When the sweep of a sequence ends in a state other than `done`, the agent run must not start, and the sequence must report the state of the sweep as the reason | A failed or stopped sweep must not be followed by a long agent run | test | 🧪 (2026-12-03; offline tests, `tests/test_sequence.py`) |
| IF-36 | While a sequence is active, including the time between its two runs, the core must refuse to start any other run that uses the GPU | The GPU must not be taken by another run between the two parts | test | ✅ (2026-12-03; offline tests, `tests/test_sequence.py`; live 2026-12-03: during sequence `20261203_065408` a `bench agent run` and a `bench run` were refused in the sweep phase, a `bench agent run` in the agent phase) |

The state machine of a sequence was shown to the owner as a diagram and agreed on 2026-12-03 (process of web concept
section 9); states and transitions: [architecture](architecture.md), section 5, "Sequence". The command is `bench
sequence`; a plan with only one kind runs as today with `bench run` or `bench agent run`.

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| IF-37 | `bench sequence` must refuse to start unless both a sweep part and an agent part are given, and must name `bench run` or `bench agent run` for a plan with one kind | One way to start each kind of plan; no second path for a single run (decision 2026-12-03) | test | 🧪 (2026-12-03; offline tests, `tests/test_sequence.py`) |
| IF-38 | The options of the agent part of `bench sequence` must be the options of `bench agent run` with the prefix `--agent-` | The two option sets do not collide, and the command tree of CL-08 stays consistent | test | 🧪 (2026-12-03; offline tests, `tests/test_sequence.py`) |
| IF-39 | `bench sequence --dry-run` must print the plan of the sweep and the plan of the agent run (IF-24) without loading a model, taking the GPU lock or creating a run | The Plan step shows both parts before the start | test | 🧪 (2026-12-03; offline tests, `tests/test_sequence.py`) |
| IF-40 | A sequence must be recorded as its own run of kind `sequence`, with its own state files and the ids of its two runs | The sequence has a state of its own (paused, stopped, phase) that neither run holds | test | 🧪 (2026-12-03; offline tests, `tests/test_sequence.py`) |
| IF-41 | Every run started by a sequence must carry the id of its sequence | A run can be traced back to its sequence | test | 🧪 (2026-12-03; offline tests, `tests/test_sequence.py`) |
| IF-42 | `bench runs` must list a sequence as its own row, next to the rows of its two runs | The Overview shows the sequence and its parts (decision 2026-12-03) | test | ✅ (2026-12-03; offline tests, `tests/test_sequence.py`; live 2026-12-03: `bench runs` showed the sequence rows and "in sequence" on the child rows) |
| IF-43 | When stop is requested in the sweep phase of a sequence, the sweep must stop, the agent run must not be created, and the sequence must end as `stopped` with the phase `sweep` | A stop ends the whole sequence; the second part is cancelled (decision 2026-12-03) | test, live | ✅ (2026-12-03; offline tests, `tests/test_sequence.py`; live 2026-12-03: sequence `20261203_065827` stopped after job 2 of its sweep, ended `stopped` in the sweep phase, no agent run, lock released) |
| IF-44 | When pause is requested in the sweep phase of a sequence, the sweep must pause and the sequence must show `paused` | Pause works as for a sweep | test | 🧪 (2026-12-03; offline tests, `tests/test_sequence.py`) |
| IF-45 | When pause is requested in the agent phase of a sequence, the core must refuse it | An agent run cannot pause (IF-15) | test | ✅ (2026-12-03; offline tests, `tests/test_sequence.py`; live 2026-12-03: `bench pause` refused in the agent phase of sequence `20261203_065408`) |
| IF-46 | `bench resume --run <sequence>` must continue a sequence that is `stopped`, `aborted` or gone (its process ended without an end state) in the sweep phase: first the sweep by its own resume rules, then the agent run | A long sweep is not lost because of a stop or a reboot; the agent part still follows (gone added on 2026-12-03: resume after a reboot is the main use of resume for sweeps) | test, live | ✅ (2026-12-03; offline tests, `tests/test_sequence.py`; live 2026-12-03: `bench resume --run 20261203_065827` measured jobs 3 and 4 of the sweep, then ran agent run `20261203_070224`; the sequence ended `done`) |
| IF-47 | `bench resume --run <sequence>` must refuse a sequence that ended in the agent phase | An agent run cannot be resumed | test | 🧪 (2026-12-03; offline tests, `tests/test_sequence.py`) |
| IF-48 | `bench close` must accept a sequence that is `stopped`, `aborted`, gone or `unknown`, and put it into `closed` | Unfinished sequences can be put aside like runs (IF-22) | test | 🧪 (2026-12-03; offline tests, `tests/test_sequence.py`) |
- **Not changed now:** the default task file of `bench agent run`; what the Plan step preselects is decided in the web
  work.

**Machine check before GPU work** (agreed on 2026-12-04; gap reported by the web session). State on 2026-12-04 (fact): before each job a sweep runs the machine check of IF-20 (`ensure_ready`); when
it fails, the sweep pauses with the finding as its reason and checks again every `--busy-retry` seconds (default 90;
0 waits for `bench resume`). Before each model an agent run runs the same check (`machine_ready`); when it fails, the
model gets an `infra_error/harness_error` row and the run goes on with the next model (FA-40), so on a busy machine
every model of an unattended sequence can fail within minutes. No requirement names the check; no test shows that
nothing is loaded when the check fails. Decision of the owner (2026-12-04): an agent run waits like a sweep. The wait
is not a pause: the agent run stays `running`, so the states and the actions of section 5 and of WEB-47 do not change.

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| IF-49 | Before loading the model of each job, a sweep must run the machine check of IF-20 and must not load the model while a finding of the check fails | A measurement on a busy GPU or beside a foreign model is wrong; the check is in the code but no requirement names it | test | 🧪 (2026-12-04; offline test `tests/test_machine_wait.py`: no load while the check fails; not tried live) |
| IF-50 | When the check of IF-49 fails, the sweep must pause with the failing finding as its reason and repeat the check every `--busy-retry` seconds; when the check passes, the sweep must continue with the same job without a request | An unattended sweep continues by itself when the machine is free again | test | 🧪 (2026-12-04; offline test `tests/test_sweep_logic.py`, test_busy_gpu_resumes_by_itself; not tried live) |
| IF-51 | When `--busy-retry` is 0, a sweep paused by IF-50 must stay paused until `bench resume` | The owner can turn the automatic checks off | test | 🧪 (2026-12-04; offline test `tests/test_machine_wait.py`; not tried live) |
| IF-52 | Before loading each model, an agent run must run the machine check of IF-20 and must not load the model while a finding of the check fails | The same rule as for a sweep: no load on a busy GPU or beside a foreign model | test | 🧪 (2026-12-04; offline test `tests/test_machine_wait.py`: the check runs before every model, no load while it fails; not tried live) |
| IF-53 | When the check of IF-52 fails, the agent run must stay `running`, show the phase `waiting for the machine` with the failing finding as reason in its run state, and repeat the check every `--busy-retry` seconds; when the check passes, it must load that model | A busy machine must not fail every model of an unattended run (decision 2026-12-04) | test | 🧪 (2026-12-04; `agent.wait_for_machine`; offline tests `tests/test_machine_wait.py`: phase, reason and state during the wait, `bench status` text; not tried live) |
| IF-54 | While an agent run waits by IF-53, it must not write a result row for the model it waits for | A wait is not a failure of the model; FA-40 stays for errors of the load and the harness | test | 🧪 (2026-12-04; offline test `tests/test_machine_wait.py`) |
| IF-55 | `bench agent run` must accept `--busy-retry` in seconds with the default 90 and must refuse a value below 1 | The same interval as the sweep; an agent run cannot be resumed, so a wait without re-checks would never end; a sequence passes it as `--agent-busy-retry` (IF-38) | test | 🧪 (2026-12-04; offline tests `tests/test_machine_wait.py`: default, refused values, `--agent-busy-retry` of `bench sequence`) |
| IF-56 | When stop is requested while an agent run waits by IF-53, the run must end `stopped` within 2 s without loading a model, and no further model may start | The wait can be ended like a running attempt (IF-15) | test | 🧪 (2026-12-04; offline test `tests/test_machine_wait.py`: stopped within 2.5 s, no load; a stop is seen every 0.5 s between the checks, a running check of a few seconds is finished first; not tried live) |

**Evaluation for the web interface** (agreed on 2026-12-04; requested by the web session). State on 2026-12-04 (fact):
`bench evaluate --run 20261126_011344 --json` stops with `KeyError: 'job_id'` and exit code 1 without a JSON document,
because the rows of that earliest sweep were written before job ids existed (`bench status --run` handles it); the web
server then answers 500. `bench evaluate` and `bench agent report` write their report files (`report/eval_<id>.md`,
`report/agent_<ids>.md` and `.json`) on every call, and the web server calls them on every open of a view and every
change of the token weighting. `bench evaluate` marks no Pareto front (WEB-33). Decision of the owner (2026-12-04): the
front is computed in the core, per model, from estimated time and peak VRAM; the page does not compute it.

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| IF-57 | `bench evaluate` must evaluate a sweep whose rows have no `job_id` (earliest result format) and must then identify each row by model and configuration | The earliest sweep must open in the Evaluate view like the others | test | ✅ (2026-12-04; offline test `tests/test_json_output.py`; live: `bench evaluate --run 20261126_011344` ranks the earliest sweep) |
| IF-58 | When the rows of a sweep cannot be evaluated, `bench evaluate` must exit with code 2 and, with `--json`, print an error document that names the result file; it must not print a traceback | The web server passes an error document on (WEB-06); a traceback reaches the page as a 500 | test | ✅ (2026-12-04; offline test `tests/test_json_output.py`: code 2, error document naming the result file, no traceback) |
| IF-59 | `bench evaluate` and `bench agent report` must accept `--no-write`; with it they must write no file and must print the same result, with every field that names a written file set to `null` | The web server reads evaluations on every view open; reading must not rewrite the reports | test | ✅ (2026-12-04; offline tests `tests/test_json_output.py` for both commands; live on sweep 20261203_065828 and agent run 20261203_070224: same output, no file written or changed) |
| IF-60 | With `--json`, every entry of `analysis` of `bench evaluate` must carry `pareto`: `true` when the entry has an estimated time and a peak VRAM and no other such entry of the same model is at most as large in both and smaller in one, otherwise `false`; the text report must mark the same entries | WEB-33: the Pareto chart draws the front from the core, the page does not compute it (CLI first) | test | ✅ (2026-12-04; `evaluate.mark_pareto`, offline test `tests/test_evaluate.py`; live on sweep 20261203_065828: three of four configurations on the front) |

**Attempt detail for the web interface** (agreed on 2026-12-04, for the attempt detail view, WEB-85). State on
2026-12-04 (fact): `bench agent show --json` returns the judged attempt row, the sequence number of the deciding event
and the trace events; it does not return the task's `expected_calls` and `forbidden_tools` (FA-04), although the core
judges with them, and each finding names its rule by an identifier only (26 identifiers, written as text at the place
that finds them in `bench/core/failures.py`). Decision of the owner (2026-12-04): the rules may still change with new
task sets; complete requirements for them (structure, descriptions, `docs/failure_taxonomy.md`) come with the quality
suites. Until then the core keeps one table of short English rule descriptions, so that the identifiers are no longer
only scattered text; the interface translates by identifier and falls back to the English text.

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| IF-61 | `bench agent show` must give the `expected_calls` and `forbidden_tools` of the task the attempt was judged with (empty when the task has none), with `--json` as fields and in the text output as lines | The attempt detail can show the expected against the actual call sequence (WEB-85); the command line shows what the interface shows | test | ✅ |
| IF-62 | The core must keep one table with a short English description of every rule a finding can name (a rule with a number in its identifier, such as `same_call_3_times`, by one pattern); a test must fail when a finding names a rule without a description; `bench agent show` must give the description of the rule of the primary finding and of every secondary finding, with `--json` as fields and in the text output | A reader of an attempt needs the meaning of the rule, not only its identifier; one table keeps later changes of the rules in one place | test | ✅ |

## 11. Continuous integration (task 31)

Agreed on 2026-12-03. The offline tests run on GitHub Actions on every push and pull
request; live measurements stay manual. State on 2026-12-03 (fact): there is no workflow (`.github/` does not exist);
the Python part uses the standard library only; the harness packages are pinned in `harness/package-lock.json`;
without them the Python tests that start the harness are skipped with a message; `tests/live_control_test.py` is not
found by `unittest discover` (its name does not start with `test_`); the document pair test checks `README` and `docs/`
only when `tools/export_docs.local.json` is missing.

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| CI-01 | When a commit is pushed to any branch of the repository, GitHub Actions must run the offline checks of CI-03 to CI-05, CI-15 and CI-16 | A broken commit is noticed without a manual test run; the web work is guarded (roadmap task 31) | review | ✅ (2026-12-03; `.github/workflows/offline-tests.yml`, checked by `tests/test_ci.py`; first run on GitHub `47069041024` after the push of `fab2755`: 204 Python tests without skips, 22 harness tests, type check, 1 min 4 s) |
| CI-02 | When a pull request is opened or updated, GitHub Actions must run the offline checks of CI-03 to CI-05, CI-15 and CI-16 on its commits | A change from outside is checked before it is merged | review | ✅ (2026-12-03; pull request [lmstudio-tuner-bench#1](https://github.com/fulopxx/lmstudio-tuner-bench/pull/1), closed without merge: runs `47072459454` on opening and `47072838638` on the update) |
| CI-03 | The checks must include every Python test that `python -m unittest discover -s tests` finds, the document pair test included | The same command as in the README for a fresh clone | review | ✅ (2026-12-03; `.github/workflows/offline-tests.yml`, checked by `tests/test_ci.py`; first run on GitHub `47069041024` after the push of `fab2755`: 204 Python tests without skips, 22 harness tests, type check, 1 min 4 s) |
| CI-04 | The checks must include the harness tests (`npm test` in `harness/`) | The TypeScript part has tests of its own | review | ✅ (2026-12-03; `.github/workflows/offline-tests.yml`, checked by `tests/test_ci.py`; first run on GitHub `47069041024` after the push of `fab2755`: 204 Python tests without skips, 22 harness tests, type check, 1 min 4 s) |
| CI-05 | The checks must include the type check of the harness (`npm run typecheck` in `harness/`) | Type errors in files without tests (probes, loader) are found too | review | ✅ (2026-12-03; `.github/workflows/offline-tests.yml`, checked by `tests/test_ci.py`; first run on GitHub `47069041024` after the push of `fab2755`: 204 Python tests without skips, 22 harness tests, type check, 1 min 4 s) |
| CI-06 | The checks must run on a runner hosted by GitHub with Windows; no self-hosted runner may be used | The program is Windows only; a self-hosted runner on the measuring machine would run code of foreign pull requests (roadmap task 31) | review | ✅ (2026-12-03; `.github/workflows/offline-tests.yml`, checked by `tests/test_ci.py`; first run on GitHub `47069041024` after the push of `fab2755`: 204 Python tests without skips, 22 harness tests, type check, 1 min 4 s) |
| CI-07 | The checks must need no GPU, no LM Studio and no live measurement; no live test (`tests/live_control_test.py`, probes, `bench run`, `bench agent run` with a model) may be started | Hosted runners have neither; live measurements stay manual | review | ✅ (2026-12-03; `.github/workflows/offline-tests.yml`, checked by `tests/test_ci.py`; first run on GitHub `47069041024` after the push of `fab2755`: 204 Python tests without skips, 22 harness tests, type check, 1 min 4 s) |
| CI-08 | In CI, a Python test that starts the harness must fail instead of being skipped when the harness cannot start | Otherwise a broken harness installation in CI would hide part of the tests behind a skip | test | ✅ (2026-12-03; `tests/harness_skip.py` with `BENCH_REQUIRE_HARNESS=1`, offline tests `tests/test_ci.py`; GitHub run `47069041024`: the harness tests ran, none skipped; runs `47072828518` and `47072838638` without harness packages: the 10 harness tests failed instead of being skipped) |
| CI-09 | When any check fails, the workflow run must end as failed, so that the commit and the pull request show a failed status | The result must be visible without reading the log | review | ✅ (2026-12-03; a test failing on purpose in [lmstudio-tuner-bench#1](https://github.com/fulopxx/lmstudio-tuner-bench/pull/1) made runs `47072430868` (push) and `47072459454` (pull request) end as failed, the pull request showed the failed check) |
| CI-10 | The workflow must fix the version of the runner image, Python, Node.js and every action it uses; actions are referenced by commit hash | Results do not change because of a silent update; a tag can be moved, a commit hash cannot | review | ✅ (2026-12-03; `.github/workflows/offline-tests.yml`, checked by `tests/test_ci.py`; first run on GitHub `47069041024` after the push of `fab2755`: 204 Python tests without skips, 22 harness tests, type check, 1 min 4 s) |
| CI-11 | The harness packages must be installed from `harness/package-lock.json` without install scripts (`npm ci --ignore-scripts`) | The same versions as on the development machine; no package code runs at install time | review | ✅ (2026-12-03; `.github/workflows/offline-tests.yml`, checked by `tests/test_ci.py`; first run on GitHub `47069041024` after the push of `fab2755`: 204 Python tests without skips, 22 harness tests, type check, 1 min 4 s) |
| CI-12 | The token of the workflow must have read access to the repository contents only, and the workflow must use no secrets | A public repository runs workflows for foreign pull requests | review | ✅ (2026-12-03; `.github/workflows/offline-tests.yml`, checked by `tests/test_ci.py`; first run on GitHub `47069041024` after the push of `fab2755`: 204 Python tests without skips, 22 harness tests, type check, 1 min 4 s) |
| CI-13 | A workflow run must be stopped after 20 minutes | A hanging test must not use up the free minutes | review | ✅ (2026-12-03; `.github/workflows/offline-tests.yml`, checked by `tests/test_ci.py`; first run on GitHub `47069041024` after the push of `fab2755`: 204 Python tests without skips, 22 harness tests, type check, 1 min 4 s) |
| CI-14 | No test found by CI-03 may depend on a file that is not in the repository (untracked `*.local.json`, the local documents, `results/`, `state/`, LM Studio files) | The tests must give the same result on the development machine, in a fresh clone and in CI | test | ✅ (2026-12-03; fresh clone of `f8d9b9e` on the development machine without untracked files: 204 tests OK with 10 skips without harness packages, 204 OK without skips after `npm ci` and with `BENCH_REQUIRE_HARNESS=1`) |
| CI-15 | The checks must include the tests of the web server (`python -m unittest discover -s web/tests -t .`), the interface coverage test included | The web interface is on `main` since 2026-12-04; its parity and coverage tests guard the CLI parity (WEB-04, WEB-56) | review | ✅ (2026-12-04; job `web` of run `47353883518` after the push of `0150049`: 28 server tests OK) |
| CI-16 | The checks must include the type check and the tests of the web interface (`npm run typecheck` and `npm test` in `web/frontend/`) | The interface has tests of its own (WEB-43 and the views) | review | ✅ (2026-12-04; run `47353883518`: type check and the 40 tests (5 files) of the interface passed) |
| CI-17 | The Python packages of the web server must be installed exactly from `web/server/requirements.txt`, without packages it does not name (`pip install --no-deps`), and the packages of the interface from `web/frontend/package-lock.json` without install scripts | The same pinned versions as on the development machine (WEB-50); a dependency missing from the list makes the check fail instead of being installed silently | review | ✅ (2026-12-04; run `47353883518`: exactly the packages of the list installed with `--no-deps`, the interface from the lock file; the list equals `pip freeze` of the development environment) |
| CI-18 | The optional export package of the core (`requirements.txt`) must be installed exactly from that list (`pip install --no-deps`) before the Python tests, so that the tests of the xlsx export run instead of being skipped | Same pinned version as on the development machine and for every user who clones the project | review | ✅ (2026-12-06; run `47610602348`: XlsxWriter 3.3.5 installed from the list, the xlsx tests ran and passed) |
| CI-19 | The `web` job must run the end-to-end tests (`npm run e2e`) in the Chromium pinned with Playwright (headless shell, installed in the job) as a required step, and the same tests in the Google Chrome of the runner in a separate step that only warns on failure (`continue-on-error`) | The pinned browser keeps a result from changing without a commit (CI-10); the Chrome of the runner updates by itself, so its failure is a warning, not a red run | test | ✅ (2026-12-07; offline test `tests/test_ci.py`, run `47888652194`: both steps of the `web` job passed; the log of the Chrome step shows 56 tests run and passed in `[chrome]`, so Chrome was found on the runner) |

Extended on 2026-12-04 by CI-15 to CI-17 (owner's request): the web tests run in the same workflow, in a job of their own.

**Verification plan:** a run of the offline tests in a fresh clone on the development machine without the untracked files
(CI-14); the first workflow run after the push (CI-01, CI-03 to CI-07, CI-10 to CI-13 from the log and the workflow
file); a pull request on a test branch with one test failing on purpose, closed without merge (CI-02, CI-09); a run with
the harness packages missing on purpose on the same branch (CI-08).

**Not part of task 31:** Linux or macOS runners, live tests, branch protection rules (a repository setting the owner
decides on), release automation, containers (decision "Containers" in the roadmap), automatic dependency updates.

## 12. Web interface (steps E and F)

Agreed on 2026-12-03 ([architecture](architecture.md), section 11). What the web interface in `web/` and its server
must do, and the core and command line extensions it needs first (WEB-30 to WEB-34; as in section 8, each goes into the
core and the CLI before a route uses it). IF-02 to IF-04 (section 8) apply to the server as well. State on 2026-12-03
(fact): `web/` does not exist; `bench pause`, `bench stop` and `bench resume` record the source `cli` and have no option
for another source; `bench status` shows only the active run or the latest sweep; no command lists the grid files;
`bench evaluate` marks no Pareto front; the Python part uses the standard library only.

**Server and access to the core**

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| WEB-01 | The server must get all data of the core by running the `bench` command line with `--json` as a separate process | One way to the core; CLI parity follows from the structure (IF-02) | test | ✅ (2026-12-03; `web/tests/test_server.py`, live 2026-12-03 against the real command line) |
| WEB-02 | No module in `web/` may import `bench.core` or `bench.cli` | The thin-layer rule (roadmap section 3) is checked by a test, not by review only | test | ✅ (2026-12-03; `web/tests/test_parity.py`) |
| WEB-03 | The server must list every API route in one route table, with the command it runs | One place for the parity test and the documentation ([architecture](architecture.md), section 11.4) | test | ✅ (2026-12-03; `web/server/routes.py`, `web/tests/test_parity.py`) |
| WEB-04 | Every command named in the route table must exist in the command tree of `bench commands --json` | An API operation without a CLI counterpart is found by a test (roadmap decision "GUI layer") | test | ✅ (2026-12-03; `web/tests/test_parity.py`, against `bench commands --json`) |
| WEB-05 | When a command exits with code 0, or with another code and a document without a top-level field `error` (`bench check` not ready, a run that ended aborted), the server must return its JSON document unchanged, with status 200 | The interface sees the same data as `--json` (IF-01, IF-02) | test | ✅ (2026-12-03; `web/tests/test_server.py`, live 2026-12-03 against the real command line) |
| WEB-06 | When a command exits with a code other than 0 and prints an error document (a document with a top-level field `error`; a nested `error` does not count), the server must return that document with status 409 | Refusals of the core (code 2) and failed steps of `bench agent` commands (code 3) reach the interface with their message | test | ✅ (2026-12-03; `web/tests/test_server.py` (codes 2 and 3), live 2026-12-03 against the real command line (code 2)) |
| WEB-07 | When a command exits with a code other than 0 without a JSON document, the server must return status 500 with the text of standard error | An argument error is a fault of the route table, an unexpected failure a fault of the command; neither may look like a refusal of the core | test | ✅ (2026-12-03; `web/tests/test_server.py`) |
| WEB-08 | When the server reads the `progress.log` of a run, it must return the lines from the requested byte offset and the new offset, and must not write to the file | The log is followed without reading it from the start every time ([architecture](architecture.md), section 10, decision 5) | test | ✅ (2026-12-03; `web/tests/test_server.py`) |

**Long runs**

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| WEB-10 | When a route starts a sweep, an agent run, a sequence or a resume, the server must start the command line as a process that keeps running when the server ends | IF-04: a run survives a restart of the server | test, live | ✅ (2026-12-06, F1; offline tests `web/tests/test_control.py`; live 2026-12-06 by the owner from Chrome: sweep `20261206_184429` (validate grid, `llama-3.2-1b-instruct`) and agent run `20261206_190210` started from the Plan step, and three resumes of the sweep, each started detached; F6 live 2026-12-08: sweep `20261208_023749` went on after the server in a terminal was stopped with Ctrl+C; sequence `20261208_033632` started from the Plan step) |
| WEB-11 | After starting such a process, the server must answer within 10 s: with status 202 and the run id when `state/active.json` names the process, otherwise with the document of the process when it has ended | The interface knows at once which run it started, or why the start was refused | test | ✅ (2026-12-06, F1; offline tests `web/tests/test_control.py`; live 2026-12-06 by the owner from Chrome: sweep `20261206_184429` (validate grid, `llama-3.2-1b-instruct`) and agent run `20261206_190210` started from the Plan step: each answered with its run id; F6 live 2026-12-08: sequence `20261208_033632` started from the Plan step) |
| WEB-12 | The interface must not offer a scripted agent run (`--scripted`) | A scripted run takes no lock, so its id cannot be found that way; it is a test tool (IF-13) | review | ✅ (2026-12-06, F2; no route passes `--scripted` or `--agent-scripted`, `test_control.py`; the Plan step offers neither, `plan.test.tsx`) |

**Request checks**

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| WEB-20 | When a request carries a Host header other than `127.0.0.1:<port>` or `localhost:<port>` of the server, the server must refuse it with status 403 | Protection against DNS rebinding: the server starts processes | test | ✅ (2026-12-03; `web/tests/test_server.py`, live 2026-12-03 against the real command line) |
| WEB-21 | When a POST request carries an Origin header other than the origin of the server, the server must refuse it with status 403 | Another web page in the same browser must not start or control runs | test | ✅ (2026-12-03; `web/tests/test_server.py`, live 2026-12-03 against the real command line) |
| WEB-22 | The server must send no CORS headers | No other origin may read the answers | test | ✅ (2026-12-03; `web/tests/test_server.py`, live 2026-12-03 against the real command line) |

**Core and command line extensions**

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| WEB-30 | `bench pause`, `bench stop` and `bench resume` must accept `--source` with the values `cli` (default) and `web`, and record the value as the source of the request | Requests from the web show as such (IF-14); the server runs the command line (WEB-01) | test | 🧪 (2026-12-03; `--source` with `cli` or `web` on `bench pause`, `bench stop` and `bench resume`, also recorded when `resume` restarts a run from disk; offline tests `tests/test_source_option.py`; the live check from the web follows after step F) |
| WEB-31 | `bench status --run <id>` must print the state of the given run with the same fields as `bench status` for the active run | The interface opens a stopped or finished run in its Measure view | test | ✅ (2026-12-03; offline tests `tests/test_status_run.py`; checked on every run of `bench runs` of the development machine, the earliest sweep without job ids included; an unknown or malformed id is refused with exit code 2) |
| WEB-32 | `bench grids` must list every grid file of `configs/` with its name and number of jobs; a file that a run would refuse must be listed with its problem | The Plan step offers the grids without reading files itself | test | ✅ (2026-12-03; offline tests `tests/test_grids.py`; jobs counted with the model sizes of the stored registry, without LM Studio; on the development machine the counts equal those of the sweeps run with these grids) |
| WEB-33 | `bench evaluate` must mark, per model, the configurations on the Pareto front of peak VRAM and estimated time | The Pareto chart (section 1) draws data of the core (web concept candidate C13) | test | ✅ (2026-12-04; by IF-60) |
| WEB-34 | The repository must contain a beginner grid with the context lengths 4096, 8192 and 16384 | Beginner mode (web concept decision K3; its 3 repeats are given with `--repeats`); the other load settings of the grid are agreed when it is written | review | 🧪 (2026-12-06; `configs/beginner.json`: configs `ctx4k`, `ctx8k`, `ctx16k`, every other setting as in the defaults of `quick.json`, no model list; offline tests `BeginnerGridTest` in `tests/test_grids.py`; the settings are the owner's to review; not run live) |

**Interface**

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| WEB-40 | While the Overview or the Measure view of a run is open, the interface must request the run state every 3 s | Web concept decision, until roadmap task 12 measures the load of the browser; narrowed to these views on 2026-12-04, because the documents of the Evaluate view do not change while it is open (WEB-70, owner) | test | 🧪 (2026-12-03; offline tests `overview.test.tsx`, `measure.test.tsx`; live only on runs that were not active) |
| WEB-41 | While it polls, the interface must say that the page can be closed without affecting the run | The run does not depend on the browser | test | 🧪 (2026-12-03; offline tests `overview.test.tsx`, `measure.test.tsx`; an active run not seen live) |
| WEB-42 | The interface must take the defaults, choices and descriptions of the plan options from `bench commands --json` | No second copy of the options that could drift from the command line (CL-08) | test | ✅ (2026-12-06, F2; `plan.test.tsx`: option names, defaults, default rules and descriptions of `bench commands --json`, typed values; live 2026-12-06 against the real command line of the development machine: the dry-run plans of a sweep, an agent run and a sequence) |
| WEB-43 | Every text of the interface must come from the language files `en.json` and `hu.json`; a test must fail when a key is missing from one of them | Bilingual interface with English as default (section 1) | test | ✅ (2026-12-03; `web/frontend/src/i18n/i18n.test.ts`) |
| WEB-44 | When a document has a `schema_version` the interface does not know, the interface must show an error naming the document instead of the view | Unknown formats are detected, not misread (IF-23) | test | 🧪 (2026-12-03; offline test `overview.test.tsx`) |
| WEB-45 | The interface must make no request to a host other than its server; fonts and icons must be served by the server | Local use; no outside request during a measurement | test | ✅ (2026-12-07, F5; fonts and icons served locally; every end-to-end test fails on a request to another host, the main views opened once each, `e2e/views.spec.ts`) |
| WEB-46 | When `web/frontend/dist/` exists, the server must serve the built interface | Using the interface needs no Node.js (section 1) | test | ✅ (2026-12-03; `web/tests/test_server.py`, live 2026-12-03 against the real command line) |
| WEB-47 | For every state of a run and of a sequence ([architecture](architecture.md), section 5), the interface must offer only the actions the command line accepts in that state | The interface must not offer what the core refuses (roadmap step F); the table of states and actions is written in step F before the control views | test | ✅ (2026-12-06, F3; the actions of every state of architecture 11.9 row by row, offline tests `control.test.tsx`; F6 live 2026-12-07/08: the actions of a running, paused (request and machine), stopped, gone, aborted, done and closed sweep and of a sequence in both phases; "Resume with the new environment" offline only) |
| WEB-48 | When the reader has scrolled a log panel so that its last line is out of view, new lines must not change the part of the log the panel shows | The reader can read earlier lines while the run writes new ones (owner, 2026-12-04) | test | 🧪 (2026-12-04; offline test `measure.test.tsx`; the logs of the development machine are too short to scroll live) |
| WEB-49 | While the last line of a log panel is out of view and new lines have arrived, the panel must show their number with a control that scrolls to the last line | The reader sees that the log has gone on and can return to its end (owner, 2026-12-04) | test | 🧪 (2026-12-04; offline test `measure.test.tsx`; not seen live, as for WEB-48) |
| WEB-57 | While the last line of a log panel is in view, the panel must scroll to each new line | The newest progress of a run is in view without scrolling | test | 🧪 (2026-12-04; offline test `measure.test.tsx`; not seen live, as for WEB-48) |
| WEB-58 | When the run list of the Overview has more than 15 rows, the Overview must show at least 15 rows at a time, more in a high window (about 60 % of its height), and scroll the rest inside the run panel | A long run list does not push the page down (owner, 2026-12-04) | test, live | ✅ (2026-12-04, at most 15 rows: offline tests `overview.test.tsx` with 15 and 32 runs, live with the 32 runs of the development machine; 2026-12-06 amended after the owner's manual test on a 4K screen (owner): the height grows with the window, set in CSS; F6 live 2026-12-08 on a 4K screen: Measure, Evaluate (sweep and agent) and Models without needless inner scrolling) |
| WEB-59 | When a polled request gets no answer from the server, the interface must ask again at the poll interval (WEB-40), for at most 2 minutes after the first unanswered request | The interface recovers from a short server stop by itself, but does not ask without end (owner, 2026-12-04) | test | ✅ (2026-12-04; offline test `connection.test.tsx`; live 2026-12-04: server stopped and started again while the Overview was open; the notice appeared, the data stayed, and the page recovered without a reload, the run list included; the 2-minute limit offline only) |
| WEB-60 | When the server answers again after a loss, the interface must load the data of the open view again without a page reload, including the parts that are not polled | After a server restart the page is current again (owner, 2026-12-04) | test, live | ✅ (2026-12-04; offline test `connection.test.tsx`; live 2026-12-04: server stopped and started again while the Overview was open; the notice appeared, the data stayed, and the page recovered without a reload, the run list included) |
| WEB-61 | While the server does not answer, the interface must show one notice for the page instead of an error in each panel; the notice must name the time of the first unanswered request, state that runs go on without the server and name the command that starts it | The reader knows what happened and what to do; a run does not depend on the server (owner, 2026-12-04) | test, live | ✅ (2026-12-04; offline test `connection.test.tsx`; live 2026-12-04: server stopped and started again while the Overview was open; the notice appeared, the data stayed, and the page recovered without a reload, the run list included) |
| WEB-62 | When the interface has stopped asking after the 2 minutes of WEB-59, the notice must say so | The reader knows that the page will not recover by itself (owner, 2026-12-04) | test | 🧪 (2026-12-04; offline test `connection.test.tsx`) |
| WEB-63 | The notice of WEB-61 must offer a control that requests the data of the open view at once and starts a new period of asking (WEB-59) | The reader can reconnect after starting the server, without a page reload (owner, 2026-12-04) | test, live | ✅ (2026-12-04; offline test `connection.test.tsx`; F6 live 2026-12-08: the button after the server was started again, the running sweep shown again) |
| WEB-64 | When a run id in a request has a character other than a letter, a digit, `_` or `-`, starts with `-` or is longer than 64 characters, the server must refuse the request with status 422 before it runs the command line or reads a file | A run id is also the name of a folder under `state/runs`; the core accepts only these characters (`bench status --run`), and a leading `-` would be read as an option (review of the main session, 2026-12-04) | test | ✅ (2026-12-04; `web/tests/test_server.py` on every route with a run id, a trailing newline (`abc%0A`) included; the test fails with the earlier, looser pattern and with a check that lets a trailing newline through) |
| WEB-65 | The address of a run (`/runs/<id>`) must open the Measure view for an active run and for a sweep that `bench resume` accepts, the Evaluate view for every other run, and for a sequence the view of its current part | A finished run is read for its results, a running or resumable one for its progress (web concept section 7) | test | 🧪 (2026-12-04; offline tests `evaluate.test.tsx`; live 2026-12-04 on the runs of the development machine: a finished sweep, a sweep in state `unknown` and a finished agent run opened in the Evaluate view; an active, paused or resumable run and a sequence offline only) |
| WEB-66 | The Measure and Evaluate steps of the step bar of a run view must link the Measure and Evaluate views of the same run | Both views of a run stay reachable whichever one the run opened in | test | ✅ (2026-12-04; offline tests `evaluate.test.tsx`; live 2026-12-04: from the Evaluate view of agent run `20261126_211310` to its Measure view and back) |
| WEB-67 | The Evaluate view of a sweep must offer the input and output token counts of the ranking, start them from the values of `bench evaluate`, accept only positive whole numbers and pass them to `bench evaluate --in-tokens --out-tokens` | The ranking depends on how the model is used (long input or long output); the weighting is computed by the core, not by the page | test | ✅ (2026-12-04; offline tests `evaluate.test.tsx`; live 2026-12-04: sweep `20261126_083114` with 8000 + 200 tokens; the request carried both values and the estimated seconds changed) |
| WEB-68 | The Evaluate view of a sweep must show the recommendation of `bench evaluate` per model and context length, with its estimated seconds, its flags and the unflagged alternative | The recommendation is the result of a sweep | test | ✅ (2026-12-04; offline tests `evaluate.test.tsx`; live 2026-12-04 on sweep `20261126_083114`) |
| WEB-69 | The Evaluate view of a sweep must name the jobs that did not finish `ok`, with their model, configuration and status | The ranking leaves these jobs out; without the list a missing configuration would look as if it had not been planned | test | 🧪 (2026-12-04; offline tests `evaluate.test.tsx`; no sweep of the development machine has a job that did not finish `ok`) |
| WEB-70 | The Evaluate view must read its documents when it opens and again only when the user asks for it ("Refresh") | Its documents change only when the run changes; `bench evaluate` also writes its report on every call | test | 🧪 (2026-12-04; offline tests `evaluate.test.tsx`; live 2026-12-04: one request when the view opens; "Refresh" offline only) |
| WEB-71 | The server must call `bench evaluate` and `bench agent report` with `--no-write` | Both commands write their report file on every call without it, and the interface calls them on every view open and weighting change (owner decision, 2026-12-04; IF-59) | test | ✅ (2026-12-04; `web/tests/test_server.py` and `test_parity.py`: the fixtures answer only an argv with `--no-write`, and the option exists for both commands; the tests fail without it; live 2026-12-04: both routes answered on sweep `20261126_083114`, the earliest sweep `20261126_011344` and agent run `20261126_211310`, with `path` null and no file written in `report/`) |
| WEB-72 | The Evaluate view of a sweep must draw, for one model at a time, the estimated seconds of each configuration against its peak VRAM, with the point size by context length, and mark as the Pareto front the entries that `bench evaluate` marks with `pareto` | The Pareto chart of section 1; the front is computed by the core (WEB-33, IF-60), the page only draws it | test | ✅ (2026-12-04; offline tests `evaluate.test.tsx`: the front only from `pareto`, entries without an estimate or VRAM peak counted and not drawn, names escaped in the tooltip; live 2026-12-04 on sweep `20261126_083114`, light and dark theme, tooltip on hover) |
| WEB-73 | The detailed table of the Evaluate view of a sweep must mark the configurations on the Pareto front | The table is the text view of the chart: every value of the chart can be read without it | test | ✅ (2026-12-04; offline tests `evaluate.test.tsx`; live 2026-12-04 on sweep `20261126_083114`) |
| WEB-74 | When it serves a built interface, the server must name its build in a header of every API answer, and the name must change when `dist/index.html` changes | A page left open keeps the code it was loaded with; without the name it cannot tell that the server serves a newer build (manual test of the owner, 2026-12-04: a tab open since an earlier build showed the old views after a rebuild) | test | ✅ (2026-12-04; `web/tests/test_server.py`: the header on answers and errors of the API, not on the interface's own files, none without a build, a new value after a changed `index.html`; live 2026-12-04: with the server running, `dist/index.html` was changed by hand (a rebuild gives the same file when the code is the same); the header changed and the open Overview showed the notice within one poll; "Reload" loaded the page and the notice was gone) |
| WEB-75 | When an answer names another build than the first answer the page got, the interface must show a notice that offers a reload, and must not reload by itself | The user decides when to reload; a value typed into the page would be lost | test | ✅ (2026-12-04; offline test `connection.test.tsx`: the notice appears on another build and stays when the old one comes back, nothing without the header, the button reloads; the test fails when the notice does not stay; live 2026-12-04: with the server running, `dist/index.html` was changed by hand (a rebuild gives the same file when the code is the same); the header changed and the open Overview showed the notice within one poll; "Reload" loaded the page and the notice was gone) |
| WEB-76 | A test must fail when a component of the interface (`.tsx`, tests excepted) has a letter in its JSX text or in a text attribute (`aria-label`, `title`, `placeholder`, `alt`) that does not come from the language files; commands shown as code (`<code>`) are excepted | WEB-43 checks the language files only; hard-coded table headers slipped through (review of the main session, 2026-12-04) | test | ✅ (2026-12-04; `web/frontend/src/i18n/hardcoded.test.ts` on every component; it fails with a hard-coded table header and a hard-coded `title`; the units of the Pareto tooltip it found were moved into the language files) |
| WEB-77 | The Evaluate view of an agent run must show per model the pass rate of `bench agent report` with its 95 % Wilson interval as numbers and as a range on a 0 to 100 % track, the passed and all attempts, pass^k, the silent and infra failures, the median rounds and seconds, the longest reliable chain and the notes of the core | The headline numbers of an agent run (requirements section 1, agent views; FA-43) | test | ✅ (2026-12-04; offline tests `evaluate.test.tsx`; live 2026-12-04 on agent run `20261127_022416` (4 models, 800 attempts), light and dark theme) |
| WEB-78 | The Evaluate view of an agent run must show the failures per model and category of `bench agent report` as a heat table with the count in every cell, zero included, and the categories ordered by their number of failures | The failure category heatmap of requirements section 1; the count keeps the table readable without colour | test | ✅ (2026-12-04; offline tests `evaluate.test.tsx`; the colour steps are logarithmic, because one category of 149 failures made every other cell look the same on a linear scale; live 2026-12-04 on agent run `20261127_022416` (4 models, 800 attempts), light and dark theme) |
| WEB-79 | The Evaluate view of an agent run must list the failures of `bench agent report` with model, task and attempt, category and subcode, silent and rule, filtered by model and category, and a cell of the heat table must set both filters | The single failures behind a number | test | ✅ (2026-12-04; offline tests `evaluate.test.tsx`; the tests fail when the category filter or the heat steps are removed; live 2026-12-04 on agent run `20261127_022416` (4 models, 800 attempts), light and dark theme) |
| WEB-80 | When the address of the run would open the Evaluate view (WEB-65), the Measure view of a run must say that the run has finished and offer a button that opens its Evaluate view | The step bar link alone was not found in a manual test; a finished run is read for its results (owner, 2026-12-04) | test | ✅ (2026-12-04; offline test `measure.test.tsx`: the note and the link for a finished run, none for an active or paused one; the test fails without the note; live 2026-12-04: agent run `20261127_022416` and sweep `20261126_083114`, light and dark theme, English and Hungarian; the button opened the Evaluate view) |
| WEB-81 | When a run is not active and its state lists no finished job or attempt, the Measure view must say so instead of "Nothing finished yet" | Agent runs recorded before the run state had attempt lists (IF-28 to IF-31) showed "Nothing finished yet" for 800 finished attempts (owner, 2026-12-04) | test | ✅ (2026-12-04; offline test `measure.test.tsx`; the test fails with the old text; live 2026-12-04: agent run `20261127_022416` and sweep `20261126_083114`, light and dark theme, English and Hungarian) |
| WEB-82 | The attempt detail (`/runs/<id>/attempts/<task>-<n>?model=<key>`) must ask `bench agent show` with the model of the attempt and show its task and attempt, model, passed or failed, primary category with subcode, secondary categories, rounds and seconds | One attempt read for why it failed (requirements section 1, agent views; FA-47) | test | ✅ (2026-12-04; offline tests `attempt.test.tsx`; the test fails when the model is not passed; live 2026-12-04 on agent run `20261127_022416` (attempts `chain-4b-1` of `qwen3-8b` and `chain-3a-4` of `qwen3.5-9b-deepseek-v4-flash-mtp`), light and dark theme, English and Hungarian) |
| WEB-83 | The attempt detail must list every event of the trace in its order with its sequence number: predictions with round, stop reason, duration, calls and reasoning characters, tool calls with name and arguments or the unreadable text, results with ok or error kind and bytes, limits and the task start and end; the evidence event of the primary category and the events of the secondary findings must be marked in words, not by colour alone | The step view with the evidence of section 1; a colour alone is lost to a reader who cannot tell it apart | test | ✅ (2026-12-04; offline tests `attempt.test.tsx`; the test fails when the evidence mark or the mark of a secondary finding is removed; live 2026-12-04 on agent run `20261127_022416` (attempts `chain-4b-1` of `qwen3-8b` and `chain-3a-4` of `qwen3.5-9b-deepseek-v4-flash-mtp`), light and dark theme, English and Hungarian) |
| WEB-84 | The attempt detail must shorten a text longer than 280 characters (model text, tool result, prompt, answer) and offer a control that shows it in full | Reasoning texts of several thousand characters would push the steps apart | test | ✅ (2026-12-04; offline tests `attempt.test.tsx`; the test fails when the text is not shortened; live 2026-12-04 on agent run `20261127_022416` (attempts `chain-4b-1` of `qwen3-8b` and `chain-3a-4` of `qwen3.5-9b-deepseek-v4-flash-mtp`), light and dark theme, English and Hungarian) |
| WEB-85 | The attempt detail must show why the attempt got its category: status, category, level, rule with its step, secondary findings with rule and step, silent, flags, limits hit, tools called, every check with its result, and the prompt, offered tools and final answer of the task | The "why this category" panel of the visual reference, from what the command line gives | test | ✅ (2026-12-04; offline tests `attempt.test.tsx`; the test fails without the checks; live 2026-12-04 on agent run `20261127_022416` (attempts `chain-4b-1` of `qwen3-8b` and `chain-3a-4` of `qwen3.5-9b-deepseek-v4-flash-mtp`), light and dark theme, English and Hungarian) |
| WEB-86 | Every row of the failure list (WEB-79) must open its attempt detail; the detail must lead back to the same filtered list and, when opened from the list, offer the previous and next attempt of that list | Reviewing the failures one after the other (FA-37) | test | ✅ (2026-12-04; offline tests `attempt.test.tsx`: from the list to the detail, next, previous and back with the filter kept; the test fails when "next" is removed or the way back loses the filter; live 2026-12-04 on agent run `20261127_022416` (attempts `chain-4b-1` of `qwen3-8b` and `chain-3a-4` of `qwen3.5-9b-deepseek-v4-flash-mtp`), light and dark theme, English and Hungarian: ten failures of `qwen3-8b`, `incomplete_chain`) |
| WEB-87 | The attempt detail must mark every tool result as the reply to a call, name the step of its call when that call is not the step right before it, and highlight the call and its result together while the pointer or the keyboard focus is on one of them; call and result are paired by their call number, not by position | A call and its result belong together, but parallel calls and limits can come between them (60 of 1330 results of the development machine; owner idea, 2026-12-04) | test | ✅ (2026-12-04; offline tests `attempt.test.tsx`; the test fails when the step of the call is shown for every result or the highlight is removed; live 2026-12-04 on agent run `20261127_022416`: `timeout-1` of `qwen3-8b`, where a limit lies between call and result) |
| WEB-88 | The attempt detail must show the expected calls of the task with their argument matchers (equals, one of, any) and its forbidden tools, from `bench agent show` | What the model should have called, next to what it called (IF-61) | test | ✅ (2026-12-04; offline tests `attempt.test.tsx`; the test fails without the one-of matcher or the forbidden tools; live 2026-12-04 on agent run `20261127_022416`: `chain-3a-4` of `qwen3.5-9b-deepseek-v4-flash-mtp`, three expected calls) |
| WEB-89 | The attempt detail must show the description of the rule of the primary finding and of every secondary finding: in Hungarian from the texts of `bench rules` by rule id (WEB-117), and the core's English text for a rule that has no Hungarian text, while `bench rules` gives no answer, and on the English page | The rule id alone does not explain the category; the rules may still change, so a rule the interface does not know must still be explained (IF-62; agreed with the main session, 2026-12-04) | test | ✅ (2026-12-06; offline tests `attempt.test.tsx`: a numbered rule id, a rule without a Hungarian text, an empty Hungarian text, no answer of `bench rules`, the English page; live 2026-12-06 on attempt `chain-4b-1` of `qwen3-8b` in agent run `20261127_022416`: the Hungarian text from `bench rules`, the English text on the English page) |
| WEB-90 | On a window wider than 1100 px, each panel of the side column of the attempt detail must be only as high as its content, and the side column must stay in view while the steps scroll; when the side column is higher than the window, it must scroll by itself. Below 1100 px the panels stand in one column and scroll with the page | The steps are long; the reason of the category stays readable next to them (owner, 2026-12-04, after a manual check showed the "why" panel stretched to the height of the steps) | live | ✅ (2026-12-04; live on attempt `chain-3a-4` of `qwen3.5-9b-deepseek-v4-flash-mtp` in run `20261127_022416`: at 1400 × 900 the side column stayed 16 px below the top after scrolling 1000 px, its panels 615 and 393 px high and the column scrolling by itself; at 1000 × 800 one column, scrolling with the page; a layout rule of CSS, not covered by the offline tests, which run without layout) |
| WEB-91 | Withdrawn on 2026-12-06: the copy `rules.hu.json` was removed, the texts come from the core (WEB-117, IF-66). Before: a test must fail when a rule of the core's rule table (`RULES` in `bench/core/failures.py`) has no Hungarian text in `web/frontend/src/i18n/rules.hu.json`, when that file has a text for a rule the core no longer has, or when the `{n}` placeholder of a rule differs between them; the test reads the core's table from its source as data and does not import the core (WEB-02) | The Hungarian rule texts of WEB-89 are a copy that a rule change in the core would leave behind; the consumer checks the producer, so the CI job `web` points at the translation (request of the main session, 2026-12-04) | test | — (withdrawn 2026-12-06; the test `web/tests/test_rule_texts.py` was removed with the copy) |
| WEB-92 | The Machine view (`/machine`) must list every finding of `bench check` in the order of the core with the name of the check, its level in words (ok, warning, failure) and the core's text, and must say whether the machine is ready, with the thresholds the check used and the time of the check | The full machine state before a measurement (web concept H1); "Machine in short" names only the problems | test | ✅ (2026-12-05; offline tests `machine.test.tsx`; the test fails when the level is shown as the raw code; live 2026-12-05 on the development machine, light and dark theme, English and Hungarian: seven checks, ready and not ready) |
| WEB-93 | When the Machine view opens, it must run the check only when no run is active, and must offer a control that runs it again; while a run is active it must run no check, must disable the control and must say why | The check samples the GPU and would disturb a measurement (architecture section 11.1, decision 10; as "Machine in short") | test | 🧪 (2026-12-05; offline tests `machine.test.tsx`; the test fails when the view checks during an active run; live 2026-12-05 without an active run: one check on opening, again on request; the active-run case is verified offline only) |
| WEB-94 | The Machine view must offer the free VRAM in MiB and the GPU load in percent as thresholds of the check, start them from the values the last check used, accept only whole numbers (free VRAM at least 1, GPU load from 0 to 100) and pass them to the check as `--min-free-mib` and `--max-util`; it must say that the thresholds apply to this check only | The thresholds panel of the visual reference; the run gets its thresholds with the Plan step (step F), together with the re-check interval of a busy machine | test | ✅ (2026-12-05; offline tests `machine.test.tsx`; the test fails when the thresholds are not passed or the GPU load above 100 is accepted; live 2026-12-05 on the development machine, light and dark theme, English and Hungarian: free VRAM at least 9000 MiB turned the check to not ready) |
| WEB-95 | Withdrawn on 2026-12-06: replaced by WEB-118, since `bench check` gives the environment (IF-64). Before: the Machine view must show an environment panel with the GGUF runtime the check reports and must say that the command line does not give the other environment data (GPU, driver, LM Studio, SDK) yet | The environment panel of the visual reference keeps its place; its data needs a command of the core first | test | — (withdrawn 2026-12-06; its case lives on in WEB-118 as the answer of an older core) |
| WEB-96 | The Models view (`/models`) must list every model of `bench models list` with key, type, size in GB, parameter count, quantization, maximum context, vision, tool use, first seen and the new mark, and must show every further field of a model (an own tag) as a tag with its name | The registry as the core gives it (CR-20 to CR-23, web concept H2) | test | ✅ (2026-12-05; offline tests `models.test.tsx`; the test fails when a tag with the value false is shown; live 2026-12-05 on the development machine, light and dark theme, English and Hungarian: 91 models, an own tag) |
| WEB-97 | The Models view must offer the filters vision, tool use and new only, pass them to the core as `--where` and `--new` and keep them in the address; when no model matches or the registry is empty, it must show the core's message instead of the table | The selection by capability stays in the core (CR-24); a filtered list can be linked | test | 🧪 (2026-12-05; offline tests `models.test.tsx`; the test fails when `--where` or `--new` is not passed, the filter is not kept in the address or a refusal is shown as an error; live 2026-12-05: vision and new only (7 days, from `bench commands`); the core's message for no match and for an empty registry is verified offline only) |
| WEB-98 | The Models view must offer a search by part of the model key that narrows the shown rows only, and must say how many of the listed models are shown | 91 installed models on the development machine; the command line selects by whole fields only (`key=` in `--where`); a display filter, no selection logic (owner, 2026-12-05) | test | ✅ (2026-12-05; offline tests `models.test.tsx`; the test fails when the search is ignored; live 2026-12-05 on the development machine, light and dark theme, English and Hungarian: the search `qwen` showed 27 of the 37 models with vision) |
| WEB-99 | In the Machine and Models views, the Machine and Models steps of the step bar must link the Machine and Models views, and the machine panel of the Overview must link the Machine view | The two views stay reachable before step F brings the way through the plan | test | ✅ (2026-12-05; offline tests `machine.test.tsx`, `models.test.tsx`, `overview.test.tsx`; the test fails without the link of the step bar or of the Overview; live 2026-12-05 on the development machine, light and dark theme, English and Hungarian) |

**Export view (step E8)**

Agreed with the owner on 2026-12-06, after the Export wireframes of the web concept (WD-01) and `bench export`
(EX-01 to EX-21).

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| WEB-100 | When the Export view asks for an export, the server must run `bench export` with the chosen runs, format and options and with an output folder of its own (WEB-102), and must return the manifest of the command (EX-16) | The core writes the export; the server only offers its files ([architecture](architecture.md), section 12) | test | ✅ (2026-12-06; `web/tests/test_exports.py`; live 2026-12-06 against the real command line on the runs of the development machine: xlsx, csv, md and json) |
| WEB-101 | The route that starts an export must accept POST only | An export writes files; WEB-21 refuses an unsafe request from a foreign page, so another page cannot start one ([architecture](architecture.md), section 11.1, decision 11) | test | 🧪 (2026-12-06; `web/tests/test_exports.py`; the refusal of a foreign Origin is verified offline only) |
| WEB-102 | Every export started by the server must get a new folder below `report/web/` that no earlier export used | The folder the core chooses by default is named by the second; two exports within one second would write into one folder | test | ✅ (2026-12-06; `web/tests/test_exports.py`; live 2026-12-06 against the real command line on the runs of the development machine: four exports, four folders) |
| WEB-103 | When the download of an export is requested, the server must return its file when the export has one file, and one zip file with all its files when it has several | The CSV export is one file per table; the view offers one download ([architecture](architecture.md), section 12) | test | ✅ (2026-12-06; `web/tests/test_exports.py`; live 2026-12-06 against the real command line on the runs of the development machine: the xlsx file as it is, seven CSV files as one zip, read through the route; the download dialog of a browser was not observed) |
| WEB-104 | The server must refuse with status 404 the download of an export id that does not name a folder written by the server, and must return no file from outside that folder | The download must not become a way to read other files of the machine | test | 🧪 (2026-12-06; `web/tests/test_exports.py`; the test fails when an empty folder, a foreign id or a subfolder is served; verified offline only) |
| WEB-105 | The Export view must offer the formats of `bench export --list-formats`, and a format the core reports as not available must not be selectable | EX-18; the view does not judge availability itself | test | 🧪 (2026-12-06; `export.test.tsx`; live 2026-12-06 against the real command line on the runs of the development machine: the four formats; a format not available is verified offline only, XlsxWriter is installed) |
| WEB-106 | When the core reports a format as not available, the Export view must show the reason and the install command the core gives for it | The owner can make the format available without searching (EX-14) | test | 🧪 (2026-12-06; `export.test.tsx`; verified offline only, XlsxWriter is installed on the development machine) |
| WEB-107 | The Export view must offer the language choice only for a format the core marks as language-dependent, and must pass `--lang` only with such a format | EX-21: CSV and JSON are language-independent, and the command refuses `--lang` with them | test | ✅ (2026-12-06; `export.test.tsx`; the test fails when `--lang` is passed with csv; live 2026-12-06 against the real command line on the runs of the development machine: md in Hungarian, csv and json without a language choice) |
| WEB-108 | When the Export view is opened with a run in its address, that run must be chosen | The Evaluate view opens the export of its own run (WEB-116) | test | ✅ (2026-12-06; `export.test.tsx`; live 2026-12-06 against the real command line on the runs of the development machine: one and two runs in the address) |
| WEB-109 | While no run is chosen, the Export view must disable the export and say why | The step bar opens the view without a run (web concept, question X3) | test | 🧪 (2026-12-06; `export.test.tsx`; verified offline only) |
| WEB-110 | The Export view must let the user add a run of `bench runs` to the chosen runs and remove a chosen run | EX-01: one export may hold several runs | test | 🧪 (2026-12-06; `export.test.tsx`; live 2026-12-06 the list of runs only; adding and removing verified offline only) |
| WEB-111 | The Export view must show the command line of the chosen export, with a placeholder for the output folder the server sets | The interface does no more than the command line; the same export can be repeated in a terminal | test | ✅ (2026-12-06; `export.test.tsx`; live 2026-12-06 against the real command line on the runs of the development machine) |
| WEB-112 | While an export is running, the Export view must disable its export control | One click must start one export | test | 🧪 (2026-12-06; `export.test.tsx`; verified offline only: the exports of the live check took less than a second) |
| WEB-113 | After an export, the Export view must list the files of its manifest with table and size and must offer their download | EX-16; the owner sees what was written before opening it | test | ✅ (2026-12-06; `export.test.tsx`; live 2026-12-06 against the real command line on the runs of the development machine) |
| WEB-114 | When the manifest marks an export as partial, the Export view must say so and name each unfinished run with its state and its done and total counts | EX-20: a paused, stopped or interrupted run is exported, but its numbers are not final | test | ✅ (2026-12-06; `export.test.tsx`; live 2026-12-06 against the real command line on the runs of the development machine: run `20261126_011344` of unknown state) |
| WEB-115 | When the core refuses an export, the Export view must show the core's message unchanged and must download nothing | EX-19, EX-21: the core decides; the view repeats its reason | test | 🧪 (2026-12-06; `export.test.tsx`; verified offline only: no run was starting or running) |
| WEB-116 | The Evaluate view must link the Export view with its run, and the Export step of the step bar must link the Export view without a run | The two entries of the wireframes; an entry from the run list of the Overview is decided with WD-02 | test | 🧪 (2026-12-06; `export.test.tsx`; live 2026-12-06 the link of the Evaluate view; the step bar without a run verified offline only) |

**Rule texts from the core (2026-12-06)**

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| WEB-117 | The server must give the rule texts of `bench rules` (IF-66) through its own route, and the interface must keep no copy of the Hungarian rule texts | One source of the rule texts; a rule change in the core reaches the interface without a web change (replaces WEB-91) | test | ✅ (2026-12-06; `web/tests/test_server.py`, `attempt.test.tsx`; live 2026-12-06 on attempt `chain-4b-1` of `qwen3-8b` in agent run `20261127_022416`: the Hungarian text from `bench rules`, the English text on the English page) |

**Environment panel (2026-12-06)**

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| WEB-118 | After a check, the environment panel of the Machine view must show every field of the `environment` of `bench check` (IF-64) in the order GPU, total VRAM, driver, LM Studio, GGUF runtime, SDK, harness, operating system, Python, Node.js, a value the core gives as `null` as "unknown", and, for an answer without `environment`, the GGUF runtime of the findings with the note that the other data is missing | The environment of the wireframe and the visual reference; no value is guessed (IF-64); a server of an older checkout still shows what it has (replaces WEB-95) | test | ✅ (2026-12-06; offline tests `machine.test.tsx`: the ten fields in order, unknown values, the Hungarian page, no fields before a check, an answer without `environment`; live 2026-12-06 on the development machine, English and Hungarian, light and dark theme, 800 and 1400 px wide: ten fields, the LM Studio version unknown with its note) |

**Step F: control routes (2026-12-06)**

Written in step F0 before any code of step F; the states and actions are in [architecture](architecture.md), section
11.9. WEB-10 to WEB-12, WEB-42 and WEB-47 belong to step F as well.

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| WEB-119 | Every `bench pause`, `bench stop` and `bench resume` the server runs must carry `--source web` | The run state shows that the request came from the web (IF-14, WEB-30) | test | ✅ (2026-12-06, F1; offline tests `web/tests/test_control.py`; live 2026-12-06 by the owner from Chrome: sweep `20261206_184429` (validate grid, `llama-3.2-1b-instruct`) and agent run `20261206_190210` started from the Plan step: pause, stop and resume recorded with source web (`bench status`, `progress.log`); F6 live 2026-12-08: resume of a stopped, a gone and an aborted sweep, close with a reason, the sequence) |
| WEB-120 | The server must write the standard output and the standard error of every process it starts detached into files of their own below `web/.runtime/`, and must record for each run id the files of its starts | A run started from the web has no terminal; its messages stay readable after the server answered (architecture, section 11.3). The run id is known only after the start and a run can be started more than once (`resume`), so the files are named by the start (owner, 2026-12-06, step F1) | test | ✅ (2026-12-06, F1; offline tests `web/tests/test_control.py`; live 2026-12-06 by the owner from Chrome: sweep `20261206_184429` (validate grid, `llama-3.2-1b-instruct`) and agent run `20261206_190210` started from the Plan step: one output pair per start in `web/.runtime/starts/`, the index of each run in `web/.runtime/runs/`; F6 live 2026-12-08: the sequence `20261208_033632` paused, resumed, stopped in the agent phase and closed from the web) |

**Step F: Plan step (2026-12-06)**

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| WEB-121 | The Plan step must offer the kinds sweep, agent run and sequence | One start for each kind the command line can start (IF-34, web concept K14) | test | ✅ (2026-12-06, F2; `plan.test.tsx`; live 2026-12-06 against the real command line of the development machine: the dry-run plans of a sweep, an agent run and a sequence) |
| WEB-122 | For a sweep and a sequence, the Plan step must offer the grids of `bench grids`; a grid the core lists with a problem must not be selectable and must be shown with its problem | The interface reads no grid file itself (WEB-32) | test | ✅ (2026-12-06, F2; `plan.test.tsx`, a grid with a problem offline only; live 2026-12-06 against the real command line of the development machine: the dry-run plans of a sweep, an agent run and a sequence) |
| WEB-123 | For an agent run and a sequence, the Plan step must offer the task sets of `bench agent tasks` | The interface reads no task file itself (IF-32) | test | ✅ (2026-12-06, F2; `plan.test.tsx`; live 2026-12-06 against the real command line of the development machine: the dry-run plans of a sweep, an agent run and a sequence, with the m1 task set and two of its tasks) |
| WEB-124 | The Plan step must let the user choose models of `bench models list` and pass the chosen ones as `--models`. Where the core needs models, it must disable the start and say why while no model is chosen and no model filter (`--where`) is given: for an agent run, for the agent part of a sequence, and for a sweep or the sweep part of a sequence whose grid `bench grids` lists without a model list. For a sweep without chosen models it must say that the models of the grid are measured | A start without models would only be refused by the core; a sweep without `--models` measures the model list of its grid and is a valid start (owner, 2026-12-06, step F2) | test | ✅ (2026-12-06, F2; `plan.test.tsx`; live 2026-12-06 against the real command line of the development machine: the dry-run plans of a sweep, an agent run and a sequence, the beginner grid without a model list) |
| WEB-125 | Before it offers the start, the Plan step must show the plan of the `--dry-run` of the same command with the current options: the number of jobs of a sweep, the number of attempts of an agent run, both for a sequence | The user sees what will run before anything starts (IF-24, IF-39) | test | ✅ (2026-12-06, F2; `plan.test.tsx`; live 2026-12-06 against the real command line of the development machine: the dry-run plans of a sweep, an agent run and a sequence) |
| WEB-126 | When the `--dry-run` is refused, the Plan step must show the core's message unchanged and disable the start | Options the core cannot use are not started | test | ✅ (2026-12-06, F2; `plan.test.tsx`; live 2026-12-06: a model filter no model matches, refused by the core) |
| WEB-127 | While a run is active, the Plan step must disable the start and name the kind and id of the active run | One GPU run at a time (IF-13); the start would be refused | test | ✅ (2026-12-06, F2; offline tests `plan.test.tsx`; F6 live 2026-12-08: the Plan step while a run was active) |
| WEB-128 | When a new measurement is begun while a run is `stopped`, `aborted`, of unknown state or its process is gone, the interface must first list these runs with the actions of section 11.9 for their state and a control that goes on without them | Unfinished runs are not forgotten and never removed automatically (web concept section 8.3) | test | 🧪 (2026-12-06, F3; offline tests `control.test.tsx`; live 2026-12-06: the list with one run of unknown state of the development machine, no action sent) |
| WEB-129 | When the start is answered with a run id (WEB-11), the interface must open the Measure view of that run | The user follows the run that was started | test | ✅ (2026-12-06, F2; offline tests `plan.test.tsx`; live 2026-12-06 by the owner from Chrome: sweep `20261206_184429` (validate grid, `llama-3.2-1b-instruct`) and agent run `20261206_190210` started from the Plan step: each start opened the Measure view of its run) |
| WEB-130 | When the start is refused, the Plan step must show the core's message unchanged and keep the chosen options | The user can correct the options without entering them again | test | 🧪 (2026-12-06, F2; offline tests `plan.test.tsx`; not tried live: a real start refused, step F6) |
| WEB-150 | The Overview must offer a control that opens the Plan step | A new measurement starts from the page the user sees first (owner, 2026-12-06, step F2) | test | ✅ (2026-12-06, F2; `overview.test.tsx`; live 2026-12-06: "New measurement" opens `/plan`) |

**Step F: control of a run (2026-12-06)**

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| WEB-131 | For the state of a run or a sequence, the interface must offer every action that [architecture](architecture.md), section 11.9, lists for that state | Every control the command line has for a state is reachable from the web (completes WEB-47) | test | ✅ (2026-12-06, F3; every row of architecture 11.9, offline tests `control.test.tsx`, the two pauses told apart by `paused_by` of the core (IF-74); F6 live 2026-12-07/08 as for WEB-47; "Resume with the new environment" offline only) |
| WEB-132 | Before closing a run, stopping an agent run or stopping a sequence in its agent phase, the interface must ask for a confirmation that names the consequence | These actions cannot be undone: a closed run and a stopped agent run are never resumed (IF-22, section 5 of the architecture) | test | ✅ (2026-12-06, F3; offline tests `control.test.tsx`; the close confirmation shown and cancelled; live 2026-12-06 by the owner from Chrome: sweep `20261206_184429` (validate grid, `llama-3.2-1b-instruct`) and agent run `20261206_190210` started from the Plan step: the stop of the agent run confirmed; F6 live 2026-12-08: close with a reason (sweep `20261208_024517`, sequence `20261208_033632`), the stop of a sequence in its agent phase confirmed) |
| WEB-133 | While a pause or stop request of a run is pending, the interface must show the request, whether it takes effect after the job or now, its source and its time | The user sees what will happen and who asked (IF-14, web concept section 8.2) | test | ✅ (2026-12-06, F3; offline tests `control.test.tsx`; live 2026-12-06 by the owner from Chrome: sweep `20261206_184429` (validate grid, `llama-3.2-1b-instruct`) and agent run `20261206_190210` started from the Plan step: the pending pause and stop requests with source and time, cancelled from the web) |
| WEB-134 | While a control request of a run is being sent, the interface must disable every control of that run | One click must send one request | test | ✅ (2026-12-06, F3; offline tests `control.test.tsx`; F6 live 2026-12-08: the controls stayed disabled until the run reacted) |
| WEB-135 | When a control request is refused, the interface must show the core's message unchanged | The core decides what a state allows; the interface does not guess (architecture, section 11.5) | test | 🧪 (2026-12-06, F3; offline tests `control.test.tsx` with the refusal of the real command line recorded in `web/fixtures/`; F6 2026-12-08: a refusal in a second tab could not be produced live, the tab showed the new state at once) |
| WEB-136 | While a sweep or a sequence is paused because the machine is not ready, the interface must show the reason the core gives | The user knows why the run waits and what to change | test | ✅ (2026-12-07, F6 block A; offline tests `control.test.tsx`; live by the owner from Chrome, sweeps `20261207_214533` and `20261207_220011` (beginner grid, `llama-3.2-1b-instruct`, the second also `llama-3.2-3b-instruct`): a model loaded in LM Studio during the run paused it before the next job with the core's reason, and it went on by itself after the model was unloaded) |
| WEB-137 | The control "resume from job N" must accept only a whole number from 1 to the number of jobs of the run's plan | `bench resume --from` takes a job number; other values would only be refused | test | ✅ (2026-12-06, F3; offline tests `control.test.tsx`; F6 live 2026-12-08: resume from job 2 of sweep `20261208_014343`, again from job N on a finished sweep, redo failed on `20261208_024517`) |
| WEB-138 | The Models view must offer a control that runs `bench models refresh` and then shows the list again | Newly installed models reach the registry without the command line (web concept, H2) | test | ✅ (2026-12-06, F3; offline tests `control.test.tsx`; F6 live 2026-12-08: refresh of a registry of 98 models) |

**Step F: beginner mode (2026-12-06)**

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| WEB-139 | While the browser has no stored mode, the interface must ask for the mode before the first view, with Beginner preselected | The first start decides how much the user sees (web concept section 2; wireframe of concept v2.1, section 6.5) | test | ✅ (2026-12-07, F4; offline tests `beginner.test.tsx`; tried in the browser with the worktree server on the main data: the question before the first view, Beginner preselected) |
| WEB-140 | The interface must store the chosen mode in the browser and must not ask again while it is stored | The question comes once; the header switch changes the mode later (K11) | test | ✅ (2026-12-07, F4; offline tests `beginner.test.tsx`; tried in the browser: the choice stored, no second question) |
| WEB-141 | In beginner mode, the machine, the models and the start must be on one page | Steps 1 to 3 are one page for the beginner (web concept section 6, K1) | test | ✅ (2026-12-07, F4; offline tests `beginner.test.tsx`; tried in the browser with the main data) |
| WEB-142 | In beginner mode, the start page must show every finding of `bench check` that is not ok with the core's message, and must disable the start while the check is not ready | The beginner sees what to fix before a run that would wait or be refused | test | ✅ (2026-12-07, F6 block A; offline tests `beginner.test.tsx`; live by the owner from Chrome: a large model loaded in LM Studio made the machine not ready, the start disabled; ready again after the unload and a new check) |
| WEB-143 | In beginner mode, the start page must offer the models of `bench models list` to tick, all ticked at first | The beginner decides only which models to measure | test | ✅ (2026-12-07, F4; offline tests `beginner.test.tsx`; tried in the browser: every model of the registry ticked) |
| WEB-144 | The beginner start must run a sweep with the beginner grid `configs/beginner.json` and 3 repeats on the ticked models, and no agent run | The first round of the beginner measures speed only (web concept K3, K14; WEB-34) | test | ✅ (2026-12-07, F6 block A; offline tests `beginner.test.tsx`; live by the owner from Chrome: sweeps `20261207_214533` and `20261207_220011` (beginner grid, `llama-3.2-1b-instruct`, the second also `llama-3.2-3b-instruct`)) |
| WEB-145 | In beginner mode, the Measure view must show the percentage of the run, the beginner text of its state and the beginner actions of [architecture](architecture.md), section 11.9, and no job list or log | The beginner sees no jobs or parameters (web concept section 2, K2) | test | ✅ (2026-12-07, F6 block A; offline tests `beginner.test.tsx`; live by the owner from Chrome, sweeps `20261207_214533` and `20261207_220011` (beginner grid, `llama-3.2-1b-instruct`, the second also `llama-3.2-3b-instruct`): running with its percentage, paused by a request and resumed, waiting for the machine; a stopped beginner sweep not seen) |
| WEB-146 | In beginner mode, a finished sweep must show one card per model with the recommendation of `bench evaluate`: configuration, context length and estimated seconds | The result of the beginner is one answer per model (web concept K3) | test | ✅ (2026-12-07, F6 block A; offline tests `beginner.test.tsx`; live by the owner from Chrome with sweeps `20261207_214533` and `20261207_220011` (beginner grid, `llama-3.2-1b-instruct`, the second also `llama-3.2-3b-instruct`)) |
| WEB-147 | The result card page must offer a control that switches to advanced mode and opens the Evaluate view of the same run | The beginner can see the full evaluation (web concept section 7) | test | ✅ (2026-12-07, F4; offline tests `beginner.test.tsx`; tried in the browser with sweep `20261206_184429`) |
| WEB-151 | With every recommendation of a result card, the interface must list the `setup` rows of `bench evaluate` in the order of the core, each with the name of the row in the load panel of LM Studio and its value; on the Hungarian page also the `label_hu` description, and for a row without a name its key with a note that the documentation names none | The beginner sets the model up in LM Studio without reading grid files; the texts come from the core only (IF-67 to IF-71, web concept K1) | test | 🧪 (2026-12-07, F4; offline tests `beginner.test.tsx`; tried in the browser with sweep `20261206_184429`; the names are those of LM Studio 1.2.0, not rechecked for 1.2.4: roadmap item "LM Studio setting names (1.2.4)") |
| WEB-152 | In beginner mode, while a run is active, the start page must open the Measure view of that run instead | The beginner's way is start, measure, result (web concept section 7); with a run active there is nothing to start (owner, 2026-12-07, step F6) | test | ✅ (2026-12-07, F6 block A; offline tests `beginner.test.tsx`; live by the owner from Chrome: Home during a beginner sweep opened its Measure view) |
| WEB-153 | Before a beginner start, the interface must list only the unfinished sweeps that are not part of a sequence, with the beginner's actions, and must give the number of the other unfinished runs with a control that opens the Overview in advanced mode | The beginner can act only on own sweeps; agent runs, sequences and runs of unknown state are not the beginner's (owner, 2026-12-07, step F6) | test | ✅ (2026-12-07, F6 block A; offline tests `beginner.test.tsx`; live by the owner from Chrome: the two unfinished runs of other kinds shown as a count) |
| WEB-154 | After a control request of a run is accepted, the interface must keep every control of that run disabled until the state, the pending request, the pause cause or the reason of the run changes, for at most 20 s, and must then enable them with a note that the run did not react | One accepted request is not sent twice while the run has not taken it up yet; a run that never reacts does not lock the controls (owner, 2026-12-07, step F6: a resume looked ignored for a few seconds) | test | ✅ (2026-12-07, F6; offline tests `control.test.tsx`; F6 live 2026-12-08: pause and resume of a sweep and a sequence) |
| WEB-155 | While the run has not reacted to an accepted request, the interface must mark the control that sent it with an hourglass, still where the browser asks for reduced motion, and in advanced mode must also say so in a line | The user sees which request waits; the beginner sees the icon only (owner, 2026-12-07) | test | ✅ (2026-12-07, F6; offline tests `control.test.tsx`; F6 live 2026-12-08: the hourglass on Resume; on Pause the run reacted too fast to see it) |
| WEB-156 | When a page is opened or the mode is switched, a page the beginner start covers (Plan, Machine, Models, Export) must open the beginner start in beginner mode, the Evaluate view of a finished sweep that is not part of a sequence must open its result cards in beginner mode, and the result cards must open the Evaluate view in advanced mode | The mode switch leads to the page of the same run in the other mode (owner, 2026-12-07, step F6: switching back to Beginner on the Evaluate view changed nothing) | test | 🧪 (2026-12-07, F6; offline tests `beginner.test.tsx`, the table row by row; not tried live yet) |
| WEB-157 | The interface must offer "Redo failed jobs" for a sweep only when its status names a failed job, and must offer it when the number is not known | A redo with no failed job does nothing and looks like a fault (owner, 2026-12-08, step F6: the button was active on a run without a failed job) | test | ✅ (2026-12-08, F6; offline tests `control.test.tsx`, end-to-end rows `states.spec.ts`; F6 live 2026-12-08: no "Redo failed jobs" on sweep `20261208_022947` without a failed job) |
| WEB-158 | The server must write no line per request to its console unless asked to (`--access-log`), and no colour codes | A console write blocks while text is selected in a Windows console, so a click into the server's window stopped every view while the run went on; Windows PowerShell 5.1 shows colour codes as text (owner, 2026-12-08, step F6) | test | ✅ (2026-12-08, F6; offline test `test_server.py`; F6 live 2026-12-08: no line per request and no colour codes; the views kept updating while text was selected in the server window) |
| WEB-160 | The sequence stripe of a run that is part of a sequence must show the reason the core gives for the sequence, such as the reason it was closed with | A sequence closed with a reason showed it nowhere; a single run shows its own (owner, 2026-12-08, step F6) | test | ✅ (2026-12-08, F6; offline test `measure.test.tsx`; F6 live 2026-12-08: the reason of sequence `20261208_033632`) |
| WEB-161 | When the user opens `start_web.cmd` in the root of a clone, the web interface must open in the default browser without any other step than answering the install question | A fresh clone needs several manual steps before the interface opens (owner, 2026-12-09) | live | ✅ (2026-12-09; offline tests `web/tests/test_launcher.py`; live 2026-12-10: a fresh clone on the development machine) |
| WEB-162 | Before it installs or starts anything, the launcher must check Python, Node.js 24 or newer and the `lms` of LM Studio, must install none of them, and when one is missing must name it with where to get it and stop | Prerequisites are the user's to install (project rule); a missing one must not end in a traceback | test | 🧪 (2026-12-09; offline tests `web/tests/test_launcher.py`; live 2026-12-10 only with every prerequisite present; a missing one not tried live) |
| WEB-163 | When something has to be installed, the launcher must list each missing or differing install and ask before it, with install as the default answer, unless `--yes` is given | The user decides what goes onto the machine; the usual answer is one key (owner, 2026-12-12) | test | 🧪 (2026-12-09, amended 2026-12-12; offline tests `web/tests/test_launcher.py`; the list and the question tried live 2026-12-10 with the earlier default; the default yes not tried live) |
| WEB-164 | The launcher must install only the pinned packages (`web/server/requirements.txt` into `web\.venv`, `npm ci --ignore-scripts` in `harness` and `web/frontend`), into the project folder only | No dependency update and nothing system-wide (project rule) | test | ✅ (2026-12-09; offline tests `web/tests/test_launcher.py`; live 2026-12-10: a fresh clone on the development machine) |
| WEB-165 | The launcher must install again only when a pinned file changed since its last install, and must keep its record of that inside a folder git ignores | A second start installs nothing; a clone stays clean in `git status` | test | 🧪 (2026-12-09; offline tests `web/tests/test_launcher.py`; not tried live: a second start of a fresh clone) |
| WEB-171 | When an install made without the launcher matches its pinned file (`web\.venv` against `web/server/requirements.txt`, `node_modules` against `package-lock.json` through npm's own record), the launcher must record it as installed and must not install it again | Packages installed by hand before the launcher existed were installed a second time (owner, 2026-12-12) | test | 🧪 (2026-12-12; offline tests `web/tests/test_launcher.py`; the comparison run against the installs of the development machine, all three matched) |
| WEB-172 | The server must send each file of the built interface, `index.html` included, with a content type from a fixed table of its own (HTML, JavaScript, CSS, JSON, SVG, WebAssembly, fonts), not from the settings of the machine | Python's `mimetypes` reads the Windows registry; on a machine whose registry gives `text/plain` for `.js` the browser refused the module script and showed a white page (owner, 2026-12-12, another Windows machine) | test | 🧪 (2026-12-12; offline test `web/tests/test_server.py` with every type of `mimetypes` forced to `text/plain`; not tried live on the affected machine) |
| WEB-166 | The launcher must build the interface when `web/frontend/dist/index.html` is missing or older than a source of the interface | A clone has no build (`dist` is ignored); a stale build would show old views | test | ✅ (2026-12-09; offline tests `web/tests/test_launcher.py`; live 2026-12-10: a fresh clone on the development machine) |
| WEB-167 | When port 8770 already answers as this server, the launcher must only open the browser; when another program uses the port, it must name the problem and stop | A second start must not start a second server; another program must not get the requests | test | 🧪 (2026-12-09; offline tests `web/tests/test_launcher.py`; not tried live) |
| WEB-168 | The launcher must start the server on 127.0.0.1:8770 and open the browser only after the server answers | The browser would show an error page before the server is up; the server listens on 127.0.0.1 only (IF-03) | test | ✅ (2026-12-09; offline tests `web/tests/test_launcher.py`; live 2026-12-10: a fresh clone on the development machine) |
| WEB-169 | When the server is up, the launcher must say that closing its window stops the server and that the window must stay open during a measurement | A run started from the web may stop with the server's window (roadmap "Not tried live (web control)") | test | 🧪 (2026-12-09; offline tests `web/tests/test_launcher.py`; not tried live) |
| WEB-170 | Every message of the launcher must exist in English and Hungarian, chosen by `--lang en\|hu`, English by default | The project is bilingual (project rule) | test | 🧪 (2026-12-09; offline tests `web/tests/test_launcher.py`; not tried live) |

**Step F: end-to-end tests (2026-12-06)**

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| WEB-148 | An end-to-end test must open the interface in a browser with the server and the fake command line for every state of [architecture](architecture.md), section 11.9, and must fail when the offered actions differ from the table | The table is checked as the user sees it (roadmap step F, WEB-47, WEB-52) | test | ✅ (2026-12-07, F5; `e2e/states.spec.ts`, every row of architecture 11.9 in advanced mode and the beginner column, in the pinned Chromium and the installed Chrome; shown to fail when one row of each table was changed on purpose) |
| WEB-149 | The end-to-end tests must fail when the page makes a request to a host other than its server | WEB-45 checked in a browser, not only by review | test | ✅ (2026-12-07, F5; `e2e/hosts.ts` in every test; `e2e/views.spec.ts` shows that a request to another host is seen and aborted) |

**Open for step F, not yet requirements (2026-12-06, updated 2026-12-07):** the setup instructions of the beginner
result card come from the core since 2026-12-06 (IF-67 to IF-71) and are shown since step F4 (WEB-151). The estimated
run time before the start stays open (C5). The option descriptions of `bench commands --json` are English only; the
Plan step shows them in English on the Hungarian page as well (step F2), Hungarian ones would be a request to the core.
The end-to-end tool (architecture, section 11.8: Playwright) is a new pinned dependency installed by the owner.

**Dependencies and tests**

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| WEB-50 | Every web dependency must be pinned to one exact version in `web/server/requirements.txt` or in `web/frontend/package.json` with its lock file | Dependencies are installed by the owner with pinned versions | review | ✅ (2026-12-03; `web/server/requirements.txt` (17 packages, `pip freeze` equal), `web/frontend/package-lock.json`) |
| WEB-51 | ECharts may move to a new major version only when the pinned `echarts-for-react` declares support for that version in its peer dependency range | `echarts-for-react` follows ECharts major versions with a delay ([architecture](architecture.md), section 11.1, decision 5) | review | ✅ (2026-12-03; `echarts` 6.1.0 with `echarts-for-react` 3.1.0 (peer range up to ^6)) |
| WEB-52 | The server tests and the end-to-end tests must run against a fake command line that answers from recorded documents, without GPU and LM Studio | The web tests can run during development and in CI (CI-07) | test | ✅ (2026-12-07, F5; server tests with `web/tests/fake_bench.py`; the end-to-end tests run against the same fake with a working copy of `web/fixtures/`) |
| WEB-53 | The recorded documents of WEB-52 must be produced by a script that runs the real command line on prepared state files | The answers of the fake cannot drift from the real `--json` output unnoticed | test | ✅ (2026-12-06; `web/tests/record_fixtures.py` records ten fixtures from the real command line on `web/fixtures/prepared/`, six are hand-written with their reasons; `web/tests/test_fixtures.py` fails on a recorded fixture that differs, on an unclassified fixture and on a machine path in the prepared state; [testing](testing.md), chapter 4) |

**Interface coverage** (for every graphical interface: the web interface now, the secondary panel of roadmap step L later)

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| WEB-54 | The route table of a graphical interface must name, for every route, the command line options the route passes | The coverage of WEB-55 can be computed per option, not only per command | test | ✅ (2026-12-03; `web/server/routes.py`, `web/tests/test_parity.py`) |
| WEB-55 | A script must generate `docs/interface_coverage.md` from `bench commands --json` and the route tables: for every command and option and for every graphical interface, whether it is used (with the route), not used yet, or deliberately not used (with the reason) | When an interface is extended, what the command line offers and what each interface leaves out can be read in one place | test | ✅ (2026-12-04; `python -m web.coverage` writes `docs/interface_coverage.md` and its Hungarian pair; `web/tests/test_coverage.py` fails while they are out of date) |
| WEB-56 | A test must fail when a command or option of `bench commands --json` is not classified for a graphical interface as used, not used yet or deliberately not used | Every new command line feature gets a conscious decision for every interface | test | ✅ (2026-12-04; `web/tests/test_coverage.py`: a new option, a new command and a classification of a removed option each fail) |

**Verification plan:** offline tests per ID, each naming its IDs; after step F a live check with one small model:
start, pause, stop and resume from the web, the source `web` in `bench status`, a restart of the server during a run
(WEB-10, WEB-11, WEB-30).

**Open, not yet requirements:** an
estimated run time before the start (C5), the measured time of the beginner grid included (K3); the flag "dashboard
was open" and the browser load (section 1, roadmap task 12); running the web tests in the CI workflow. The export
format was decided on 2026-12-05 (section 13). For the Export view (owner, 2026-12-06): an export with
`--with-events` may need longer than the time limit of its route (300 s); `report/web/` grows with every export from
the web and has no cleanup rule yet (both roadmap open items).

**Deviations from the visual reference, to be revisited (step E4, 2026-12-03):**

- The sweep Measure view shows the jobs with their status in one table and decode speed and VRAM of the last six jobs
  in a second one, because `bench status --jobs` gives only the status of each job and the metrics come only in
  `last_results`. Matching the reference's single table needs a small core change: the metrics in the job list of
  `--jobs`.
- The phases of the current job are shown as the core's phase text with the elapsed time, not as the reference's chain
  of steps; the chain needs phase codes from the core.
- The log panel keeps the last 200 lines in a scrolling box; the number and the box are checked live and may change.
- "Machine in short" on the Overview lists the failed and warning checks with the core's own text below the counts;
  the reference shows the counts only. Decided by the owner on 2026-12-04, after a check next to a running game showed
  "2 failed" without naming them; the full list stays in the Machine view (step E7).
- The Pareto chart of the sweep Evaluate view (step E5b, 2026-12-04) shows one model at a time, chosen in a list: the
  front belongs to one model (IF-60), and a scatter chart can tell at most three colours apart reliably. The dark-theme
  steps of `--chart-1` and `--chart-2` were changed (`#6fa8d6` to `#4a8fcf`, `#e09a5a` to `#cf7f3a`), because the
  earlier pair failed the lightness and chroma checks of the palette validator on the dark surface.
- The attempt detail (step E6, 2026-12-04) shows the expected calls and the tools called in two lists, not as one
  aligned "expected / actual" sequence: pairing them is a judgement of the core (FA-04), which `bench agent show` does
  not give per call. The rule descriptions and expected calls come from the core since IF-61 and IF-62 (WEB-88,
  WEB-89). Its rounds are numbered from 0, as in the trace and in `bench agent show`; the reference counts from 1.
- The Machine view (step E7, 2026-12-05) shows the core's English text of each check on the Hungarian page as well;
  since 2026-12-06 the environment panel shows every field of IF-64 (WEB-118). The Models view (step E7) has no selection and no
  viewpoint columns (they come with the Plan step, step F), does not show where a capability comes from (LM Studio or
  an own tag; the core merges them), nor the date of the registry snapshot: both need a core change.

## 13. Using the results: export, run annotations, model overview and advisor (planned)

Agreed with the owner on 2026-12-05. Covers the export of roadmap step E and task 11, the run annotations (task 32),
the model overview (task 29) and the advisor (task 33). Order: the core and the command line first, then the web
views after their wireframes (WD-01) and the core interface are agreed. State on 2026-12-05 (fact): there is no export
command; `bench evaluate` and `bench agent report` write a Markdown and a JSON report per call; runs cannot be marked,
labelled or excluded; there is no view over several runs; only `infra_error` attempts are left out of model scores
(failure taxonomy).

**Decisions**

| # | Topic | Decision | Reason |
|---|---|---|---|
| 1 | One export data model | The core builds named tables with column metadata (name, type, unit, short English description); one writer per format draws from it | One source for every format, the column glossary, the model overview and later the MCP server (task 28) |
| 2 | Formats of step E | `xlsx`, `csv`, `md` and `json`. Later: an LM Studio preset file of the recommended settings (after checking which file LM Studio imports), DOT with the transition graph (task 17), OpenTelemetry spans (FA-14); Parquet or DuckDB are reconsidered with task 27. A printable style of the web views instead of an own HTML or PDF report | The four cover spreadsheet users, tools, sharing and the interfaces; the others wait for their feature or a need |
| 3 | Library for `xlsx` | XlsxWriter, an optional dependency, pinned and installed by the owner; `openpyxl` only if a workbook ever has to be read back | Write only: native charts, Excel tables and conditional formatting; the other formats need no dependency |
| 4 | Statistics in the workbook | Written as values computed by the core, never as Excel formulas | One source of truth for every number |
| 5 | Exclusion of results | An annotation next to the results, never a deletion or change of result files; reversible, with a reason | The effect of an exclusion can always be checked against all data |
| 6 | Exclusion and selection | An exclusion is a stored judgement on data validity and applies everywhere; a selection is a criterion of one question (capability, VRAM, context) and is not stored | Mixing the two hides why a run is missing |
| 7 | Input of the advisor | First one predefined task profile chosen from a list; several profiles at once later; a free-text description last, and then only as a proposed profile the user confirms | The base works without a language model; the logic stays deterministic in the core |
| 8 | Task profiles | A versioned configuration file in the repository, like `configs/sampling.json` | Profiles and their weights are visible and can be reviewed |
| 9 | Candidate models of the advisor | The installed models by default; all models ever measured on request; a subset named by the user | A model that is no longer on disk is no useful answer by default |

**Export**

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| EX-01 | `bench export` must write the tables of the given runs (one or more run ids) in the format chosen with `--format` (`xlsx`, `csv`, `md`, `json`) | One command for every format; several runs in one file for comparisons (task 27) | test | 🟡 (all four formats (2026-12-06); the xlsx not yet seen in Excel) |
| EX-02 | Every row of every raw table must carry the run id, the run kind and the model key | Rows of several runs stay apart in one file | test | ✅ (2026-12-06; offline test and an export of real runs) |
| EX-03 | The load and sampling settings of a sweep job must appear as one column per setting, named after the setting and taken from the result rows, not from a fixed list | A new setting (speculative decoding, task 24) appears without a code change | test | ✅ (2026-12-06; offline test and an export of real runs) |
| EX-04 | Every export must name its export schema version | Readers detect a changed format (as `schema_version`, IF-23) | test | ✅ (2026-12-06; offline test) |
| EX-05 | A test must fail when a column of an export table has no description in the column metadata | The glossary of the workbook and the interfaces stays complete | test | ✅ (2026-12-06; offline test (both languages)) |
| EX-06 | The `xlsx` workbook must have an About sheet with the run ids, the export date, the tool and schema versions, the taxonomy version, the task set hash, the environment data of the runs, the options of the export, the column glossary and the rule descriptions | A workbook can be understood and traced back on its own | test | ✅ (2026-12-06; offline test (zip structure); the workbook is not yet seen in Excel) |
| EX-07 | The `xlsx` workbook must have a Summary sheet with one row per model and run: for a sweep the recommended configuration with its estimated seconds and peak VRAM, for an agent run the pass rate with its 95 % Wilson interval, the silent failures and the most frequent category, and the text conclusions of the core | The answer for a reader who does not want the raw data | test | 🟡 (Summary sheet with conclusions and the table (2026-12-06); not yet seen in Excel) |
| EX-08 | Every raw table of the `xlsx` workbook must be on its own sheet as an Excel table with a filter and a frozen header, with numbers stored as numeric cells | Own filters and pivots; numbers are not misread under a Hungarian locale | test | ✅ (2026-12-06; offline test; not yet seen in Excel) |
| EX-09 | The `xlsx` workbook must have a Charts sheet with native charts over the raw tables: estimated seconds against peak VRAM per model, pass rate with its interval per model, failures per category per model, and a model by category table with a colour scale | Charts stay live when the reader filters or edits | test | 🧪 (2026-12-06; three native charts and a colour-scaled table written and checked in the file structure; not yet seen in Excel) |
| EX-10 | When a text of a result (answer, tool result, prompt) is longer than 1000 characters, the export must shorten it and mark it as shortened; the events of a trace must be exported only with `--with-events` | An Excel cell holds at most 32 767 characters; traces would make the workbook unusable | test | ✅ (2026-12-06; offline test) |
| EX-11 | The headers of the raw tables must be the English column identifiers in every language; the About and Summary sheets and the `md` summary must follow `--lang` (`en`, `hu`) | Identifiers stay machine-readable; the readable parts follow the reader | test | 🟡 (md, json and the xlsx sheets (2026-12-06); not yet seen in Excel) |
| EX-12 | The `csv` format must write one UTF-8 file with a byte order mark per table, with a decimal point | For tools (pandas, R, other spreadsheet programs); the workbook is the format for Excel users | test | ✅ (2026-12-06; offline test and an export of real runs) |
| EX-13 | The `md` format must write a summary with the tables of the Summary sheet and the conclusions of the core, without charts | A shareable text for issues, READMEs and messages | test | ✅ (2026-12-06; offline test and an export of real runs) |
| EX-14 | When XlsxWriter is not installed, `bench export --format xlsx` must stop with the command that installs the pinned version, and the other formats must work without it | The dependency is optional and installed by the owner | test | 🟡 (2026-12-06; offline test) |
| EX-15 | Every raw row of an excluded run or run and model must carry the exclusion and its reason, and the About sheet must list the exclusions | The reader sees what the overview leaves out (RA-03) | test | 🟡 (the columns exist and are empty until exclusions exist (RA)) |
| EX-16 | With `--json`, `bench export` must print a manifest with the export schema version, the format and, per written file, its path, its table and its size in bytes | The web interface offers the written files for download without searching the folder | test | ✅ (2026-12-06; offline test) |
| EX-17 | `bench export` must write into the folder given with `--out`, and without `--out` into a new folder under `report/` named after the time of the export | The web interface chooses the place; on the command line no option is needed | test | ✅ (2026-12-06; offline test) |
| EX-18 | `bench export --list-formats` must list every format with whether it is available and, when it is not, the reason and the command that installs the missing dependency | An interface disables an unavailable format before the user chooses it (EX-14) | test | ✅ (2026-12-06; offline test; xlsx is listed as not available) |
| EX-19 | When the state of a given run is `starting` or `running`, `bench export` must refuse it with exit code 2 and the message "run <id> is running; export it when it has finished or after pausing it"; a paused run is exported (EX-20), although it still holds the lock `state/active.json` | The last result row may be half written and the evaluation is not final; no extra load during a measurement. A paused run writes nothing, so its rows are complete | test | 🧪 (2026-12-06; offline test with a mocked running process; not tried against a live run) |
| EX-20 | When a given run has not finished (paused, stopped or aborted), the export must name its state and its finished and planned jobs or attempts in the manifest and on the About sheet, and must start the Summary sheet and the `md` summary with a line that marks the results as partial | A partial result must not be read as a finished one; a part of a sequence follows the state of that part | test | 🟡 (manifest, md line, About and Summary sheets (2026-12-06); not yet seen in Excel) |
| EX-21 | `bench export` must accept `--lang` only with the formats `xlsx` and `md`, and must refuse it with exit code 2 for `csv` and `json` | `csv` and `json` are language-neutral data (English identifiers, codes, English column descriptions); a language option without effect would mislead | test | ✅ (2026-12-06; offline test) |

**Run annotations** (task 32; the planning note on marking runs, extended by exclusions)

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| RA-01 | The command line must pin and unpin a run by its id, and `bench runs` must show a `pinned` field in every row | Runs that are looked up often are found quickly, in every interface | test | ⚪ |
| RA-02 | The command line must set, change and remove a label (free text, at most 80 characters) of a run, and `bench runs` must show it | Answers "which run was that?" | test | ⚪ |
| RA-03 | The command line must exclude a run, or one model of a run, with a reason category (`gpu_contention`, `wrong_settings`, `aborted_manually`, `other`) and a free-text reason, both required, and must record the date | A result disturbed by an outside cause must not count, and why must be readable | test | ⚪ |
| RA-04 | The command line must remove an exclusion, and the annotations must keep every exclusion and removal with its date | An exclusion is reversible and its history is traceable | test | ⚪ |
| RA-05 | No annotation command may change a file under `results/` | Decision 5: the raw data stays complete | test | ⚪ |
| RA-06 | When an annotation command gets a run id that `bench runs` does not list, it must refuse it with an error | No annotation of a run that does not exist | test | ⚪ |
| RA-07 | `bench runs` must filter by pinned, by excluded and by a part of the label | The filters of the run list come from the core | test | ⚪ |
| RA-08 | The core must flag, without excluding, a run or run and model whose environment, task set hash, sampling profile or harness version differs from the other runs of the same model and kind | Results that may not be comparable are shown; only the owner excludes | test | ⚪ |
| RA-09 | Every row of `bench runs --json` must carry `pinned`, the label, every exclusion in force with its category, text, date and scope, and the flags of RA-08 with the fields that differ | The interfaces show the annotations as the core holds them | test | ⚪ |

**Model overview** (task 29)

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| MO-01 | `bench overview` must compute the overview on every call from the registry, every result file and the annotations, and keep no copy of the results | A new model or run shows at once; no second source of truth | test | ⚪ |
| MO-02 | The overview must show per model: capabilities with their source (LM Studio, model card, own tag), the sampling profile, own tags, the recommended load settings with speed and VRAM, and the agent and quality results with their intervals | The content agreed for task 29 | test | ⚪ |
| MO-03 | The overview must leave out every excluded run and run and model, and with `--all-data` must include them | Exclusions apply; their effect can be compared with all data | test | ⚪ |
| MO-04 | With `--explain`, the overview must name for every value the runs it comes from with their dates, and the excluded runs with their reason | Every number can be traced to its evidence | test | ⚪ |
| MO-05 | The overview must combine agent results of several runs only when their task set hash, sampling profile and harness version are equal, and must show the others as separate rows | Results measured differently are not averaged | test | ⚪ |
| MO-06 | The overview must compute speed values from the runs of the newest environment of a model and show older environments as history | Speed depends on the runtime, driver and LM Studio version; the result rows record the environment (step C3) | test | ⚪ |
| MO-07 | The overview must state a weakness of a model (a failure category, silent failures, a chain length) only when the number of attempts and the upper bound of the interval meet the thresholds of a configuration file, and must mark weaker signs as "suspected, little data" | "Not reliable for" is useful only when the data supports it | test | ⚪ |
| MO-08 | Next to every stated weakness the overview must show the mitigations of the core for its category | The user learns what to do if the model is used anyway | test | ⚪ |
| MO-09 | Limitations taken from a model card must be shown with their source and apart from measured weaknesses | Claims of a card are not measurements | review | ⚪ |

**Advisor** (task 33)

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| AD-01 | A task profile must have an id, an English and a Hungarian name, its hard conditions, its weighted measures and, per measure, the result it comes from | Decision 8; the profile list of the interface comes from it | test | ⚪ |
| AD-02 | `bench advise --profile <id>` must return the candidate models that meet the hard conditions, ranked by the weighted measures | The answer to "which model for this task?" | test | ⚪ |
| AD-03 | The candidates must be the installed models by default, every measured model with `--all-measured`, and only the given models with `--models` | Decision 9 | test | ⚪ |
| AD-04 | For every candidate that fails a hard condition, the advisor must name the condition and the value that failed it | The user sees why a model is missing | test | ⚪ |
| AD-05 | For every recommended model, the advisor must give the recommended load settings, the sampling profile, the measures that ranked it, its advantages and disadvantages against the other recommended models per measure, and its weaknesses (MO-07) | Several good answers can be told apart | test | ⚪ |
| AD-06 | For every measure of an answer, the advisor must say whether it is measured, indirect (a related measurement) or from the model card only, and must not combine measured and unmeasured values into one score | No false certainty where nothing was measured (for example 3D design with an MCP connection before task 6) | test | ⚪ |
| AD-07 | When the intervals of the best candidates overlap, the advisor must name them as one group without a single best | A difference within the uncertainty is no ranking (task 27) | test | ⚪ |
| AD-08 | When a measure of the profile has no data for a candidate, the advisor must name the task set or run that would give it | Leads from a gap to the run that closes it | test | ⚪ |
| AD-09 | The advisor must use the data of the overview (MO-01 to MO-07), with the same exclusions | One evaluation of the data | test | ⚪ |
| AD-10 | `bench advise` must accept exclusions that apply to that call only, without storing them | Preview of the effect of an exclusion before it is made | test | ⚪ |

**Core extensions for the interfaces** (IF-63 is kept for the quality suites)

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| IF-64 | `bench check --json` must have a field `environment` with the environment of the machine as the result rows record it (GPU, total VRAM, driver, GGUF runtime, SDK, harness, operating system, Python and Node.js versions); a value the check cannot read, such as the LM Studio version outside a model load, must be `null` | The Machine view shows the environment (WEB-95) and the About sheet needs it (EX-06); no value is guessed | test | ✅ (2026-12-06; offline tests; `bench check` tried live) |
| IF-65 | The core must keep a Hungarian description next to the English one for every rule, and a test of the core must fail when a rule has no Hungarian text, a Hungarian text has no rule, or the `{n}` placeholder differs between them | One source of the rule texts for the export (`--lang hu`, EX-11) and every interface | test | ✅ (2026-12-06; offline tests) |
| IF-66 | `bench rules --json` must list every rule with its id and its English and Hungarian description | The web interface reads the texts through the command line (WEB-01) instead of keeping a copy | test | ✅ (2026-12-06; offline tests) |
| IF-67 | With `--json`, every entry of `recommendations` of `bench evaluate` must carry the field `settings` with the load settings of the recommended configuration, exactly as the result row of its job records them | The beginner result card (WEB-146) shows how to set the model up without reading grid files (WEB-01, WEB-02) | test | ✅ (2026-12-06; offline tests `SetupTest`) |
| IF-68 | With `--json`, every entry of `recommendations` must carry the field `setup`: a list of the load settings in a fixed order, each with `key`, `label`, `label_hu` and `value`, where `label` is the name of the row in the load panel of LM Studio and `label_hu` a short Hungarian description of the setting | The interface shows the texts it gets and keeps no list of its own (WEB-01) | test | ✅ (2026-12-06; offline tests `SetupTest`) |
| IF-69 | The core must keep one table with `label` and `label_hu` of every load setting a grid can set, and a test of the core must fail when a load setting has no entry | One source of the setup texts, as for the rule texts (IF-65) | test | ✅ (2026-12-06; offline tests `SetupTest`) |
| IF-70 | Where the name of the row in the load panel of LM Studio is not documented in `docs/lmstudio_load_parameters.md`, `label` must be `null` | No invented names of a user interface; the documented names come from LM Studio 1.2.0 and are not rechecked for 1.2.4 | review | 🧪 (2026-12-06; the labels come from the 1.2.0 documentation and are not rechecked for 1.2.4: roadmap item "LM Studio setting names (1.2.4)") |
| IF-71 | The text report of `bench evaluate` must print the lines of `setup` under every recommendation | The command line shows what the interface shows (CLI first) | test | ✅ (2026-12-06; offline tests) |
| IF-72 | When the grid file given to `bench run` is missing or not valid JSON, the command must end with exit code 2 and, with `--json`, an error document that names the file, and must print no traceback | The web server turns a command that ends with a document and an exit code into an answer; a traceback becomes an unexplained server error | test | ✅ (2026-12-06; offline tests `tests/test_step_errors.py`) |
| IF-73 | When a step outside the program fails (the `lms` executable is not found, or `lms ls` fails or times out), every command except `bench agent` must end with exit code 3 and, with `--json`, an error document, and must print no traceback, as `bench agent` does | Same as IF-72; found by the web interface (2026-12-06) while it recorded its fixtures without `lms` on the path | test | ✅ (2026-12-06; offline tests `tests/test_step_errors.py`) |
| IF-74 | `bench status --json` and `bench status --run <id> --json` must give the field `paused_by`: `"request"` while the run is paused because of a pause request (`bench pause`, also after the request turned an automatic pause into a kept pause), `"machine"` while the runner paused itself because the machine was not ready (with or without the automatic re-checks), and `null` in every other state; for a sequence in its sweep phase the field must have the value of its current sweep, both at the top level and in `sequence` | The interface gives the two pauses different actions (paused by request: Resume, Stop; machine not ready: Keep paused, Stop) and must not guess from the free text of `reason` (WEB-135); requested by the web session for step F3 (2026-12-06) | test | ✅ (2026-12-06; offline tests `tests/test_paused_by.py`) |
| IF-75 | For an agent run, `bench runs --json` must give `done` as the number of judged attempts (attempts with the row status `skipped`, written by a stop for attempts that never ran, are not counted; the same number as `attempts_done` of `bench status`) and `total` as the number of attempts of the plan (`attempts_total` of `bench status`), or `null` when the run has no status file; a sequence keeps counting its finished runs out of 2 | The run list of the interface shows how far a stopped agent run got (`10 / 20`, not `20`); found in the manual test of step F3 (2026-12-06) | test | ✅ (2026-12-06; offline tests `tests/test_runs_progress.py`, `tests/test_runs_check.py`; fixture `web/fixtures/runs.json` re-recorded) |
| IF-76 | `bench status --json` and `bench status --run <id> --json` must give `env`, the environment the run was measured with so far (`runtime`, `driver`, `loader`, and `app`, the LM Studio version and build as the SDK reports them, or `null` when it cannot be read), and `env_change`: `null`, or for every field that differs `{"plan": old, "now": new}`; `env_change` is not `null` only when the core aborted a run, or keeps it paused, because `runtime`, `driver` or `loader` changed; `app` is part of it only when both versions are known and differ, and a different `app` alone never makes the core refuse a resume; the free text of `reason` stays; a sequence gives the values of its sweep, at the top level and in `sequence` | The interface offers "Resume with the new environment" only where the core refused over the environment, and shows what changed (old → new), so the user can decide; it must not parse the free text of `reason`; an application update that keeps runtime and driver does not change a measurement; requested by the web session after its live check (2026-12-08) | test | 🧪 (2026-12-08; offline tests `tests/test_env_change.py`; not tried live: a resume over a really changed runtime or driver, and the reading of the version from a running LM Studio, step F6 of the web interface) |

Since 2026-12-06 the web interface reads the rule texts through IF-66 (WEB-117); its copy `rules.hu.json` and WEB-91
are withdrawn.

**Design of the web views**

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| WD-01 | Before a web view for the export, the run annotations, the model overview or the advisor is implemented, a wireframe of it must exist in English and in Hungarian and be approved by the owner | The views are agreed before code, as for the views of step E | review | ⚪ |
| WD-02 | Before the advisor or the run annotations get web views, the wireframe of the Overview must be redrawn with an entry to the advisor and the pinned, labelled and excluded runs, and be approved by the owner | The user who only wants a recommendation reaches it from the first page | review | ⚪ |

Planned web views (their WEB requirements are written when they are planned): Export (choose runs, format and
language, download; the server packs the CSV files of one export into one zip file for the download); Advisor (profile from a list, optional model subset, result per model with settings, reasons,
advantages, disadvantages and weaknesses); Annotations (exclusions with reasons, flagged runs of RA-08, removal, the
effect on the advice through AD-10); in the Overview a direct entry to the Advisor, a star and label per run and a
filter for excluded runs. Writing views (annotations) do not belong to step E, which reads only.

**Verification plan:** offline tests per ID with recorded result files (several runs, an excluded one, a changed
environment); the `xlsx` workbook opened once in Excel by the owner (charts, tables, numbers under the Hungarian
locale); a live check of the overview and the advisor on the runs of the development machine.

**Open, not yet requirements:** whether the stored rows hold data that shows GPU use by other programs
during a run (to be checked before RA-03 gets an automatic suggestion); exclusion of single sweep jobs; the thresholds
of MO-07; how several profiles are combined (one ranking or one ranking per profile side by side); the file format of
an LM Studio preset; the first set of task profiles.

## 14. Requirement traceability check (task 25)

Agreed on 2026-12-12. The design, with the rules and commands, is in [traceability](traceability.md).

| ID | Requirement | Reason | Verification | State |
|---|---|---|---|---|
| TR-01 | The check must report an identifier that two rows of one requirements document carry | An identifier names exactly one requirement | test | ✅ (2026-12-12; offline test `tests/test_requirements.py`) |
| TR-02 | The check must report an identifier, verification or state that differs between the two languages | The two documents are one set of requirements | test | ✅ (2026-12-12; offline test `tests/test_requirements.py`) |
| TR-03 | The check must report a table row whose number of cells differs from its header | WEB-170 has shifted cells that nobody noticed | test | ✅ (2026-12-12; offline test `tests/test_requirements.py`) |
| TR-04 | The check must report a verification or state outside the defined values | A mistyped value would silently drop a row from the other rules | test | ✅ (2026-12-12; offline test `tests/test_requirements.py`) |
| TR-05 | The check must report an identifier named in a test that no requirement row has | A link to nothing looks like coverage | test | ✅ (2026-12-12; offline test `tests/test_requirements.py`) |
| TR-06 | The check must report a test that names a withdrawn requirement | The test or the withdrawal is outdated | test | ✅ (2026-12-12; offline test `tests/test_requirements.py`) |
| TR-07 | When a requirement with verification `test` has the state ✅ or 🧪 and no test names it, the check must report it | Every requirement verified by test is traceable to a test | test | ✅ (2026-12-12; offline test `tests/test_requirements.py`) |
| TR-08 | When a git ref is given, the check must report an identifier of that ref that the working copy no longer has | A deleted row would free its number for reuse | test | ✅ (2026-12-12; offline test `tests/test_requirements.py`) |
| TR-09 | The check must give the next free identifier of a given prefix | Numbers are not picked by hand | test | ✅ (2026-12-12; offline test `tests/test_requirements.py`) |
| TR-10 | The check must list, for every requirement, its verification, state and the test files that name it | The traceability matrix of roadmap task 25 | test | ✅ (2026-12-12; offline test `tests/test_requirements.py`) |
| TR-11 | The offline unit tests must fail when the check reports an error | An error must not reach the main branch unnoticed | test | ✅ (2026-12-12; offline test `tests/test_requirements.py`) |
| TR-12 | A test must fail when the version of the script differs from the design version of [traceability](traceability.md) | The documentation describes the script that runs | test | ✅ (2026-12-12; offline test `tests/test_requirements.py`) |
