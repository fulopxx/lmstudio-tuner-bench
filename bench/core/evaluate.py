"""Evaluate a sweep: estimated response time per configuration, recommendations and warnings.

Ranking metric: estimated seconds for one request = in_tokens / prompt speed + out_tokens / decode speed.
It combines the two speeds according to how the model is used (long input vs long output).

Pareto front (per model): the configurations no other one beats in both estimated time and peak VRAM.

Warnings are heuristics, not measurements:
  spill?    prompt speed below half of the model's best, or (full GPU offload) decode below 60% of the
            model's best: typical when VRAM spills into shared system memory
  unstable  the repeated runs differ by more than 10% (decode) or 25% (prompt)
"""
import statistics

from . import results

PROMPT_SPILL, DECODE_SPILL = 0.5, 0.6
DECODE_SPREAD, PROMPT_SPREAD = 0.10, 0.25

# The load settings of a configuration in the order a user sets them, with the name of the row in the load panel of
# LM Studio (`label`, English as shown; None where `docs/lmstudio_load_parameters.md` does not document it: IF-70)
# and a short Hungarian description (`label_hu`). Documented for LM Studio 1.2.0, not rechecked for 1.2.4 (IF-69).
SETUP = (
    ("context_length", "Context Length", "A context hossza (tokenek)"),
    ("offload_ratio", "GPU Offload", "A GPU-ra kitett rétegek aránya"),
    ("flash_attention", "Flash Attention", "Flash attention használata"),
    ("eval_batch_size", None, "A prompt feldolgozásának batch-mérete"),
    ("physical_batch_size", "Physical Batch Size", "Fizikai batch-méret"),
    ("parallel", None, "Párhuzamos előrejelzések száma"),
    ("offload_kv_cache_to_gpu", None, "A KV-cache a GPU memóriájában van"),
    ("threads", "CPU Thread Pool Size", "CPU-szálak száma"),
    ("kv_quant", "K Cache Quantization Type, V Cache Quantization Type", "A KV-cache kvantálása (K és V)"),
    ("unified_kv", "Unified KV Cache", "Egyesített KV-cache"),
)


def setup_lines(settings):
    """IF-68: the load settings of a configuration as a list of {key, label, label_hu, value} in the order of SETUP; a
    setting the table does not know follows with no label (nothing of a row is dropped)."""
    known = {key for key, _, _ in SETUP}
    lines = [{"key": key, "label": label, "label_hu": hu, "value": settings[key]}
             for key, label, hu in SETUP if key in settings]
    lines += [{"key": key, "label": None, "label_hu": None, "value": value}
              for key, value in settings.items() if key not in known]
    return lines


def setup_text(value):
    """A value as the report prints it: on, off or the number."""
    return "on" if value is True else "off" if value is False or value is None else str(value)


def row_key(r):
    """The job id of a row; rows of the earliest sweeps have none and are identified by model and configuration
    (IF-57)."""
    return r.get("job_id") or f"{r['model']}|{r['config']}"


def load_rows(path):
    rows = {}
    for r in results.read_rows(path):
        rows[row_key(r)] = r
    return [r for r in rows.values() if r["status"] != "invalidated"]


def spread(values):
    values = [v for v in values if v]
    return (max(values) - min(values)) / statistics.median(values) if len(values) > 1 else 0.0


def analyze(rows, in_tokens=2000, out_tokens=500):
    """Returns {model: [entry, ...]} in sweep order; each entry has 'est_s' and 'flags'."""
    models = {}
    for r in rows:
        models.setdefault(r["model"], []).append(r)
    result = {}
    for model, mrows in models.items():
        ok = [r for r in mrows if r["status"] == "ok" and r.get("prompt_tok_s") and r.get("decode_tok_s")]
        best_prompt = max((r["prompt_tok_s"] for r in ok), default=0)
        best_decode = max((r["decode_tok_s"] for r in ok), default=0)
        entries = []
        for r in mrows:
            s = r.get("settings", {})
            e = {"config": r["config"], "status": r["status"], "ctx": s.get("context_length"),
                 "kv": s.get("kv_quant") or "f16", "offload": s.get("offload_ratio"),
                 "batch": s.get("eval_batch_size"), "flash": s.get("flash_attention"),
                 "prompt": r.get("prompt_tok_s"), "decode": r.get("decode_tok_s"),
                 "vram_peak": r.get("vram_peak_mib"), "est_s": None, "flags": [], "pareto": False,
                 "settings": dict(s)}
            if r in ok:
                e["est_s"] = round(in_tokens / r["prompt_tok_s"] + out_tokens / r["decode_tok_s"], 1)
                if (r["prompt_tok_s"] < PROMPT_SPILL * best_prompt
                        or (s.get("offload_ratio") == 1 and r["decode_tok_s"] < DECODE_SPILL * best_decode)):
                    e["flags"].append("spill?")
                runs = r.get("runs", [])
                if (spread([x.get("decode_tok_s") for x in runs]) > DECODE_SPREAD
                        or spread([x.get("prompt_tok_s") for x in runs]) > PROMPT_SPREAD):
                    e["flags"].append("unstable")
            entries.append(e)
        mark_pareto(entries)
        result[model] = entries
    return result


