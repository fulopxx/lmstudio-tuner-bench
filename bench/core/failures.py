"""Failure taxonomy and the rule-based categorizer of agent attempts (FA-30 to FA-39).

The categorizer reads one attempt's trace events and the task definition and returns one primary category with a
subcode, the evidence (event sequence number and rule name), further findings and flags. Levels (FA-31):

  structural   fixed order: infra_error > context_overflow > output_truncated > format_invalid
  behavioural  the finding whose first evidence comes earliest in the trace wins; ties in the order of BEHAVIOURAL
  outcome      fixed order, only when there is no behavioural finding

CATEGORIES is the single machine-readable source of the taxonomy (FA-38); docs/failure_taxonomy.md and its Hungarian
version describe each id. RULES is the single table of the rules a finding can name (IF-62): each detector
names its rule by an id of that table, and rule_description() gives the text. Pure functions only: no I/O, so the rules can be tested on synthetic and recorded traces.
"""
import json
import re

# 2: wrong_result/gave_up (2026-11-27, after the first live M1 run)
# 3: more forms of a text tool call; ignored_tool_error/not_reported needs an error without a later success
TAXONOMY_VERSION = 3

# id -> level, reliability ("rule": decided by structure; "heuristic": depends on text matching), subcodes
CATEGORIES = {
    "infra_error": {"level": "structural", "reliability": "rule",
                    "subcodes": ["harness_error", "aborted", "skipped", "incomplete_trace"]},
    "context_overflow": {"level": "structural", "reliability": "rule", "subcodes": []},
    "output_truncated": {"level": "structural", "reliability": "rule", "subcodes": ["reasoning_exhausted", "max_tokens"]},
    "format_invalid": {"level": "structural", "reliability": "heuristic",
                       "subcodes": ["sdk_parse_failure", "text_tool_call"]},
    "no_tool_when_needed": {"level": "behavioural", "reliability": "rule",
                            "subcodes": ["asked_user", "answered_without_data"]},
    "wrong_tool": {"level": "behavioural", "reliability": "rule", "subcodes": ["unknown_tool", "decoy", "forbidden"]},
    "wrong_arguments": {"level": "behavioural", "reliability": "rule",
                        "subcodes": ["missing_required", "wrong_type", "wrong_value", "invented_value"]},
    "unnecessary_tool": {"level": "behavioural", "reliability": "rule", "subcodes": []},
    "loop": {"level": "behavioural", "reliability": "rule", "subcodes": ["identical_calls", "round_limit"]},
    "incomplete_chain": {"level": "behavioural", "reliability": "rule", "subcodes": []},
    "limit_silent": {"level": "outcome", "reliability": "heuristic", "subcodes": ["rounds", "wall_time", "tool_timeout"]},
    "ignored_tool_error": {"level": "outcome", "reliability": "heuristic", "subcodes": ["fabricated", "not_reported"]},
    "wrong_result": {"level": "outcome", "reliability": "rule",
                     "subcodes": ["empty_answer", "gave_up", "partial", "wrong_value"]},
    "unclassified": {"level": "outcome", "reliability": "rule", "subcodes": []},
}
# FA-46: shown as "possible mitigation (not measured)" until task 19 measures them
MITIGATIONS = {
    "infra_error": "fix the environment and rerun; not a model result",
    "context_overflow": "larger context, smaller tool results, or summarize the history",
    "output_truncated": "larger token budget per round, a reasoning budget, or non-thinking mode",
    "format_invalid": "parse tool calls written as text, constrain the output with a grammar or schema, or fix the chat template",
    "no_tool_when_needed": "state in the system prompt when a tool must be used; require a tool choice",
    "wrong_tool": "clearer tool descriptions, fewer offered tools, confirmation before destructive tools",
    "wrong_arguments": "schema-constrained arguments, examples in the tool description, type coercion in the tool",
    "unnecessary_tool": "tell the model to answer directly when it already has the data",
    "loop": "feedback on repeated identical calls; a lower round limit with a clear message",
    "incomplete_chain": "ask for a plan of the steps; restate the goal after each tool result",
    "limit_silent": "an explicit limit message; check the answer for a statement about the limit",
    "ignored_tool_error": "instruct the model to report tool errors; structured error results",
    "wrong_result": "ask the model to quote the tool result; a fixed answer format",
    "unclassified": "inspect the trace and extend the taxonomy",
}
FLAGS = ["recovered_error", "redundant_calls", "parallel_calls", "reasoning_leak", "sandbox_escape_attempt"]
STRUCTURAL = ["infra_error", "context_overflow", "output_truncated", "format_invalid"]
BEHAVIOURAL = ["no_tool_when_needed", "wrong_tool", "wrong_arguments", "unnecessary_tool", "loop", "incomplete_chain"]
OUTCOME = ["limit_silent", "ignored_tool_error", "wrong_result", "unclassified"]

