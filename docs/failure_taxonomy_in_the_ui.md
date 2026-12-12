# Failure taxonomy in the web interface

[Magyar](failure_taxonomy_in_the_ui.hu.md)

Screenshots of the evaluation of one agent run, in the order a reader walks through them: overview, categories,
filtered cases, one attempt with its evidence. The run has 4 models with 200 attempts each; every category is judged by
the core from the trace (`bench agent report`), the interface only shows it. Definitions:
[failure_taxonomy.md](failure_taxonomy.md); how the categorizer works: [architecture](architecture.md), section 4.6.
The screenshots show the advanced mode, in English, with the light theme, judged by taxonomy version 3. The interface
uses the task file saved with the run, so a few pass counts are one lower than in the README table.

## 1. Models

![Models: pass rate, silent failures](img/ui/taxonomy_01_models.png)

Pass rate with its 95 % interval per model, and the number of **silent** failures (the user cannot notice them from
the answer). The note under the table: 162 of the 165 failures of `qwen2.5-coder-7b-instruct` are `format_invalid`, so
its other abilities could not be measured.

## 2. Failure categories

![Failures per model and category](img/ui/taxonomy_02_failure_categories.png)

Failures per model and category; a darker cell means more failures (logarithmic scale). Each model fails in a different
way: `qwen3-8b` stops chains early and gives up on a tool error, `qwen2.5-coder-7b-instruct` writes its tool calls as
text, `qwen3.5-4b-mtp` calls tools that are not needed. A cell filters the list below.

## 3. Filtered cases

![The failures of one cell](img/ui/taxonomy_03_failures_filtered.png)

One cell selected: the 6 `unnecessary_tool` failures of `qwen3.5-4b-mtp`, 3 of them silent. The suggested mitigation
of the category is shown above the list (not measured, see the taxonomy document).

## 4. One attempt: the evidence

![A silent failure: an unnecessary tool call](img/ui/taxonomy_04_attempt_silent_failure.png)

The task needs no tool (the tracking number is in the prompt), but the model calls `get_order_status`: primary category
`unnecessary_tool`, with the evidence marked in the trace (step 2). The tool returns an error that the answer does not
mention: secondary finding `ignored_tool_error/not_reported`. The answer looks fine, so the failure is **silent**.

## 5. A structural failure

![format_invalid: a tool call written as text](img/ui/taxonomy_05_attempt_format_invalid.png)

The model wrote the tool call as text instead of making it: `format_invalid/text_tool_call`, a structural category,
so the failure is loud. The secondary finding shows what else the rules found.

## 6. An outcome failure

![wrong_result/gave_up: the error was reported, not retried](img/ui/taxonomy_06_attempt_gave_up.png)

The tool returned an HTTP 503 error and the model reported it honestly, but did not try again:
`wrong_result/gave_up`. The task was not done, but the user can see it.