def mark_pareto(entries):
    """IF-60: an entry with an estimated time and a peak VRAM is on the front when no other such entry is at most as
    large in both and smaller in one (both are to be minimized). Equal entries both stay on the front."""
    points = [e for e in entries if e["est_s"] is not None and e["vram_peak"] is not None]
    for e in points:
        e["pareto"] = not any(o["est_s"] <= e["est_s"] and o["vram_peak"] <= e["vram_peak"]
                              and (o["est_s"] < e["est_s"] or o["vram_peak"] < e["vram_peak"]) for o in points)


def recommendations(analysis):
    """Per model and context length: the fastest configuration by measured estimate. If that one carries a
    flag, the fastest unflagged configuration is listed as an alternative (flags warn, they do not rank)."""
    recs = []
    for model, entries in analysis.items():
        by_ctx = {}
        for e in entries:
            if e["est_s"] is not None:
                by_ctx.setdefault(e["ctx"], []).append(e)
        for ctx in sorted(by_ctx):
            best = min(by_ctx[ctx], key=lambda e: e["est_s"])
            clean = [e for e in by_ctx[ctx] if not e["flags"]]
            alt = min(clean, key=lambda e: e["est_s"]) if best["flags"] and clean else None
            recs.append({"model": model, "ctx": ctx, "candidates": len(by_ctx[ctx]),
                         "alternative": f"{alt['config']} ({alt['est_s']} s)" if alt else "",
                         **{k: best[k] for k in
                            ("config", "kv", "offload", "batch", "prompt", "decode", "est_s", "flags")},
                         "settings": best["settings"], "setup": setup_lines(best["settings"])})
    return recs


def report(rows, run_id, in_tokens, out_tokens):
    analysis = analyze(rows, in_tokens, out_tokens)
    out = [f"# Evaluation of sweep {run_id}", "",
           f"Ranking: estimated seconds for {in_tokens} input + {out_tokens} output tokens. Flags are heuristics.", ""]
    before = [r["vram_before_mib"] for r in rows if r.get("vram_before_mib") is not None]
    if before and max(before) - min(before) > 500:
        out += [f"**Warning:** GPU memory used by other programs varied between {min(before)} and {max(before)} MiB "
                "during this run; compare configurations with caution.", ""]
    failed = [r for r in rows if r["status"] != "ok"]
    if failed:
        out += [f"**{len(failed)} failed job(s):** " + ", ".join(row_key(r) for r in failed), ""]
    out += ["## Recommendations", "",
            "| model | context | config | KV | offload | batch | prompt t/s | decode t/s | est. s | choices | flags "
            "| unflagged alternative |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    recs = recommendations(analysis)
    for x in recs:
        out.append(f"| {x['model']} | {x['ctx']} | {x['config']} | {x['kv']} | {x['offload']} | {x['batch']} | "
                   f"{x['prompt']} | {x['decode']} | {x['est_s']} | {x['candidates']} | {' '.join(x['flags'])} | "
                   f"{x['alternative']} |")
    for x in recs:  # IF-71: how to set the recommended configuration up
        out += ["", f"Setup of {x['model']} ({x['config']}, context {x['ctx']}):"]
        out += [f"- {line['label'] or line['key']}: {setup_text(line['value'])}" for line in x["setup"]]
    for model, entries in analysis.items():
        out += ["", f"## {model}", "",
                "| config | context | prompt t/s | decode t/s | est. s | VRAM peak MiB | flags | Pareto front |",
                "|---|---|---|---|---|---|---|---|"]
        for e in sorted(entries, key=lambda e: (e["est_s"] is None, e["est_s"] or 0)):
            out.append(f"| {e['config']} | {e['ctx']} | {e['prompt']} | {e['decode']} | "
                       f"{e['est_s'] if e['est_s'] is not None else e['status']} | {e['vram_peak']} | "
                       f"{' '.join(e['flags'])} | {'yes' if e['pareto'] else ''} |")
    return "\n".join(out) + "\n"