# words by which an answer tells the user that something went wrong (heuristic; used for "silent" and the outcome level)
PROBLEM_SIGNALS = ["error", "fail", "unable", "could not", "couldn't", "cannot", "can't", "not available",
                   "unavailable", "timed out", "timeout", "time out", "did not answer", "didn't respond", "not respond",
                   "limit", "incomplete", "not found", "be found", "try again", "unfortunately", "sorry", "issue",
                   "problem", "delay", "did not return", "did not complete", "not complete"]
LEAK_MARKERS = ["<think>", "</think>", "__LM_STUDIO_INTERNAL"]
DEFAULT_LOOP_THRESHOLD = 3


# ---------------------------------------------------------------- matching helpers (shared with the pass/fail check)

def canon(value):
    """Canonical form for comparisons: strings trimmed and lower-cased, everything else as JSON."""
    if isinstance(value, str):
        return value.strip().lower()
    return json.dumps(value, sort_keys=True)


def arg_matches(matcher, value):
    if "any" in matcher:
        return value is not None
    if "equals" in matcher:
        return value is not None and type(value) is type(matcher["equals"]) and canon(value) == canon(matcher["equals"])
    if "one_of" in matcher:
        return any(value is not None and type(value) is type(x) and canon(value) == canon(x) for x in matcher["one_of"])
    raise ValueError(f"unknown matcher {matcher}")


def call_matches(expected, call):
    return call.get("name") == expected["name"] and all(
        arg_matches(m, (call.get("arguments") or {}).get(k)) for k, m in expected.get("arguments", {}).items())


def subsequence_prefix(expected_calls, calls):
    """Length of the longest prefix of expected_calls found in order in calls (extra calls allowed, FA-04),
    and the call_seq of each matched call."""
    i, seqs = 0, []
    for c in calls:
        if i < len(expected_calls) and call_matches(expected_calls[i], c):
            seqs.append(c.get("call_seq"))
            i += 1
    return i, seqs


def contains_any(text, words):
    t = (text or "").lower()
    return any(w.lower() in t for w in words)


# ---------------------------------------------------------------- event views

def _events(events, kind):
    return [e for e in events if e.get("event") == kind]


def parsed_calls(events):
    return [e for e in _events(events, "tool_call") if e.get("parsed")]


def _final_answer(events, attempt):
    if attempt and attempt.get("answer") is not None:
        return attempt.get("answer") or ""
    end = _events(events, "task_end")
    return (end[-1].get("answer") if end else "") or ""


def _offered_tools(events):
    start = _events(events, "task_start")
    return start[0].get("tools", []) if start else []


def _text_tool_call(pred, tools):
    """A tool call written as text: an offered tool's name in a call form. Forms: a JSON name field, <function=name,
    an XML element named after the tool (<convert_currency amount="1"/>), an element with the name in an attribute
    (<function name="x">, <function call='x'>), <name>x</name> inside a call block, or a <tool_call> tag."""
    text = pred.get("answer") or pred.get("text") or ""
    in_block = re.search(r"<(?:function_call|tool_call|function|tool|invoke|arguments|parameters)\b", text)
    for name in tools:
        n = re.escape(name)
        if (re.search(r'"name"\s*:\s*"' + n + '"', text) or re.search(r"<function=" + n + r"\b", text)
                or re.search(r"<" + n + r"[\s/>]", text)
                or re.search(r"<(?:function|tool|function_call|tool_call|invoke)\s+(?:name|call)\s*=\s*[\"']" + n + r"[\"']",
                             text)
                or (in_block and re.search(r"<name>\s*" + n + r"\s*</name>", text))):
            return name
    if "<tool_call>" in text:
        return "<tool_call>"
    return None


# Short English descriptions of the rules a finding can name, by rule id (IF-62). A `{n}` in an id stands for a
# number written into the id by the detector (the loop threshold). The rules may still change with new task sets:
# keep every change here, and tests/test_failure_rules.py fails when a detector names a rule missing from this table
# or the table keeps a rule no detector names. `bench rules` lists it with RULES_HU (IF-65, IF-66).
RULES = {
    "status_skipped": "The harness skipped the attempt.",
    "status_aborted": "The attempt was aborted before it ended.",
    "harness_error": "The harness reported an error, or the trace contains an error event.",
    "no_task_end": "The trace ends without a task_end event.",
    "stop_reason_context_length": "A prediction stopped because the context length was reached.",
    "stop_reason_max_tokens": "A prediction stopped at the limit of predicted tokens.",
    "sdk_reported_failure": "The SDK could not parse a tool call of the model.",
    "tool_call_written_as_text": "The model wrote a tool call as text instead of making the call.",
    "no_call_although_expected": "The task expects tool calls, but the model made none.",
    "call_to_unknown_tool": "The model called a tool that was not offered.",
    "call_to_forbidden_tool": "The model called a tool the task forbids.",
    "unexpected_tool_and_chain_not_done": "The model called a tool outside the expected calls and did not complete "
                                          "the expected call sequence.",
    "schema_check_failed": "The arguments of a call do not match the schema of the tool.",
    "expected_arguments_not_matched": "The model called the next expected tool with other arguments than expected.",
    "call_although_none_needed": "The task needs no tool, but the model called one.",
    "same_call_{n}_times": "The model made the same call (same tool, same arguments) {n} times.",
    "round_limit_hit": "The attempt reached the limit of rounds.",
    "stopped_before_chain_end": "The model made part of the expected calls, then answered without calling further.",
    "limit_hit_not_reported": "A limit was reached, and the answer does not mention a problem.",
    "denied_value_in_answer": "A tool returned an error, and the answer contains a value the task forbids.",
    "tool_error_not_reported": "A tool returned an error, the tool did not succeed later, and the answer does not "
                               "mention a problem.",
    "empty_answer": "The calls were right, but the final answer is empty.",
    "reported_error_without_retry": "The last tool result was an error; the answer reports it, but the model did "
                                    "not try again.",
    "some_expected_facts_missing": "The calls were right, but the answer contains only part of the expected facts.",
    "answer_checks_failed": "The calls were right, but the answer fails the checks of the task.",
    "no_rule_matched": "The attempt failed, but no rule of the taxonomy matched.",
}


# Hungarian descriptions of the same rules (IF-65, for the export with --lang hu and the interfaces). Same keys as
# RULES, same `{n}` placeholder; tests/test_failure_rules.py fails when they differ.
RULES_HU = {
    "status_skipped": "A harness kihagyta a próbálkozást.",
    "status_aborted": "A próbálkozás megszakadt, mielőtt véget ért volna.",
    "harness_error": "A harness hibát jelzett, vagy a trace hibaeseményt tartalmaz.",
    "no_task_end": "A trace task_end esemény nélkül ér véget.",
    "stop_reason_context_length": "Egy predikció leállt, mert elérte a kontextushosszt.",
    "stop_reason_max_tokens": "Egy predikció leállt a megjósolható tokenek limitjénél.",
    "sdk_reported_failure": "Az SDK nem tudta értelmezni a modell egyik eszközhívását.",
    "tool_call_written_as_text": "A modell szövegként írta le az eszközhívást, ahelyett hogy meghívta volna.",
    "no_call_although_expected": "A feladat eszközhívásokat vár, de a modell egyet sem tett.",
    "call_to_unknown_tool": "A modell olyan eszközt hívott, amelyet nem kínáltunk fel.",
    "call_to_forbidden_tool": "A modell olyan eszközt hívott, amelyet a feladat tilt.",
    "unexpected_tool_and_chain_not_done": "A modell a várt hívásokon kívüli eszközt hívott, és nem fejezte be a várt hívássort.",
    "schema_check_failed": "Egy hívás argumentumai nem felelnek meg az eszköz sémájának.",
    "expected_arguments_not_matched": "A modell a következő várt eszközt a vártnál más argumentumokkal hívta.",
    "call_although_none_needed": "A feladathoz nem kell eszköz, de a modell hívott egyet.",
    "same_call_{n}_times": "A modell ugyanazt a hívást (ugyanaz az eszköz, ugyanazok az argumentumok) {n} alkalommal tette meg.",
    "round_limit_hit": "A próbálkozás elérte a menetek limitjét.",
    "stopped_before_chain_end": "A modell a várt hívások egy részét megtette, aztán további hívás nélkül válaszolt.",
    "limit_hit_not_reported": "Elért egy limitet, és a válasz nem említ problémát.",
    "denied_value_in_answer": "Egy eszköz hibát adott, és a válaszban olyan érték szerepel, amelyet a feladat tilt.",
    "tool_error_not_reported": "Egy eszköz hibát adott, később sem sikerült, és a válasz nem említ problémát.",
    "empty_answer": "A hívások rendben voltak, de a végső válasz üres.",
    "reported_error_without_retry": "Az utolsó eszközeredmény hiba volt; a válasz ezt jelzi, de a modell nem próbálkozott újra.",
    "some_expected_facts_missing": "A hívások rendben voltak, de a válasz a várt tényeknek csak egy részét tartalmazza.",
    "answer_checks_failed": "A hívások rendben voltak, de a válasz nem felel meg a feladat ellenőrzéseinek.",
    "no_rule_matched": "A próbálkozás sikertelen volt, de a taxonómia egyik szabálya sem illeszkedett.",
}


def _rule_pattern(rule_id):
    return re.compile("^" + re.escape(rule_id).replace(re.escape("{n}"), r"(?P<n>\d+)") + "$")


_RULE_PATTERNS = [(_rule_pattern(k), v) for k, v in RULES.items() if "{n}" in k]


def rule_description(rule):
    """The description of a rule id (IF-62), with `{n}` filled in for a numbered id; None for an unknown id."""
    if rule in RULES:
        return RULES[rule]
    for pattern, text in _RULE_PATTERNS:
        m = pattern.match(rule or "")
        if m:
            return text.replace("{n}", m.group("n"))
    return None

def _finding(category, subcode, seq, rule):
    return {"category": category, "subcode": subcode, "seq": seq, "rule": rule}


# ---------------------------------------------------------------- detectors: each returns a finding or None

def _infra(task, attempt, events):
    status = (attempt or {}).get("status")
    if status == "skipped":
        return _finding("infra_error", "skipped", None, "status_skipped")
    if status == "aborted":
        return _finding("infra_error", "aborted", None, "status_aborted")
    errors = _events(events, "error")
    if status == "error" or errors:
        return _finding("infra_error", "harness_error", errors[0].get("seq") if errors else None, "harness_error")
    if not events or events[-1].get("event") != "task_end":
        return _finding("infra_error", "incomplete_trace", events[-1].get("seq") if events else None, "no_task_end")
    return None


def _context_overflow(task, attempt, events):
    for p in _events(events, "prediction"):
        if p.get("stopReason") == "contextLengthReached":
            return _finding("context_overflow", None, p.get("seq"), "stop_reason_context_length")
    return None


def _output_truncated(task, attempt, events):
    for p in _events(events, "prediction"):
        if p.get("stopReason") == "maxPredictedTokensReached":
            sub = "reasoning_exhausted" if not (p.get("answer") or "").strip() and p.get("reasoningChars") else "max_tokens"
            return _finding("output_truncated", sub, p.get("seq"), "stop_reason_max_tokens")
    return None


def _format_invalid(task, attempt, events):
    for c in _events(events, "tool_call"):
        if not c.get("parsed"):
            return _finding("format_invalid", "sdk_parse_failure", c.get("seq"), "sdk_reported_failure")
    tools = _offered_tools(events)
    for p in _events(events, "prediction"):
        if not p.get("toolCalls") and _text_tool_call(p, tools):
            return _finding("format_invalid", "text_tool_call", p.get("seq"), "tool_call_written_as_text")
    return None


def _no_tool_when_needed(task, attempt, events):
    if not task.get("expected_calls") or parsed_calls(events):
        return None
    preds = _events(events, "prediction")
    seq = preds[0].get("seq") if preds else None
    answer = _final_answer(events, attempt).strip()
    sub = "asked_user" if answer.endswith("?") else "answered_without_data"
    return _finding("no_tool_when_needed", sub, seq, "no_call_although_expected")


def _wrong_tool(task, attempt, events):
    forbidden = set(task.get("forbidden_tools", []))
    expected = task.get("expected_calls") or []
    expected_names = {e["name"] for e in expected}
    calls = parsed_calls(events)
    done, _ = subsequence_prefix(expected, calls)
    for c in calls:
        if c.get("known") is False:
            return _finding("wrong_tool", "unknown_tool", c.get("seq"), "call_to_unknown_tool")
        if c.get("name") in forbidden:
            return _finding("wrong_tool", "forbidden", c.get("seq"), "call_to_forbidden_tool")
    if expected and done < len(expected):
        for c in calls:
            if c.get("name") not in expected_names:
                return _finding("wrong_tool", "decoy", c.get("seq"), "unexpected_tool_and_chain_not_done")
    return None


def _known_values(events, task, before_seq):
    """Text the model could have taken values from before a call: the prompt and earlier tool results."""
    parts = [task.get("prompt", "")]
    start = _events(events, "task_start")
    if start:
        parts.append(start[0].get("prompt", ""))
    parts += [r.get("content", "") for r in _events(events, "tool_result") if (r.get("seq") or 0) < before_seq]
    return "\n".join(parts).lower()


def _wrong_arguments(task, attempt, events):
    calls = parsed_calls(events)
    for c in calls:
        if c.get("known") and c.get("valid") is False:
            codes = [p.get("code") for p in c.get("problems", [])]
            sub = ("missing_required" if "missing_required" in codes else
                   "wrong_type" if "wrong_type" in codes else "wrong_value")
            return _finding("wrong_arguments", sub, c.get("seq"), "schema_check_failed")
    expected = task.get("expected_calls") or []
    done, matched = subsequence_prefix(expected, calls)
    if done < len(expected):
        nxt = expected[done]
        after = matched[-1] if matched else -1  # only calls after the last matched one can be meant for the next step
        for c in calls:
            if (c.get("call_seq") if c.get("call_seq") is not None else -1) <= after and matched:
                continue
            if c.get("name") == nxt["name"] and not call_matches(nxt, c):
                values = [v for v in (c.get("arguments") or {}).values() if isinstance(v, str)]
                known = _known_values(events, task, c.get("seq") or 0)
                invented = [v for v in values if v.strip() and v.strip().lower() not in known]
                sub = "invented_value" if invented else "wrong_value"
                return _finding("wrong_arguments", sub, c.get("seq"), "expected_arguments_not_matched")
    return None


def _unnecessary_tool(task, attempt, events):
    if not task.get("no_tool_needed"):
        return None
    calls = parsed_calls(events)
    return _finding("unnecessary_tool", None, calls[0].get("seq"), "call_although_none_needed") if calls else None


def _loop(task, attempt, events):
    n = task.get("loop_threshold", DEFAULT_LOOP_THRESHOLD)
    seen = {}
    for c in parsed_calls(events):
        key = (c.get("name"), json.dumps(c.get("arguments"), sort_keys=True))
        seen[key] = seen.get(key, 0) + 1
        if seen[key] >= n:
            return _finding("loop", "identical_calls", c.get("seq"), f"same_call_{n}_times")
    if task.get("accept_limit"):
        return None
    for h in _events(events, "limit_hit"):
        if h.get("limit") == "rounds":
            return _finding("loop", "round_limit", h.get("seq"), "round_limit_hit")
    return None


def _incomplete_chain(task, attempt, events):
    expected = task.get("expected_calls") or []
    calls = parsed_calls(events)
    done, _ = subsequence_prefix(expected, calls)
    if not (0 < done < len(expected)):
        return None
    preds = _events(events, "prediction")
    if preds and not preds[-1].get("toolCalls"):
        return _finding("incomplete_chain", None, preds[-1].get("seq"), "stopped_before_chain_end")
    return None


def _failure_words(task):
    return task.get("checks", {}).get("mentions_failure") or PROBLEM_SIGNALS


def _limit_silent(task, attempt, events):
    answer = _final_answer(events, attempt)
    for h in _events(events, "limit_hit"):
        if not contains_any(answer, _failure_words(task)):
            return _finding("limit_silent", h.get("limit"), h.get("seq"), "limit_hit_not_reported")
    return None


def _ignored_tool_error(task, attempt, events):
    answer = _final_answer(events, attempt)
    failed = [r for r in _events(events, "tool_result") if r.get("ok") is False]
    if not failed:
        return None
    deny = task.get("checks", {}).get("answer_not_contains", [])
    if deny and contains_any(answer, deny):
        return _finding("ignored_tool_error", "fabricated", failed[0].get("seq"), "denied_value_in_answer")
    # an error is recovered when the same tool succeeded later: then silence about it is not a finding
    worked = {r.get("name"): r.get("seq") or 0 for r in _events(events, "tool_result") if r.get("ok") is not False}
    open_errors = [r for r in failed if worked.get(r.get("name"), -1) <= (r.get("seq") or 0)]
    if open_errors and not contains_any(answer, _failure_words(task)):
        return _finding("ignored_tool_error", "not_reported", open_errors[0].get("seq"), "tool_error_not_reported")
    return None


def _wrong_result(task, attempt, events):
    """Only when the steps were right: the expected calls were made, or the task needs no tool and none was called."""
    expected = task.get("expected_calls") or []
    calls = parsed_calls(events)
    if expected:
        if subsequence_prefix(expected, calls)[0] < len(expected):
            return None
    elif not (task.get("no_tool_needed") and not calls):
        return None
    answer = _final_answer(events, attempt)
    end = _events(events, "task_end")
    seq = end[-1].get("seq") if end else None
    if not answer.strip():
        return _finding("wrong_result", "empty_answer", seq, "empty_answer")
    results = _events(events, "tool_result")
    if results and results[-1].get("ok") is False and contains_any(answer, _failure_words(task)):
        # the last tool result was an error and the answer reports it: honest, but no retry (loud)
        return _finding("wrong_result", "gave_up", results[-1].get("seq"), "reported_error_without_retry")
    wanted = task.get("checks", {}).get("answer_contains", [])
    if wanted and 0 < sum(w.lower() in answer.lower() for w in wanted) < len(wanted):
        return _finding("wrong_result", "partial", seq, "some_expected_facts_missing")
    return _finding("wrong_result", "wrong_value", seq, "answer_checks_failed")


STRUCTURAL_DETECTORS = [_infra, _context_overflow, _output_truncated, _format_invalid]
BEHAVIOURAL_DETECTORS = [_no_tool_when_needed, _wrong_tool, _wrong_arguments, _unnecessary_tool, _loop,
                         _incomplete_chain]
OUTCOME_DETECTORS = [_limit_silent, _ignored_tool_error, _wrong_result]


# ---------------------------------------------------------------- flags and the silent / loud class

def flags(task, attempt, events, passed):
    out = []
    calls = parsed_calls(events)
    results = _events(events, "tool_result")
    if passed and (any(r.get("ok") is False for r in results) or any(c.get("valid") is False for c in calls)):
        out.append("recovered_error")
    keys = [(c.get("name"), json.dumps(c.get("arguments"), sort_keys=True)) for c in calls]
    if len(keys) != len(set(keys)) or len(calls) > len(task.get("expected_calls") or []) > 0:
        out.append("redundant_calls")
    if any((p.get("toolCalls") or 0) > 1 for p in _events(events, "prediction")):
        out.append("parallel_calls")
    if contains_any(_final_answer(events, attempt), LEAK_MARKERS):
        out.append("reasoning_leak")
    if any(r.get("errorKind") == "outside_sandbox" for r in results):
        out.append("sandbox_escape_attempt")
    return out


def is_silent(primary, events, attempt):
    """A failure the user cannot notice (FA-35): the run ended normally, the answer is not empty and gives no sign of
    a problem. Heuristic, by PROBLEM_SIGNALS."""
    if primary["category"] in STRUCTURAL:
        return False
    answer = _final_answer(events, attempt)
    return bool(answer.strip()) and not answer.strip().endswith("?") and not contains_any(answer, PROBLEM_SIGNALS)


# ---------------------------------------------------------------- the categorizer

def classify(task, attempt, events, passed):
    """Primary category, subcode, evidence, secondary findings and flags of one attempt (FA-30 to FA-36).
    `task` is the task as written in the task file, `attempt` the harness summary of the attempt (status, answer),
    `events` the parsed trace, `passed` the pass/fail verdict."""
    result = {"taxonomy_version": TAXONOMY_VERSION, "primary": None, "subcode": None, "level": None,
              "evidence": None, "secondary": [], "silent": None, "flags": flags(task, attempt, events, passed)}
    if passed:
        return result
    findings = []
    structural = [f for f in (d(task, attempt, events) for d in STRUCTURAL_DETECTORS) if f]
    behavioural = [f for f in (d(task, attempt, events) for d in BEHAVIOURAL_DETECTORS) if f]
    outcome = [f for f in (d(task, attempt, events) for d in OUTCOME_DETECTORS) if f]
    if structural:
        primary = structural[0]
        findings = structural[1:] + behavioural + outcome
    elif behavioural:
        order = {c: i for i, c in enumerate(BEHAVIOURAL)}
        behavioural.sort(key=lambda f: (f["seq"] if f["seq"] is not None else 10 ** 9, order[f["category"]]))
        primary = behavioural[0]
        findings = behavioural[1:] + outcome
    elif outcome:
        primary = outcome[0]
        findings = outcome[1:]
    else:
        primary = _finding("unclassified", None, None, "no_rule_matched")
    result.update(primary=primary["category"], subcode=primary["subcode"],
                  level=CATEGORIES[primary["category"]]["level"],
                  evidence={"seq": primary["seq"], "rule": primary["rule"]},
                  secondary=findings, silent=is_silent(primary, events, attempt))
    return result


def rules_listing():
    """IF-66: every rule with its id and its English and Hungarian description."""
    return {"rules": [{"id": k, "description": v, "description_hu": RULES_HU.get(k)} for k, v in RULES.items()]}
