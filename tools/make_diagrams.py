#!/usr/bin/env python3
"""Generate the SVG diagrams of the documentation (English and Hungarian) into docs/img/.

Source of truth for the run state graph: bench/core/sweep.py (execute, Runner.wait_paused, resume_run) and
bench/core/runs.py (close_run, the `closed` state agreed 2026-11-27).
  python tools/make_diagrams.py
"""
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent.parent / "docs" / "img"

NODES = {  # state: (x, y, fill, stroke)
    "starting": (60, 190, "#e7f5ff", "#4dabf7"),
    "running": (330, 190, "#d0ebff", "#1c7ed6"),
    "paused": (330, 40, "#fff3bf", "#f08c00"),
    "stopped": (620, 190, "#e9ecef", "#868e96"),
    "done": (620, 330, "#d3f9d8", "#2f9e44"),
    "aborted": (330, 330, "#ffe3e3", "#e03131"),
    "closed": (580, 460, "#e5dbff", "#7048e8"),
}
GONE = (60, 460)  # not a stored state: an active state whose process no longer exists
W, H = 140, 48

# (path, dashed, label_x, label_y, anchor, label key)
EDGES = [
    ("M20,214 H58", False, 34, 205, "middle", "start"),
    ("M200,214 H328", False, 265, 205, "middle", "checks_ok"),
    ("M165,188 V120 H650 V188", False, 235, 112, "middle", "stop_ctrlc"),
    ("M370,190 V90", False, 362, 143, "end", "pause"),
    ("M430,88 V188", False, 438, 143, "start", "resume"),
    ("M470,214 H618", False, 545, 205, "middle", "stop_ctrlc"),
    ("M470,64 H690 V188", False, 580, 55, "middle", "stop"),
    ("M450,238 V284 H690 V328", False, 570, 275, "middle", "all_done"),
    ("M400,238 V328", False, 392, 306, "end", "error_timeouts"),
    ("M130,238 V354 H328", False, 230, 345, "middle", "error"),
    ("M760,214 H778 V16 H100 V188", True, 215, 32, "middle", "resume_new"),
    ("M690,378 V420 H80 V240", True, 560, 412, "middle", "resume_done"),
    ("M400,378 V420", True, 240, 412, "middle", "resume_aborted"),
]
CLOSE_EDGES = [  # bench close: from stopped, aborted and a gone process into closed
    "M760,226 H790 V484 H722",
    "M440,378 V440 H620 V458",
    "M200,484 H578",
]

TEXT = {
    "en": {"start": "run", "checks_ok": "checks ok", "pause": "pause / GPU busy", "resume": "resume / GPU free",
           "stop_ctrlc": "stop / Ctrl+C", "stop": "stop", "all_done": "all jobs finished",
           "error_timeouts": "error / 2 timeouts", "error": "error", "resume_new": "resume (new process)",
           "resume_done": "resume --from / --redo-failed", "resume_aborted": "resume",
           "legend_solid": "same process", "legend_dashed": "resume starts a new process",
           "legend_close": "bench close (files stay, never resumed)", "gone": "process gone",
           "gone_sub": "active state, dead process", "title": "Run states"},
    "hu": {"start": "run", "checks_ok": "ellenőrzés ok", "pause": "pause / foglalt GPU", "resume": "resume / szabad GPU",
           "stop_ctrlc": "stop / Ctrl+C", "stop": "stop", "all_done": "minden job kész",
           "error_timeouts": "hiba / 2 timeout", "error": "hiba", "resume_new": "resume (új process)",
           "resume_done": "resume --from / --redo-failed", "resume_aborted": "resume",
           "legend_solid": "ugyanaz a process", "legend_dashed": "a resume új processt indít",
           "legend_close": "bench close (a fájlok maradnak, nincs resume)", "gone": "process gone",
           "gone_sub": "aktív állapot, halott process", "title": "Futási állapotok"},
}


def run_states(lang):
    t = TEXT[lang]
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 570" width="800" height="570" '
        f'role="img" aria-label="{escape(t["title"])}" font-family="Segoe UI, Arial, sans-serif">',
        '<rect width="800" height="570" fill="#ffffff"/>',
        '<defs><marker id="a" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" '
        'orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#495057"/></marker></defs>',
        '<circle cx="16" cy="214" r="6" fill="#212529"/>',
    ]
    for path, dashed, lx, ly, anchor, key in EDGES:
        dash = ' stroke-dasharray="5 4"' if dashed else ""
        # the "aborted" resume edge only joins the dashed bus, so it has no arrow head of its own
        arrow = "" if key == "resume_aborted" else ' marker-end="url(#a)"'
        out.append(f'<path d="{path}" fill="none" stroke="#495057" stroke-width="1.5"{dash}{arrow}/>')
        out.append(f'<text x="{lx}" y="{ly}" text-anchor="{anchor}" font-size="12" fill="#343a40">'
                   f'{escape(t[key])}</text>')
    for path in CLOSE_EDGES:
        out.append(f'<path d="{path}" fill="none" stroke="#7048e8" stroke-width="1.5" marker-end="url(#a)"/>')
    gx, gy = GONE
    out.append(f'<rect x="{gx}" y="{gy}" width="{W}" height="{H}" rx="10" fill="#fff9db" stroke="#f08c00" '
               'stroke-width="1.5" stroke-dasharray="5 4"/>')
    out.append(f'<text x="{gx + W / 2}" y="{gy + 20}" text-anchor="middle" font-size="14" font-weight="600" '
               f'font-family="Consolas, monospace" fill="#212529">{escape(t["gone"])}</text>')
    out.append(f'<text x="{gx + W / 2}" y="{gy + 37}" text-anchor="middle" font-size="10.5" fill="#495057">'
               f'{escape(t["gone_sub"])}</text>')
    for name, (x, y, fill, stroke) in NODES.items():
        out.append(f'<rect x="{x}" y="{y}" width="{W}" height="{H}" rx="10" fill="{fill}" '
                   f'stroke="{stroke}" stroke-width="2"/>')
        out.append(f'<text x="{x + W / 2}" y="{y + H / 2 + 5}" text-anchor="middle" font-size="15" '
                   f'font-weight="600" font-family="Consolas, monospace" fill="#212529">{name}</text>')
    out += [
        '<path d="M20,550 H60" stroke="#495057" stroke-width="1.5"/>',
        f'<text x="68" y="554" font-size="12" fill="#495057">{escape(t["legend_solid"])}</text>',
        '<path d="M200,550 H240" stroke="#495057" stroke-width="1.5" stroke-dasharray="5 4"/>',
        f'<text x="248" y="554" font-size="12" fill="#495057">{escape(t["legend_dashed"])}</text>',
        '<path d="M470,550 H510" stroke="#7048e8" stroke-width="1.5"/>',
        f'<text x="518" y="554" font-size="12" fill="#495057">{escape(t["legend_close"])}</text>',
        "</svg>",
    ]
    return "\n".join(out) + "\n"


# Program structure. Source of truth: the bench/ package, harness/ and the processes in docs/architecture.md.
# Keep it current whenever modules, entry points or external processes change.
STRUCT_TEXT = {
    "en": {"title": "Program structure", "cmd": "bench.cmd", "cli": "bench/cli", "cli_sub": "parsing, formatting",
           "api": "web/ (API, web UI)", "api_sub": "start_web.cmd (launcher)", "core": "bench/core",
           "modules": [("sweep.py", "sweep runner, control"), ("evaluate.py", "sweep evaluation"),
                       ("smoke.py", "helpers, smoke test"), ("progress.py", "progress sink, errors"),
                       ("agent.py", "agent runs, checks"), ("agent_report.py", "agent report"),
                       ("failures.py", "taxonomy, categorizer"),
                       ("results.py", "result format, migration"), ("machine.py", "paths, env fingerprint"),
                       ("models.py", "model registry"), ("runstate.py", "run state, GPU lock"),
                       ("check.py", "machine check"), ("runs.py", "run list, close"),
                       ("sequence.py", "sweep, then agent run"), ("export.py", "data model, export files")],
           "ext": [("harness (Node)", "load-model, app-version, run-tasks"), ("lms.exe", "list, ps, unload, server"),
                   ("REST server", "generation, measurement"), ("nvidia-smi", "VRAM, GPU load")],
           "lms": "LM Studio (application, SDK, models)", "gpu": "GPU",
           "in": "configs/, tasks/ (input)", "outp": "state/, results/, report/ (output)",
           "legend": "dashed box: not finished"},
    "hu": {"title": "A program felépítése", "cmd": "bench.cmd", "cli": "bench/cli", "cli_sub": "feldolgozás, formázás",
           "api": "web/ (API, webes felület)", "api_sub": "start_web.cmd (indító)", "core": "bench/core",
           "modules": [("sweep.py", "sweep futtató, vezérlés"), ("evaluate.py", "sweep kiértékelése"),
                       ("smoke.py", "segédek, smoke teszt"), ("progress.py", "előrehaladás, hibák"),
                       ("agent.py", "agent-futás, ellenőrzés"), ("agent_report.py", "agent riport"),
                       ("failures.py", "taxonómia, kategorizáló"),
                       ("results.py", "eredményformátum, migráció"), ("machine.py", "útvonalak, ujjlenyomat"),
                       ("models.py", "modellregiszter"), ("runstate.py", "futásállapot, GPU-zár"),
                       ("check.py", "gépellenőrzés"), ("runs.py", "futáslista, lezárás"),
                       ("sequence.py", "sweep, majd agent-futás"), ("export.py", "adatmodell, exportfájlok")],
           "ext": [("harness (Node)", "load-model, app-version, run-tasks"), ("lms.exe", "lista, ps, unload, szerver"),
                   ("REST szerver", "generálás, mérés"), ("nvidia-smi", "VRAM, GPU-terhelés")],
           "lms": "LM Studio (alkalmazás, SDK, modellek)", "gpu": "GPU",
           "in": "configs/, tasks/ (bemenet)", "outp": "state/, results/, report/ (kimenet)",
           "legend": "szaggatott doboz: nincs kész"},
}


def _box(x, y, w, h, title, sub=None, fill="#ffffff", stroke="#495057", dashed=False, mono=True):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    font = ' font-family="Consolas, monospace"' if mono else ""
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="{stroke}" '
           f'stroke-width="1.5"{dash}/>']
    ty = y + (17 if sub else h / 2 + 5)
    out.append(f'<text x="{x + w / 2}" y="{ty}" text-anchor="middle" font-size="14" font-weight="600"{font} '
               f'fill="#212529">{escape(title)}</text>')
    if sub:
        out.append(f'<text x="{x + w / 2}" y="{y + 35}" text-anchor="middle" font-size="11" fill="#495057">'
                   f'{escape(sub)}</text>')
    return out


def structure(lang):
    t = STRUCT_TEXT[lang]
    rows = -(-len(t["modules"]) // 4)
    dy = (rows - 2) * 70  # everything below the core box moves down by this much
    h = 550 + dy
    line = 'fill="none" stroke="#495057" stroke-width="1.5"'
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 {h}" width="800" height="{h}" '
        f'role="img" aria-label="{escape(t["title"])}" font-family="Segoe UI, Arial, sans-serif">',
        f'<rect width="800" height="{h}" fill="#ffffff"/>',
        '<defs><marker id="a" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" '
        'orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#495057"/></marker></defs>',
    ]
    out += _box(40, 20, 180, 44, t["cmd"], fill="#e9ecef", stroke="#868e96")
    out += _box(280, 20, 220, 44, t["cli"], t["cli_sub"], fill="#d0ebff", stroke="#1c7ed6")
    out += _box(560, 20, 200, 44, t["api"], t["api_sub"], fill="#ffffff", stroke="#868e96", dashed=True,
                mono=False)
    out.append(f'<path d="M220,42 H276" {line} marker-end="url(#a)"/>')
    out.append(f'<path d="M390,64 V96" {line} marker-end="url(#a)"/>')
    out.append(f'<path d="M560,42 H504" {line} stroke-dasharray="5 4" marker-end="url(#a)"/>')  # web/ runs the CLI
    out.append(f'<rect x="40" y="100" width="720" height="{170 + dy}" rx="12" fill="#f1f8ff" stroke="#1c7ed6" '
               'stroke-width="1.5"/>')
    out.append(f'<text x="56" y="122" font-size="14" font-weight="600" font-family="Consolas, monospace" '
               f'fill="#1c7ed6">{escape(t["core"])}</text>')
    for i, (name, sub) in enumerate(t["modules"]):
        x, y = (56, 228, 400, 572)[i % 4], 136 + 70 * (i // 4)
        out += _box(x, y, 160, 48, name, sub, fill="#ffffff", stroke="#4dabf7")
    for i, (name, sub) in enumerate(t["ext"]):
        x = 40 + i * 185
        out += _box(x, 300 + dy, 165, 48, name, sub, fill="#fff3bf", stroke="#f08c00", mono=False)
        out.append(f'<path d="M{x + 82},{270 + dy} V{296 + dy}" {line} marker-end="url(#a)"/>')
        if i < 3:
            out.append(f'<path d="M{x + 82},{348 + dy} V{376 + dy}" {line} marker-end="url(#a)"/>')
    out.append(f'<path d="M677,{348 + dy} V{376 + dy}" {line} marker-end="url(#a)"/>')
    out += _box(40, 380 + dy, 535, 44, t["lms"], fill="#e9ecef", stroke="#868e96", mono=False)
    out += _box(595, 380 + dy, 165, 44, t["gpu"], fill="#e9ecef", stroke="#868e96", mono=False)
    out += _box(40, 460 + dy, 350, 44, t["in"], fill="#d3f9d8", stroke="#2f9e44")
    out += _box(410, 460 + dy, 350, 44, t["outp"], fill="#d3f9d8", stroke="#2f9e44")
    out.append(f'<path d="M40,{482 + dy} H24 V185 H36" {line} marker-end="url(#a)"/>')
    out.append(f'<path d="M760,185 H780 V{482 + dy} H764" {line} marker-end="url(#a)"/>')
    out += [
        f'<rect x="40" y="{522 + dy}" width="30" height="16" rx="4" fill="#ffffff" stroke="#868e96" '
        'stroke-width="1.5" stroke-dasharray="5 4"/>',
        f'<text x="78" y="{534 + dy}" font-size="12" fill="#495057">{escape(t["legend"])}</text>',
        "</svg>",
    ]
    return "\n".join(out) + "\n"

# Control interface (architecture section 10, agreed in step D). Keep it current with the decisions there.
CONTROL_TEXT = {
    "en": {"title": "Control interface", "cli": "bench CLI", "cli_sub": "text or --json", "web": "Web (React)",
           "web_sub": "steps E and F", "api": "API (FastAPI)", "api_sub": "127.0.0.1, /api/v1",
           "core": "bench/core", "core_sub": "one function = one CLI command = one API route; the API runs the CLI, same JSON",
           "runner": "Runner process", "runner_sub": "python -m bench.cli run / agent run",
           "state": "state/runs/<id>/", "files": ["status.json: state, heartbeat", "control.json: request, source",
                                                  "progress.log: log for the interface", "plan, results, reports",
                                                  "state/active.json: one GPU run"],
           "lms": "harness, lms, LM Studio", "legend": "dashed: later steps"},
    "hu": {"title": "Vezérlő interfész", "cli": "bench CLI", "cli_sub": "szöveg vagy --json", "web": "Web (React)",
           "web_sub": "E és F lépés", "api": "API (FastAPI)", "api_sub": "127.0.0.1, /api/v1",
           "core": "bench/core", "core_sub": "egy függvény = egy CLI-parancs = egy API-útvonal; az API a CLI-t futtatja, azonos JSON",
           "runner": "Futtató folyamat", "runner_sub": "python -m bench.cli run / agent run",
           "state": "state/runs/<id>/", "files": ["status.json: állapot, szívverés", "control.json: kérés, forrás",
                                                  "progress.log: napló a felületnek", "terv, eredmények, riportok",
                                                  "state/active.json: egy GPU-futás"],
           "lms": "harness, lms, LM Studio", "legend": "szaggatott: későbbi lépések"},
}


def control(lang):
    t = CONTROL_TEXT[lang]
    line = 'fill="none" stroke="#495057" stroke-width="1.5"'
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 430" width="800" height="430" '
        f'role="img" aria-label="{escape(t["title"])}" font-family="Segoe UI, Arial, sans-serif">',
        '<rect width="800" height="430" fill="#ffffff"/>',
        '<defs><marker id="a" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" '
        'orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#495057"/></marker></defs>',
    ]
    out += _box(40, 20, 220, 48, t["cli"], t["cli_sub"], fill="#d0ebff", stroke="#1c7ed6")
    out += _box(300, 20, 200, 48, t["web"], t["web_sub"], dashed=True, mono=False, stroke="#868e96")
    out += _box(560, 20, 200, 48, t["api"], t["api_sub"], dashed=True, mono=False, stroke="#868e96")
    out.append(f'<path d="M500,44 H556" {line} stroke-dasharray="5 4" marker-end="url(#a)"/>')
    out += _box(40, 110, 720, 60, t["core"], t["core_sub"], fill="#f1f8ff", stroke="#1c7ed6")
    out.append(f'<path d="M150,68 V106" {line} marker-end="url(#a)"/>')
    out.append(f'<path d="M660,68 V88 H230 V72" {line} stroke-dasharray="5 4" marker-end="url(#a)"/>')  # runs the CLI
    out += _box(40, 220, 340, 48, t["runner"], t["runner_sub"], fill="#fff3bf", stroke="#f08c00", mono=False)
    out.append(f'<path d="M210,170 V216" {line} marker-end="url(#a)"/>')
    out.append('<rect x="440" y="210" width="320" height="150" rx="8" fill="#fff9db" stroke="#f08c00" '
               'stroke-width="1.5"/>')
    out.append(f'<text x="600" y="232" text-anchor="middle" font-size="14" font-weight="600" '
               f'font-family="Consolas, monospace" fill="#212529">{escape(t["state"])}</text>')
    for i, f in enumerate(t["files"]):
        out.append(f'<text x="458" y="{258 + i * 22}" font-size="12" fill="#495057">{escape(f)}</text>')
    out.append(f'<path d="M380,244 H436" {line} marker-end="url(#a)"/>')
    out.append(f'<path d="M600,170 V206" {line} stroke-dasharray="2 3" marker-end="url(#a)"/>')
    out += _box(40, 312, 340, 48, t["lms"], fill="#e9ecef", stroke="#868e96", mono=False)
    out.append(f'<path d="M210,268 V308" {line} marker-end="url(#a)"/>')
    out += [
        '<rect x="40" y="392" width="30" height="16" rx="4" fill="#ffffff" stroke="#868e96" stroke-width="1.5" '
        'stroke-dasharray="5 4"/>',
        f'<text x="78" y="404" font-size="12" fill="#495057">{escape(t["legend"])}</text>',
        "</svg>",
    ]
    return "\n".join(out) + "\n"


# Sequence of a sweep and an agent run (web concept N9, requirements IF-34 to IF-48), agreed 2026-12-03, implemented
# 2026-12-03 (bench/core/sequence.py). Transition numbers T1 to T14 are listed in docs/architecture.md, section 5.
SEQ_NODES = {  # key: (x, y, w, h, fill, stroke, dashed)
    "starting": (60, 50, 190, 44, "#e7f5ff", "#4dabf7", False),
    "sweep": (60, 140, 190, 56, "#d0ebff", "#1c7ed6", False),
    "paused": (300, 50, 170, 56, "#fff3bf", "#f08c00", False),
    "agent": (60, 280, 190, 56, "#d0ebff", "#1c7ed6", False),
    "done": (60, 420, 190, 44, "#d3f9d8", "#2f9e44", False),
    "stopped": (540, 205, 190, 56, "#e9ecef", "#868e96", False),
    "aborted": (540, 340, 190, 56, "#ffe3e3", "#e03131", False),
    "gone": (290, 420, 200, 56, "#fff9db", "#f08c00", True),
    "closed": (540, 470, 190, 44, "#e5dbff", "#7048e8", False),
}
SEQ_EDGES = [  # (path, dashed, colour)
    ("M155,94 V138", False, "#495057"),           # T1
    ("M155,196 V278", False, "#495057"),          # T2
    ("M155,336 V418", False, "#495057"),          # T3
    ("M240,140 L318,108", False, "#495057"),      # T4
    ("M336,106 L252,152", False, "#495057"),      # T5
    ("M250,178 L537,225", False, "#495057"),      # T6
    ("M250,188 L537,355", False, "#495057"),      # T7
    ("M250,300 L537,248", False, "#495057"),      # T8
    ("M250,320 L537,375", False, "#495057"),      # T9
    ("M635,205 V170 H254", True, "#495057"),      # T10
    ("M300,420 V230 L253,195", True, "#495057"),  # T10 from a gone process in the sweep phase (2026-12-03)
    ("M635,396 V468", False, "#7048e8"),          # close from aborted
    ("M730,233 H760 V492 H733", False, "#7048e8"),  # close from stopped
    ("M490,460 L537,482", False, "#7048e8"),      # close from gone
]
SEQ_TEXT = {
    "en": {"title": "Sequence states (sweep, then agent run)", "starting": ("starting", None),
           "sweep": ("running · sweep", "child: sweep run"), "paused": ("paused", "sweep phase only"),
           "agent": ("running · agent", "child: agent run"), "done": ("done", None),
           "stopped": ("stopped", "phase kept"), "aborted": ("aborted", "reason kept"),
           "gone": ("process gone", "any phase, derived"), "closed": ("closed", None),
           "lock": "sweep done, lock kept", "resume": "resume (sweep phase)",
           "legend_solid": "same process", "legend_dashed": "resume starts a new process",
           "legend_close": "bench close"},
    "hu": {"title": "A sorozat állapotai (sweep, majd agent-futás)", "starting": ("starting", None),
           "sweep": ("running · sweep", "gyerek: sweep-futás"), "paused": ("paused", "csak sweep fázisban"),
           "agent": ("running · agent", "gyerek: agent-futás"), "done": ("done", None),
           "stopped": ("stopped", "a fázis megmarad"), "aborted": ("aborted", "az ok megmarad"),
           "gone": ("process gone", "bármely fázis, levezetett"), "closed": ("closed", None),
           "lock": "sweep kész, a zár marad", "resume": "resume (sweep fázis)",
           "legend_solid": "ugyanaz a process", "legend_dashed": "a resume új processt indít",
           "legend_close": "bench close"},
}


def sequence_states(lang):
    t = SEQ_TEXT[lang]
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 560" width="800" height="560" '
        f'role="img" aria-label="{escape(t["title"])}" font-family="Segoe UI, Arial, sans-serif">',
        '<rect width="800" height="560" fill="#ffffff"/>',
        '<defs><marker id="s" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" '
        'orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="context-stroke"/></marker></defs>',
        f'<text x="20" y="28" font-size="15" font-weight="600" fill="#212529">{escape(t["title"])}</text>',
    ]
    for path, dashed, colour in SEQ_EDGES:
        dash = ' stroke-dasharray="5 4"' if dashed else ""
        out.append(f'<path d="{path}" fill="none" stroke="{colour}" stroke-width="1.5"{dash} marker-end="url(#s)"/>')
    out.append(f'<text x="165" y="243" font-size="12" fill="#343a40">{escape(t["lock"])}</text>')
    out.append(f'<text x="420" y="163" text-anchor="middle" font-size="12" fill="#343a40">{escape(t["resume"])}</text>')
    for key, (x, y, w, h, fill, stroke, dashed) in SEQ_NODES.items():
        dash = ' stroke-dasharray="5 4"' if dashed else ""
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" stroke="{stroke}" '
                   f'stroke-width="2"{dash}/>')
        name, sub = t[key]
        ty = y + h / 2 + 5 if sub is None else y + 22
        out.append(f'<text x="{x + w / 2}" y="{ty}" text-anchor="middle" font-size="15" font-weight="600" '
                   f'font-family="Consolas, monospace" fill="#212529">{escape(name)}</text>')
        if sub:
            out.append(f'<text x="{x + w / 2}" y="{y + 42}" text-anchor="middle" font-size="11.5" fill="#495057">'
                       f'{escape(sub)}</text>')
    out += [
        '<path d="M20,540 H60" stroke="#495057" stroke-width="1.5"/>',
        f'<text x="68" y="544" font-size="12" fill="#495057">{escape(t["legend_solid"])}</text>',
        '<path d="M200,540 H240" stroke="#495057" stroke-width="1.5" stroke-dasharray="5 4"/>',
        f'<text x="248" y="544" font-size="12" fill="#495057">{escape(t["legend_dashed"])}</text>',
        '<path d="M470,540 H510" stroke="#7048e8" stroke-width="1.5"/>',
        f'<text x="518" y="544" font-size="12" fill="#495057">{escape(t["legend_close"])}</text>',
        "</svg>",
    ]
    return "\n".join(out) + "\n"


# Web interface (architecture section 11, requirements section 12, agreed 2026-12-03). The server reaches the core only
# through the command line (`bench ... --json`); it reads two state files directly. Keep it current with section 11.
WEB_TEXT = {
    "en": {"title": "Web interface: components and communication",
           "browser": "Browser: web UI (React)", "browser_sub": "web/frontend: Mantine, ECharts, Lucide; en and hu",
           "http": "HTTP and JSON under /api/v1, polling every 3 s",
           "server": "web/server (FastAPI on uvicorn)", "server_sub": "127.0.0.1:8770; Host and Origin check; route table",
           "short": "bench <command> --json", "short_sub": "short command: the server waits for its output",
           "long": "bench run | agent run | sequence | resume", "long_sub": "long run: detached process, outlives the server",
           "core": "bench/core", "core_sub": "the same core functions as for a user at the command line",
           "state": "state/runs/<id>/: status.json, control.json, progress.log   state/active.json: GPU lock",
           "state2": "results/, report/: result rows and reports",
           "direct": "direct read: progress.log, active.json, export files",
           "legend_planned": "dashed arrow: planned (step F: starting long runs)", "legend_read": "dotted: direct file read"},
    "hu": {"title": "Webes felület: komponensek és kommunikáció",
           "browser": "Böngésző: webes felület (React)", "browser_sub": "web/frontend: Mantine, ECharts, Lucide; en és hu",
           "http": "HTTP és JSON a /api/v1 alatt, lekérdezés 3 mp-enként",
           "server": "web/server (FastAPI, uvicornon)", "server_sub": "127.0.0.1:8770; Host- és Origin-ellenőrzés; útvonaltábla",
           "short": "bench <parancs> --json", "short_sub": "rövid parancs: a szerver megvárja a kimenetét",
           "long": "bench run | agent run | sequence | resume", "long_sub": "hosszú futás: leválasztott process, túléli a szervert",
           "core": "bench/core", "core_sub": "ugyanazok a core-függvények, mint parancssori használatkor",
           "state": "state/runs/<id>/: status.json, control.json, progress.log   state/active.json: GPU-zár",
           "state2": "results/, report/: eredménysorok és riportok",
           "direct": "közvetlen olvasás: progress.log, active.json, exportfájlok",
           "legend_planned": "szaggatott nyíl: tervezett (F lépés: hosszú futás indítása)", "legend_read": "pontozott: közvetlen fájlolvasás"},
}


def web_components(lang):
    t = WEB_TEXT[lang]
    line = 'fill="none" stroke="#495057" stroke-width="1.5"'
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 540" width="800" height="540" '
        f'role="img" aria-label="{escape(t["title"])}" font-family="Segoe UI, Arial, sans-serif">',
        '<rect width="800" height="540" fill="#ffffff"/>',
        '<defs><marker id="a" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" '
        'orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#495057"/></marker></defs>',
        f'<text x="20" y="28" font-size="15" font-weight="600" fill="#212529">{escape(t["title"])}</text>',
    ]
    out += _box(180, 48, 440, 48, t["browser"], t["browser_sub"], mono=False, stroke="#1c7ed6")
    out.append(f'<path d="M400,96 V136" {line} marker-end="url(#a)"/>')
    out.append(f'<text x="410" y="121" font-size="11.5" fill="#343a40">{escape(t["http"])}</text>')
    out += _box(180, 140, 440, 48, t["server"], t["server_sub"], mono=False, stroke="#1c7ed6")
    out.append(f'<path d="M290,188 V236" {line} marker-end="url(#a)"/>')
    out.append(f'<path d="M510,188 V236" {line} stroke-dasharray="5 4" marker-end="url(#a)"/>')  # WEB-10, step F
    out += _box(40, 240, 340, 48, t["short"], t["short_sub"], fill="#d0ebff", stroke="#1c7ed6")
    out += _box(420, 240, 340, 48, t["long"], t["long_sub"], fill="#fff3bf", stroke="#f08c00")
    out.append(f'<path d="M210,288 V326" {line} marker-end="url(#a)"/>')
    out.append(f'<path d="M590,288 V326" {line} marker-end="url(#a)"/>')
    out += _box(40, 330, 720, 48, t["core"], t["core_sub"], fill="#f1f8ff", stroke="#1c7ed6")
    out.append(f'<path d="M400,378 V412" {line} marker-end="url(#a)"/>')
    out.append('<rect x="40" y="416" width="720" height="62" rx="8" fill="#fff9db" stroke="#f08c00" '
               'stroke-width="1.5"/>')
    out.append(f'<text x="56" y="440" font-size="12" font-family="Consolas, monospace" fill="#212529">'
               f'{escape(t["state"])}</text>')
    out.append(f'<text x="56" y="464" font-size="12" font-family="Consolas, monospace" fill="#212529">'
               f'{escape(t["state2"])}</text>')
    out.append(f'<path d="M620,164 H782 V447 H764" {line} stroke-dasharray="2 3" marker-end="url(#a)"/>')
    out.append(f'<text x="776" y="208" text-anchor="end" font-size="11.5" fill="#343a40">{escape(t["direct"])}</text>')
    out += [
        '<path d="M40,508 H70" stroke="#495057" stroke-width="1.5" stroke-dasharray="5 4"/>',
        f'<text x="78" y="512" font-size="12" fill="#495057">{escape(t["legend_planned"])}</text>',
        '<path d="M400,508 H440" stroke="#495057" stroke-width="1.5" stroke-dasharray="2 3"/>',
        f'<text x="448" y="512" font-size="12" fill="#495057">{escape(t["legend_read"])}</text>',
        "</svg>",
    ]
    return "\n".join(out) + "\n"


def _sequence_diagram(title, actors, steps, legend):
    """A small sequence diagram. actors: [(name, sub)]; steps: (kind, from, to, label) with kind "msg" (call),
    "reply" (dashed), "read" (dotted, direct file read), "self" (action inside one actor) or "note" (a line of text
    over the whole width; from and to are ignored)."""
    n = len(actors)
    xs = [80 + i * (640 / (n - 1)) for i in range(n)]
    top, dy = 110, 38
    h = top + dy * len(steps) + 70
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 {h}" width="800" height="{h}" '
        f'role="img" aria-label="{escape(title)}" font-family="Segoe UI, Arial, sans-serif">',
        f'<rect width="800" height="{h}" fill="#ffffff"/>',
        '<defs><marker id="q" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" '
        'orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#495057"/></marker></defs>',
        f'<text x="20" y="28" font-size="15" font-weight="600" fill="#212529">{escape(title)}</text>',
    ]
    w = min(150, 640 / (n - 1) - 12)
    for x, (name, sub) in zip(xs, actors):
        out.append(f'<line x1="{x}" y1="86" x2="{x}" y2="{h - 50}" stroke="#adb5bd" stroke-width="1.2" '
                   'stroke-dasharray="4 4"/>')
        out += _box(x - w / 2, 44, w, 42, name, sub, fill="#f1f8ff", stroke="#1c7ed6", mono=False)
    for i, (kind, a, b, label) in enumerate(steps):
        y = top + dy * i + 14
        if kind == "note":
            out.append(f'<rect x="30" y="{y - 15}" width="740" height="22" rx="4" fill="#f8f9fa" stroke="#dee2e6"/>')
            out.append(f'<text x="40" y="{y}" font-size="11.5" font-style="italic" fill="#495057">{escape(label)}</text>')
            continue
        x1 = xs[a]
        if kind == "self":
            out.append(f'<path d="M{x1},{y - 6} H{x1 + 26} V{y + 8} H{x1 + 4}" fill="none" stroke="#495057" '
                       'stroke-width="1.5" marker-end="url(#q)"/>')
            out.append(f'<text x="{x1 + 32}" y="{y + 4}" font-size="11.5" fill="#343a40">{escape(label)}</text>')
            continue
        x2 = xs[b]
        dash = {"msg": "", "reply": ' stroke-dasharray="5 4"', "read": ' stroke-dasharray="2 3"'}[kind]
        end = x2 - 4 if x2 > x1 else x2 + 4
        out.append(f'<path d="M{x1},{y + 6} H{end}" fill="none" stroke="#495057" stroke-width="1.5"{dash} '
                   'marker-end="url(#q)"/>')
        out.append(f'<text x="{min(x1, x2) + 8}" y="{y}" font-size="11.5" fill="#343a40">{escape(label)}</text>')
    lx = 20
    for style, text in legend:
        out.append(f'<path d="M{lx},{h - 22} H{lx + 36}" stroke="#495057" stroke-width="1.5"{style}/>')
        out.append(f'<text x="{lx + 44}" y="{h - 18}" font-size="12" fill="#495057">{escape(text)}</text>')
        lx += 44 + 7 * len(text) + 30
    out.append("</svg>")
    return "\n".join(out) + "\n"


WEB_SEQ_LEGEND = {
    "en": [("", "call"), (' stroke-dasharray="5 4"', "answer"), (' stroke-dasharray="2 3"', "direct file read")],
    "hu": [("", "hívás"), (' stroke-dasharray="5 4"', "válasz"), (' stroke-dasharray="2 3"', "közvetlen fájlolvasás")],
}
WEB_START_TEXT = {
    "en": {"title": "Web interface: starting a long run",
           "actors": [("Browser", "web UI"), ("web/server", "API"), ("bench CLI", "detached process"),
                      ("bench/core", "and state/")],
           "steps": [("msg", 0, 1, "POST /api/v1/runs: grid, models, options"),
                     ("msg", 1, 2, "start detached: python -m bench.cli run … --json"),
                     ("msg", 2, 3, "start_run: plan, GPU lock with its PID"),
                     ("read", 1, 3, "read state/active.json every 0.25 s, at most 10 s"),
                     ("note", 0, 0, "case A: the lock names the PID of the started process"),
                     ("reply", 1, 0, "202: run id"),
                     ("note", 0, 0, "case B: the process ends first (refused, e.g. another run is active)"),
                     ("reply", 2, 1, "error document on stdout, exit code 2"),
                     ("reply", 1, 0, "409: the same error document"),
                     ("note", 0, 0, "the run goes on without the server; the browser follows it by polling"),
                     ("self", 2, 2, "measures; writes status.json, progress.log")]},
    "hu": {"title": "Webes felület: hosszú futás indítása",
           "actors": [("Böngésző", "webes felület"), ("web/server", "API"), ("bench CLI", "leválasztott process"),
                      ("bench/core", "és state/")],
           "steps": [("msg", 0, 1, "POST /api/v1/runs: rács, modellek, opciók"),
                     ("msg", 1, 2, "leválasztott indítás: python -m bench.cli run … --json"),
                     ("msg", 2, 3, "start_run: terv, GPU-zár a PID-jével"),
                     ("read", 1, 3, "state/active.json olvasása 0,25 mp-enként, legfeljebb 10 mp"),
                     ("note", 0, 0, "A eset: a zár az elindított process PID-jét tartalmazza"),
                     ("reply", 1, 0, "202: futásazonosító"),
                     ("note", 0, 0, "B eset: a process előbb kilép (elutasítva, pl. másik futás aktív)"),
                     ("reply", 2, 1, "hibadokumentum a stdouton, kilépési kód 2"),
                     ("reply", 1, 0, "409: ugyanaz a hibadokumentum"),
                     ("note", 0, 0, "a futás a szerver nélkül is megy; a böngésző lekérdezéssel követi"),
                     ("self", 2, 2, "mér; írja: status.json, progress.log")]},
}
WEB_CONTROL_TEXT = {
    "en": {"title": "Web interface: a control request and polling",
           "actors": [("Browser", "web UI"), ("web/server", "API"), ("bench CLI", "short command"),
                      ("state/runs/<id>/", "control, status"), ("Runner", "the running run")],
           "steps": [("msg", 0, 1, "POST /runs/current/pause"),
                     ("msg", 1, 2, "bench pause --source web --json"),
                     ("msg", 2, 3, "control.json: pause, source web"),
                     ("reply", 2, 1, "request JSON, exit 0"),
                     ("reply", 1, 0, "200: the same JSON"),
                     ("read", 4, 3, "reads control.json at its checkpoint"),
                     ("self", 4, 4, "pauses"),
                     ("msg", 4, 3, "status.json: paused"),
                     ("note", 0, 0, "every 3 s while the run view is open:"),
                     ("msg", 0, 1, "GET /runs/current"),
                     ("msg", 1, 2, "bench status --json"),
                     ("read", 2, 3, "status.json, control.json"),
                     ("reply", 2, 1, "status JSON"),
                     ("reply", 1, 0, "state paused, last request from web")]},
    "hu": {"title": "Webes felület: vezérlő kérés és lekérdezés",
           "actors": [("Böngésző", "webes felület"), ("web/server", "API"), ("bench CLI", "rövid parancs"),
                      ("state/runs/<id>/", "control, status"), ("Futtató", "a futó futás")],
           "steps": [("msg", 0, 1, "POST /runs/current/pause"),
                     ("msg", 1, 2, "bench pause --source web --json"),
                     ("msg", 2, 3, "control.json: pause, forrás web"),
                     ("reply", 2, 1, "kérés JSON, kilépés 0"),
                     ("reply", 1, 0, "200: ugyanaz a JSON"),
                     ("read", 4, 3, "olvassa a control.json-t az ellenőrzőpontján"),
                     ("self", 4, 4, "szünetel"),
                     ("msg", 4, 3, "status.json: paused"),
                     ("note", 0, 0, "3 mp-enként, amíg a futás nézete nyitva van:"),
                     ("msg", 0, 1, "GET /runs/current"),
                     ("msg", 1, 2, "bench status --json"),
                     ("read", 2, 3, "status.json, control.json"),
                     ("reply", 2, 1, "állapot JSON"),
                     ("reply", 1, 0, "állapot paused, utolsó kérés a webről")]},
}


# Data products of the core and their consumers (architecture section 12, requirements section 13). Each row pairs a
# core function with the command that gives it out; keep it current when a command or a consumer is added.
FLOW_TEXT = {
    "en": {"title": "Data products of the core and their consumers",
           "heads": ["Sources", "Core (bench/core)", "Command line (bench ...)", "Consumers"],
           "reads": "read by the core", "one": "one function = one command", "writes": "writes (RA)",
           "sources": [("results/", "result rows: sweep, agent", "ok"), ("results/agent/<run>/", "traces of attempts", "ok"),
                       ("state/runs/<id>/", "plan, status, progress", "ok"),
                       ("state/models.json", "registry; own tags", "ok"), ("configs/sampling.json", "sampling profiles", "ok"),
                       ("machine", "nvidia-smi, LM Studio, versions", "ok"),
                       ("task profiles", "config file (AD-01)", "plan"), ("annotations", "pin, label, exclusion (RA)", "write")],
           "rows": [("evaluate.py", "sweep evaluation, Pareto", "bench evaluate --json", "recommendation per model", "ok"),
                    ("agent_report.py, failures.py", "agent report, categories", "bench agent report | show --json",
                     "pass rate, failures, trace", "ok"),
                    ("failures.RULES", "rule texts, English and Hungarian", "bench rules --json", "export, web (IF-65, IF-66)", "ok"),
                    ("runs.py", "run list", "bench runs --json", "annotations in rows: RA-09", "ok/part"),
                    ("annotations", "pin, label, exclusion", "bench runs --pin | --label | --exclude", "RA-01 to RA-08",
                     "write"),
                    ("check.py, machine.py", "machine check, environment", "bench check --json",
                     "environment field (IF-64)", "ok"),
                    ("models.py", "model registry", "bench models list --json", "capabilities, own tags", "ok"),
                    ("export data model", "tables + column metadata", "bench export", "--format, --list-formats (EX)",
                     "ok"),
                    ("overview", "all results minus exclusions", "bench overview", "--explain, --all-data (MO)", "plan"),
                    ("advisor", "task profile -> models", "bench advise", "--profile, --models (AD)", "plan")],
           "cons": [("terminal", "text output", "ok"), ("web server (FastAPI)", "runs bench ... --json (WEB-01)", "ok"),
                    ("web views", "Overview, Evaluate, Attempt, Machine, Models", "ok"),
                    ("new web views", "Export, Annotations, Advisor; Overview entry (WD-01, WD-02)", "plan"),
                    ("export files", "xlsx, csv, md, json (EX)", "ok"),
                    ("LM Studio preset file", "recommended settings (later)", "later"),
                    ("MCP server", "task 28 (later)", "later")],
           "legend": [("ok", "exists"), ("part", "exists; extension planned"), ("plan", "planned (requirements section 13)"),
                      ("write", "writes data (not a reading view of step E)"), ("later", "later, no requirements yet")]},
    "hu": {"title": "A core adattermékei és fogyasztóik",
           "heads": ["Források", "Core (bench/core)", "Parancssor (bench ...)", "Fogyasztók"],
           "reads": "a core olvassa", "one": "egy függvény = egy parancs", "writes": "ír (RA)",
           "sources": [("results/", "eredménysorok: sweep, agent", "ok"), ("results/agent/<run>/", "próbálkozások trace-ei", "ok"),
                       ("state/runs/<id>/", "terv, állapot, napló", "ok"),
                       ("state/models.json", "regiszter; saját címkék", "ok"), ("configs/sampling.json", "mintavételi profilok", "ok"),
                       ("gép", "nvidia-smi, LM Studio, verziók", "ok"),
                       ("feladatprofilok", "konfigurációs fájl (AD-01)", "plan"),
                       ("annotációk", "kitűzés, címke, kizárás (RA)", "write")],
           "rows": [("evaluate.py", "sweep-kiértékelés, Pareto", "bench evaluate --json", "ajánlás modellenként", "ok"),
                    ("agent_report.py, failures.py", "agent-riport, kategóriák", "bench agent report | show --json",
                     "pass rate, hibák, trace", "ok"),
                    ("failures.RULES", "szabályszövegek, angol és magyar", "bench rules --json", "export, web (IF-65, IF-66)", "ok"),
                    ("runs.py", "futáslista", "bench runs --json", "annotációk a sorokban: RA-09", "ok/part"),
                    ("annotációk", "kitűzés, címke, kizárás", "bench runs --pin | --label | --exclude", "RA-01–RA-08",
                     "write"),
                    ("check.py, machine.py", "gépellenőrzés, környezet", "bench check --json",
                     "environment mező (IF-64)", "ok"),
                    ("models.py", "modellregiszter", "bench models list --json", "képességek, saját címkék", "ok"),
                    ("export-adatmodell", "táblák + oszlopleírás", "bench export", "--format, --list-formats (EX)",
                     "ok"),
                    ("modellismertető", "minden eredmény a kizártak nélkül", "bench overview", "--explain, --all-data (MO)",
                     "plan"),
                    ("ajánló", "feladatprofil -> modellek", "bench advise", "--profile, --models (AD)", "plan")],
           "cons": [("terminál", "szöveges kimenet", "ok"), ("webszerver (FastAPI)", "bench ... --json futtatása (WEB-01)", "ok"),
                    ("webes nézetek", "Áttekintés, Kiértékelés, Próbálkozás, Gép, Modellek", "ok"),
                    ("új webes nézetek", "Export, Annotációk, Ajánló; belépő az Áttekintésből (WD-01, WD-02)", "plan"),
                    ("exportfájlok", "xlsx, csv, md, json (EX)", "ok"),
                    ("LM Studio preset fájl", "ajánlott beállítás (később)", "later"),
                    ("MCP-szerver", "28. feladat (később)", "later")],
           "legend": [("ok", "megvan"), ("part", "megvan; bővítés tervezett"), ("plan", "tervezett (követelmények 13. pont)"),
                      ("write", "adatot ír (nem az E lépés olvasó nézete)"), ("later", "később, követelmény még nincs")]},
}
FLOW_STYLE = {"ok": ("#ffffff", "#4dabf7", False), "part": ("#ffffff", "#4dabf7", False),
              "plan": ("#ffffff", "#868e96", True), "write": ("#fff4e6", "#f08c00", True),
              "later": ("#f8f9fa", "#adb5bd", True)}


def _flow_box(x, y, w, h, title, sub, kind):
    fill, stroke, dashed = FLOW_STYLE[kind]
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" fill="{fill}" stroke="{stroke}" '
           f'stroke-width="1.5"{dash}/>',
           f'<text x="{x + 8}" y="{y + 17}" font-size="12" font-weight="600" font-family="Consolas, monospace" '
           f'fill="#212529">{escape(title)}</text>',
           f'<text x="{x + 8}" y="{y + 33}" font-size="10.5" fill="#495057">{escape(sub)}</text>']
    if kind == "part":
        out.append(f'<rect x="{x + w - 14}" y="{y + 6}" width="8" height="8" rx="2" fill="#f59f00"/>')
    return out


def data_flow(lang):
    t = FLOW_TEXT[lang]
    W, H = 1040, 712
    line = 'fill="none" stroke="#495057" stroke-width="1.4"'
    sx, sw, cx, cw, lx, lw, ox, ow = 20, 180, 240, 250, 520, 270, 830, 200
    top, step, bh = 92, 54, 42
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'role="img" aria-label="{escape(t["title"])}" font-family="Segoe UI, Arial, sans-serif">',
        f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
        '<defs><marker id="a" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" '
        'orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#495057"/></marker>'
        '<marker id="o" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" '
        'orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#f08c00"/></marker></defs>',
        f'<text x="20" y="28" font-size="15" font-weight="600" fill="#212529">{escape(t["title"])}</text>',
    ]
    for x, head in zip((sx, cx, lx, ox), t["heads"]):
        out.append(f'<text x="{x}" y="66" font-size="13" font-weight="600" fill="#1c7ed6">{escape(head)}</text>')
    # sources, spread over the height of the rows
    s_step = (step * (len(t["rows"]) - 1)) / (len(t["sources"]) - 1)
    for i, (title, sub, kind) in enumerate(t["sources"]):
        out += _flow_box(sx, top + i * s_step, sw, bh, title, sub, kind)
    # the core reads every source: a bus between the columns
    bus_x = 220
    out.append(f'<path d="M{sx + sw},{top + 21} H{bus_x} V{top + 21 + s_step * 7}" {line}/>')
    for i in range(8):
        out.append(f'<path d="M{sx + sw},{top + 21 + i * s_step} H{bus_x}" {line}/>')
    out.append(f'<path d="M{bus_x},{top + 21 + step * 0} H{cx - 4}" {line} marker-end="url(#a)"/>')
    out.append(f'<text x="{bus_x + 4}" y="{top - 6}" font-size="10.5" fill="#495057">{escape(t["reads"])}</text>')
    for i in range(1, len(t["rows"])):
        out.append(f'<path d="M{bus_x},{top + 21 + i * step} H{cx - 4}" {line} marker-end="url(#a)"/>')
    out.append(f'<path d="M{bus_x},{top + 21} V{top + 21 + step * (len(t["rows"]) - 1)}" {line}/>')
    # core function -> command, one row each
    for i, (c_title, c_sub, l_title, l_sub, kind) in enumerate(t["rows"]):
        y = top + i * step
        c_kind, _, l_kind = kind.partition("/")  # "core/command" when the two differ
        out += _flow_box(cx, y, cw, bh, c_title, c_sub, c_kind)
        out += _flow_box(lx, y, lw, bh, l_title, l_sub, l_kind or c_kind)
        out.append(f'<path d="M{cx + cw},{y + 21} H{lx - 4}" {line} marker-end="url(#a)"/>')
    out.append(f'<text x="{cx + cw + 3}" y="{top - 6}" font-size="10.5" fill="#495057">{escape(t["one"])}</text>')
    # annotations write back into their source
    ay = top + 4 * step + 21
    src_y = top + 7 * s_step + 21
    out.append(f'<path d="M{cx},{ay + 8} H{cx - 10} V{src_y + 30} H{sx + sw / 2} V{src_y + 23}" fill="none" '
               'stroke="#f08c00" stroke-width="1.6" stroke-dasharray="5 4" marker-end="url(#o)"/>')
    out.append(f'<text x="{sx + sw / 2 + 6}" y="{src_y + 44}" font-size="10.5" fill="#d9480f">{escape(t["writes"])}</text>')
    # commands -> consumers through a bus
    cbus = lx + lw + 18
    last = top + step * (len(t["rows"]) - 1) + 21
    for i in range(len(t["rows"])):
        out.append(f'<path d="M{lx + lw},{top + i * step + 21} H{cbus}" {line}/>')
    out.append(f'<path d="M{cbus},{top + 21} V{last}" {line}/>')
    cons_y = [top, top + 62, top + 140, top + 222, top + 318, top + 384, top + 450]
    heights = []
    for i, ((title, sub, kind), y) in enumerate(zip(t["cons"], cons_y)):
        words, rows_, cur = sub.split(" "), [], ""
        for w_ in words:
            if cur and len(cur) + len(w_) + 1 > 30:
                rows_.append(cur)
                cur = w_
            else:
                cur = (cur + " " + w_).strip()
        rows_.append(cur)
        h = bh + 13 * (len(rows_) - 1)
        heights.append(h)
        out += _flow_box(ox, y, ow, h, title, "", kind)
        for k, r in enumerate(rows_):
            out.append(f'<text x="{ox + 8}" y="{y + 33 + 13 * k}" font-size="10.5" fill="#495057">{escape(r)}</text>')
        if i in (0, 1, 4, 5, 6):
            dashed = ' stroke-dasharray="5 4"' if kind in ("plan", "later") else ""
            out.append(f'<path d="M{cbus},{y + 21} H{ox - 4}" {line}{dashed} marker-end="url(#a)"/>')
    out.append(f'<path d="M{cbus},{cons_y[6] + 21} V{last}" {line} stroke-dasharray="5 4"/>')
    out.append(f'<path d="M{ox + 30},{cons_y[1] + heights[1]} V{cons_y[2] - 4}" {line} marker-end="url(#a)"/>')
    out.append(f'<path d="M{ox + 30},{cons_y[2] + heights[2]} V{cons_y[3] - 4}" {line} stroke-dasharray="5 4" '
               'marker-end="url(#a)"/>')
    # legend
    ly = H - 34
    x = 20
    for kind, label in t["legend"]:
        fill, stroke, dashed = FLOW_STYLE[kind]
        dash = ' stroke-dasharray="5 4"' if dashed else ""
        out.append(f'<rect x="{x}" y="{ly}" width="26" height="16" rx="4" fill="{fill}" stroke="{stroke}" '
                   f'stroke-width="1.5"{dash}/>')
        if kind == "part":
            out.append(f'<rect x="{x + 15}" y="{ly + 4}" width="7" height="7" rx="2" fill="#f59f00"/>')
        out.append(f'<text x="{x + 32}" y="{ly + 12}" font-size="11" fill="#495057">{escape(label)}</text>')
        x += 32 + 6 * len(label) + 16
    out.append("</svg>")
    return "\n".join(out) + "\n"


def web_start(lang):
    t = WEB_START_TEXT[lang]
    return _sequence_diagram(t["title"], t["actors"], t["steps"], WEB_SEQ_LEGEND[lang])


def web_control(lang):
    t = WEB_CONTROL_TEXT[lang]
    return _sequence_diagram(t["title"], t["actors"], t["steps"], WEB_SEQ_LEGEND[lang])


TESTING_TEXT = {
    "en": {
        "layers_title": "Test layers and the CI job that runs them",
        "layers": [("Core and CLI tests", "unittest, tests/"),
                   ("Document pairs", "unittest, tests/test_doc_pairs.py"),
                   ("Agent harness", "node --test and tsc, harness/"),
                   ("Web server, parity, fixtures", "unittest, web/tests/"),
                   ("Interface components", "Vitest and tsc, web/frontend/"),
                   ("End to end", "Playwright, web/frontend/e2e/"),
                   ("Live tests", "tests/live_control_test.py")],
        "jobs": [("CI job test", "no GPU, no LM Studio"), ("CI job web", "no GPU, no LM Studio"),
                 ("manual, with GPU", "never in CI, never during a sweep")],
        "chains_title": "Real use and server tests side by side",
        "real": "Real use", "tests": "Server tests",
        "real_chain": [("browser", None), ("web server", None), ("bench", "<command> --json"), ("core", None),
                       ("state files", "and result files")],
        "test_chain": [("test", None), ("web server", None), ("fake_bench.py", None), ("fixture", "web/fixtures/")],
        "rec_title": "Recording the fixtures from the real command line (WEB-53)",
        "temp": "temporary folder", "code": ("tracked code", "bench/, configs/, tasks/, harness/"),
        "prep": ("prepared state", "web/fixtures/prepared/"), "real_bench": ("real bench", "bench ... --json"),
        "writes": ("web/fixtures/*.json", "writes the fixtures"),
        "check": ("--check", "fails on a difference (CI job web)"),
        "hand": ("HAND_WRITTEN", "hand-written fixtures, listed with their reason"),
    },
    "hu": {
        "layers_title": "Tesztrétegek és a CI-feladat, amely futtatja őket",
        "layers": [("Core- és CLI-tesztek", "unittest, tests/"),
                   ("Dokumentumpárok", "unittest, tests/test_doc_pairs.py"),
                   ("Ügynök-harness", "node --test és tsc, harness/"),
                   ("Webszerver, paritás, fixture-ök", "unittest, web/tests/"),
                   ("Felületkomponensek", "Vitest és tsc, web/frontend/"),
                   ("Végponttól végpontig", "Playwright, web/frontend/e2e/"),
                   ("Élő tesztek", "tests/live_control_test.py")],
        "jobs": [("CI test feladat", "nincs GPU, nincs LM Studio"), ("CI web feladat", "nincs GPU, nincs LM Studio"),
                 ("kézi, GPU-val", "soha nem CI-ban, mérés közben sem")],
        "chains_title": "Valódi használat és szervertesztek egymás mellett",
        "real": "Valódi használat", "tests": "Szervertesztek",
        "real_chain": [("böngésző", None), ("webszerver", None), ("bench", "<parancs> --json"), ("core", None),
                       ("állapotfájlok", "és eredményfájlok")],
        "test_chain": [("teszt", None), ("webszerver", None), ("fake_bench.py", None), ("fixture", "web/fixtures/")],
        "rec_title": "A fixture-ök rögzítése a valódi parancssorból (WEB-53)",
        "temp": "ideiglenes mappa", "code": ("követett kód", "bench/, configs/, tasks/, harness/"),
        "prep": ("előkészített állapot", "web/fixtures/prepared/"), "real_bench": ("valódi bench", "bench ... --json"),
        "writes": ("web/fixtures/*.json", "megírja a fixture-öket"),
        "check": ("--check", "eltérésnél elbukik (CI web feladat)"),
        "hand": ("HAND_WRITTEN", "kézzel írt fixture-ök, az okukkal felsorolva"),
    },
}


def _svg_head(w, h, title):
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-label="{escape(title)}" font-family="Segoe UI, Arial, sans-serif">',
        f'<rect width="{w}" height="{h}" fill="#ffffff"/>',
        '<defs><marker id="a" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" '
        'orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#495057"/></marker></defs>',
        f'<text x="20" y="28" font-size="15" font-weight="600" fill="#212529">{escape(title)}</text>',
    ]


def _arrow(x1, y1, x2, y2, dashed=False):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    return (f'<path d="M{x1},{y1} L{x2},{y2}" fill="none" stroke="#495057" stroke-width="1.5"{dash} '
            'marker-end="url(#a)"/>')


def testing_layers(lang):
    t = TESTING_TEXT[lang]
    out = _svg_head(800, 470, t["layers_title"])
    ys = [60 + 58 * i for i in range(7)]
    for y, (name, sub) in zip(ys, t["layers"]):
        out += _box(30, y, 400, 46, name, sub, mono=False, fill="#f1f8ff", stroke="#1c7ed6")
    # jobs: test (layers 0-2), web (layers 3-5), manual (layer 6)
    spans = [(ys[0], ys[2] + 46, "#d0ebff", "#1c7ed6"), (ys[3], ys[5] + 46, "#d3f9d8", "#2f9e44"),
             (ys[6], ys[6] + 46, "#fff3bf", "#f08c00")]
    for (top, bottom, fill, stroke), (name, sub) in zip(spans, t["jobs"]):
        mid = (top + bottom) / 2
        out += _box(520, top, 250, bottom - top, name, sub, mono=False, fill=fill, stroke=stroke) \
            if bottom - top <= 50 else _box_centered(520, top, 250, bottom - top, name, sub, fill, stroke)
    for i, y in enumerate(ys):
        job = 0 if i < 3 else 1 if i < 6 else 2
        top, bottom = spans[job][0], spans[job][1]
        target = min(max(y + 23, top + 12), bottom - 12)
        out.append(_arrow(430, y + 23, 518, target, dashed=(job == 2)))
    out.append("</svg>")
    return "\n".join(out) + "\n"


def _box_centered(x, y, w, h, title, sub, fill, stroke):
    """A tall box with its two lines in the middle."""
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>',
           f'<text x="{x + w / 2}" y="{y + h / 2 - 2}" text-anchor="middle" font-size="14" font-weight="600" '
           f'fill="#212529">{escape(title)}</text>',
           f'<text x="{x + w / 2}" y="{y + h / 2 + 16}" text-anchor="middle" font-size="11" fill="#495057">'
           f'{escape(sub)}</text>']
    return out


def testing_chains(lang):
    t = TESTING_TEXT[lang]
    out = _svg_head(800, 300, t["chains_title"])
    cols = [25 + 152 * i for i in range(5)]
    w = 130
    for label, y, chain in ((t["real"], 62, t["real_chain"]), (t["tests"], 192, t["test_chain"])):
        out.append(f'<text x="25" y="{y}" font-size="13" font-weight="600" fill="#1d4ed8">{escape(label)}</text>')
        for i, (name, sub) in enumerate(chain):
            out += _box(cols[i], y + 12, w, 56, name, sub, mono=name.endswith(".py") or name == "bench",
                        fill="#f1f8ff", stroke="#1c7ed6")
            if i:
                out.append(_arrow(cols[i - 1] + w, y + 40, cols[i] - 2, y + 40))
    out.append("</svg>")
    return "\n".join(out) + "\n"


def testing_recording(lang):
    t = TESTING_TEXT[lang]
    out = _svg_head(800, 470, t["rec_title"])
    out.append('<rect x="20" y="52" width="260" height="206" rx="10" fill="#f8f9fa" stroke="#868e96" '
               'stroke-width="1.5" stroke-dasharray="5 4"/>')
    out.append(f'<text x="34" y="74" font-size="13" font-weight="600" fill="#495057">{escape(t["temp"])}</text>')
    out += _box(35, 88, 230, 56, t["code"][0], t["code"][1], mono=False, fill="#ffffff", stroke="#1c7ed6")
    out += _box(35, 168, 230, 56, t["prep"][0], t["prep"][1], mono=False, fill="#ffffff", stroke="#1c7ed6")
    out += _box(320, 110, 170, 70, t["real_bench"][0], t["real_bench"][1], mono=False, fill="#d0ebff", stroke="#1c7ed6")
    out += _box(530, 110, 230, 70, "record_fixtures.py", "web/tests/", fill="#d0ebff", stroke="#1c7ed6")
    out.append(_arrow(280, 145, 318, 145))
    out.append(_arrow(490, 145, 528, 145))
    out += _box(300, 250, 230, 62, t["writes"][0], t["writes"][1], fill="#d3f9d8", stroke="#2f9e44")
    out += _box(555, 250, 215, 62, t["check"][0], t["check"][1], fill="#ffe3e3", stroke="#e03131")
    out.append(_arrow(600, 180, 440, 248))
    out.append(_arrow(690, 180, 660, 248))
    out += _box(20, 380, 420, 60, t["hand"][0], t["hand"][1], fill="#fff9db", stroke="#f08c00", dashed=True)
    out.append("</svg>")
    return "\n".join(out) + "\n"


PAUSED_BY_TEXT = {
    "en": {"title": "Who paused a run: the field paused_by (IF-74)",
           "running": ("running", "paused_by = null"),
           "machine": ("paused: machine not ready", 'paused_by = "machine"'),
           "request": ("paused: by request", 'paused_by = "request"'),
           "a": "machine not ready: the runner pauses itself", "b": "machine ready again: automatic resume",
           "c": "bench pause", "d": "bench resume", "e": "bench pause: keep paused, checks off",
           "note": "Stopped, done or aborted runs, and agent runs, also give paused_by = null."},
    "hu": {"title": "Ki szüneteltette a futást: a paused_by mező (IF-74)",
           "running": ("running", "paused_by = null"),
           "machine": ("paused: a gép nem kész", 'paused_by = "machine"'),
           "request": ("paused: kérésre", 'paused_by = "request"'),
           "a": "a gép nem kész: a runner maga szünetel", "b": "a gép újra kész: automatikus folytatás",
           "c": "bench pause", "d": "bench resume", "e": "bench pause: tartott szünet, ellenőrzés ki",
           "note": "A stopped, done vagy aborted futás és az agent-futás is paused_by = null értéket ad."},
}


def paused_by_states(lang):
    t = PAUSED_BY_TEXT[lang]
    out = _svg_head(800, 360, t["title"])
    out += _box(30, 140, 190, 70, *t["running"], mono=False, fill="#f1f8ff", stroke="#1c7ed6")
    out += _box(520, 45, 250, 70, *t["machine"], mono=False, fill="#fff3bf", stroke="#f08c00")
    out += _box(520, 235, 250, 70, *t["request"], mono=False, fill="#ffe3e3", stroke="#e03131")
    out.append(_arrow(220, 150, 518, 75))
    out.append(_arrow(518, 100, 222, 170))
    out.append(_arrow(220, 200, 518, 255))
    out.append(_arrow(518, 285, 222, 215))
    out.append(_arrow(645, 115, 645, 233))
    for x, y, key, anchor in ((240, 72, "a", "start"), (225, 192, "b", "start"), (370, 218, "c", "middle"),
                              (370, 272, "d", "middle"), (635, 180, "e", "end")):
        out.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="11" fill="#495057">'
                   f'{escape(t[key])}</text>')
    out.append(f'<text x="20" y="342" font-size="11" fill="#495057">{escape(t["note"])}</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


TAXONOMY_TEXT = {
    "en": {
        "flow_title": "How an agent attempt gets its failure category",
        "inputs": "Inputs", "group": "classify()  (bench/core/failures.py)",
        "in_lines": ["trace events", "task definition", "attempt summary", "pass / fail verdict"],
        "levels": [("1  Structural", "infra > context > truncated > format"),
                   ("2  Behavioural", "the earliest evidence in the trace wins"),
                   ("3  Outcome", "fixed order; only without a level 2 finding")],
        "none": "nothing found: next level",
        "result": "Result",
        "result_lines": [("primary category", "with a subcode"), ("evidence", "event number and rule id"),
                         ("secondary findings", "the other levels' hits"), ("silent or loud", "can the user notice it?"),
                         ("flags", "also on passed attempts")],
        "flow_note": "A passed attempt gets no category, only flags. Everything is a pure function of the trace: no model judges the model.",
        "cat_title": "The 14 failure categories by level",
        "rows": ["Structural: fixed order, always loud", "Behavioural: the earliest evidence in the trace wins",
                 "Outcome: fixed order, only when no behavioural finding"],
        "legend_rule": "decided by the trace structure (rule)", "legend_heur": "depends on text matching (heuristic)",
        "cats": {"infra_error": "harness or environment", "context_overflow": "context was full",
                 "output_truncated": "token budget ran out", "format_invalid": "call not recognized",
                 "no_tool_when_needed": "answered without tool", "wrong_tool": "unknown, decoy, forbidden",
                 "wrong_arguments": "right tool, bad arguments", "unnecessary_tool": "tool was not needed",
                 "loop": "same call / round limit", "incomplete_chain": "stopped mid-chain",
                 "limit_silent": "limit hit, not said", "ignored_tool_error": "tool error ignored",
                 "wrong_result": "right steps, bad answer", "unclassified": "no rule matched"},
        "silent_title": "Silent or loud: can the user notice the failure?",
        "start": ("Failed attempt", "every failure gets this test"),
        "q": ["Structural failure?", "Answer empty, or a question?", "Problem word in the answer?"],
        "qsub": ["harness, context, truncation, format", "the user sees nothing or is asked", "error, limit, not found, unable ..."],
        "loud": ["LOUD", "LOUD", "LOUD"],
        "loudsub": ["the run visibly broke", "the gap is visible", "the answer admits the problem"],
        "silent": ("SILENT", "looks fine, is wrong: the headline number of the report"),
        "yes": "yes", "no": "no",
    },
    "hu": {
        "flow_title": "Hogyan kap hibakategóriát egy agent-próbálkozás",
        "inputs": "Bemenet", "group": "classify()  (bench/core/failures.py)",
        "in_lines": ["trace-események", "feladatdefiníció", "a próbálkozás összegzése", "sikeres / sikertelen ítélet"],
        "levels": [("1  Szerkezeti", "infra > context > truncated > format"),
                   ("2  Viselkedési", "a trace-ben a legkorábbi bizonyíték nyer"),
                   ("3  Kimeneti", "rögzített sorrend; csak 2. szinti találat nélkül")],
        "none": "nincs találat: a következő szint",
        "result": "Eredmény",
        "result_lines": [("elsődleges kategória", "alkóddal"), ("bizonyíték", "eseményszám és szabályazonosító"),
                         ("mellékkategóriák", "a többi szint találatai"), ("csendes vagy hangos", "észreveheti a felhasználó?"),
                         ("jelzők", "a sikeres próbálkozáson is")],
        "flow_note": "A sikeres próbálkozás nem kap kategóriát, csak jelzőket. Minden a trace tiszta függvénye: nem modell ítéli meg a modellt.",
        "cat_title": "A 14 hibakategória szintenként",
        "rows": ["Szerkezeti: rögzített sorrend, mindig hangos", "Viselkedési: a trace-ben a legkorábbi bizonyíték nyer",
                 "Kimeneti: rögzített sorrend, csak ha nincs viselkedési találat"],
        "legend_rule": "a trace szerkezete dönti el (szabály)", "legend_heur": "szövegillesztéstől függ (heurisztikus)",
        "cats": {"infra_error": "harness vagy környezet", "context_overflow": "megtelt a context",
                 "output_truncated": "elfogyott a tokenkeret", "format_invalid": "a hívás nem felismert",
                 "no_tool_when_needed": "tool nélkül válaszolt", "wrong_tool": "ismeretlen, csali, tiltott",
                 "wrong_arguments": "jó tool, rossz argumentum", "unnecessary_tool": "a tool nem kellett",
                 "loop": "ugyanaz a hívás / körkorlát", "incomplete_chain": "a lánc közepén megállt",
                 "limit_silent": "korlát, de nem szól róla", "ignored_tool_error": "tool-hibát elnyelte",
                 "wrong_result": "jó lépések, rossz válasz", "unclassified": "nem illeszkedett szabály"},
        "silent_title": "Csendes vagy hangos: észreveheti a felhasználó a hibát?",
        "start": ("Sikertelen próbálkozás", "minden bukás átmegy ezen a teszten"),
        "q": ["Szerkezeti bukás?", "A válasz üres vagy kérdés?", "Problémaszó van a válaszban?"],
        "qsub": ["harness, context, levágás, formátum", "a felhasználó semmit sem lát, vagy visszakérdeznek", "error, limit, not found, unable ..."],
        "loud": ["HANGOS", "HANGOS", "HANGOS"],
        "loudsub": ["a futás láthatóan elromlott", "a hiány látható", "a válasz bevallja a problémát"],
        "silent": ("CSENDES", "jónak látszik, de rossz: a riport vezető száma"),
        "yes": "igen", "no": "nem",
    },
}


def _label(x, y, text, anchor="middle", size=11, fill="#495057", weight=None):
    w = f' font-weight="{weight}"' if weight else ""
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}"{w} fill="{fill}">{escape(text)}</text>'


def taxonomy_flow(lang):
    t = TAXONOMY_TEXT[lang]
    out = _svg_head(800, 366, t["flow_title"])
    out.append('<rect x="20" y="54" width="190" height="262" rx="10" fill="#f8f9fa" stroke="#868e96" stroke-width="1.5" '
               'stroke-dasharray="5 4"/>')
    out.append(_label(34, 74, t["inputs"], "start", 13, "#495057", 600))
    for i, line in enumerate(t["in_lines"]):
        out += _box(34, 90 + i * 54, 162, 42, line, None, mono=False, fill="#ffffff", stroke="#1c7ed6")
    out.append('<rect x="250" y="54" width="290" height="262" rx="10" fill="#f8f9fa" stroke="#868e96" stroke-width="1.5" '
               'stroke-dasharray="5 4"/>')
    out.append(_label(264, 74, t["group"], "start", 12, "#495057", 600))
    fills = [("#ffe3e3", "#e03131"), ("#fff3bf", "#f08c00"), ("#d0ebff", "#1c7ed6")]
    ys = [86, 160, 234]
    for y, (name, sub), (fill, stroke) in zip(ys, t["levels"], fills):
        out += _box(264, y, 262, 54, name, sub, mono=False, fill=fill, stroke=stroke)
    for y in ys[:2]:
        out.append(_arrow(395, y + 54, 395, y + 72))
        out.append(_label(405, y + 66, t["none"], "start", 10))
    out.append(_arrow(210, 185, 248, 185))
    out.append(_arrow(540, 185, 578, 185))
    out.append('<rect x="580" y="54" width="200" height="262" rx="10" fill="#f8f9fa" stroke="#2f9e44" stroke-width="1.5"/>')
    out.append(_label(594, 74, t["result"], "start", 13, "#2f9e44", 600))
    for i, (name, sub) in enumerate(t["result_lines"]):
        out += _box(592, 86 + i * 46, 176, 40, name, sub, mono=False, fill="#d3f9d8", stroke="#2f9e44")
    out.append(_label(20, 348, t["flow_note"], "start", 11))
    out.append("</svg>")
    return "\n".join(out) + "\n"


def taxonomy_categories(lang):
    import sys
    sys.path.insert(0, str(OUT.parent.parent))
    from bench.core import failures  # the single machine-readable source of the taxonomy
    t = TAXONOMY_TEXT[lang]
    levels = [failures.STRUCTURAL, failures.BEHAVIOURAL, failures.OUTCOME]
    ids = [c for row in levels for c in row]
    assert set(ids) == set(failures.CATEGORIES) == set(t["cats"]), "the diagram is out of step with failures.py"
    out = _svg_head(800, 336, t["cat_title"])
    bw, gap = 124, 6
    for r, (row, label) in enumerate(zip(levels, t["rows"])):
        y = 52 + r * 84
        out.append(_label(13, y + 8, label, "start", 12, "#212529", 600))
        for i, cid in enumerate(row):
            heur = failures.CATEGORIES[cid]["reliability"] == "heuristic"
            x = 13 + i * (bw + gap)
            out.append(f'<rect x="{x}" y="{y + 18}" width="{bw}" height="54" rx="8" '
                       f'fill="{"#fff3bf" if heur else "#f1f8ff"}" stroke="{"#f08c00" if heur else "#1c7ed6"}" '
                       f'stroke-width="1.5"/>')
            out.append(f'<text x="{x + bw / 2}" y="{y + 40}" text-anchor="middle" font-size="10" font-weight="600" '
                       f'font-family="Consolas, monospace" fill="#212529">{escape(cid)}</text>')
            out.append(_label(x + bw / 2, y + 58, t["cats"][cid], "middle", 9.5))
    out.append('<rect x="13" y="304" width="18" height="14" rx="3" fill="#f1f8ff" stroke="#1c7ed6" stroke-width="1.5"/>')
    out.append(_label(38, 316, t["legend_rule"], "start", 11))
    out.append('<rect x="330" y="304" width="18" height="14" rx="3" fill="#fff3bf" stroke="#f08c00" stroke-width="1.5"/>')
    out.append(_label(355, 316, t["legend_heur"], "start", 11))
    out.append("</svg>")
    return "\n".join(out) + "\n"


def taxonomy_silent(lang):
    t = TAXONOMY_TEXT[lang]
    out = _svg_head(800, 452, t["silent_title"])
    out += _box(40, 48, 280, 44, *t["start"], mono=False, fill="#e9ecef", stroke="#868e96")
    qy = [128, 218, 308]
    out.append(_arrow(180, 92, 180, qy[0] - 2))
    for i, y in enumerate(qy):
        out += _box(40, y, 280, 56, t["q"][i], t["qsub"][i], mono=False, fill="#f1f8ff", stroke="#1c7ed6")
        out += _box(470, y, 300, 56, t["loud"][i], t["loudsub"][i], mono=False, fill="#fff3bf", stroke="#f08c00")
        out.append(_arrow(320, y + 28, 468, y + 28))
        out.append(_label(394, y + 20, t["yes"], "middle", 11))
        nxt = qy[i + 1] if i < 2 else 392
        out.append(_arrow(180, y + 56, 180, nxt - 2))
        out.append(_label(190, y + 74, t["no"], "start", 11))
    out += _box(40, 394, 430, 46, *t["silent"], mono=False, fill="#ffe3e3", stroke="#e03131")
    out.append("</svg>")
    return "\n".join(out) + "\n"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for lang, suffix in (("en", ""), ("hu", ".hu")):
        for name, build in (("run_states", run_states), ("structure", structure), ("control", control),
                            ("sequence_states", sequence_states), ("web_components", web_components),
                            ("web_start", web_start), ("web_control", web_control),
                            ("data_flow", data_flow), ("testing_layers", testing_layers),
                            ("testing_chains", testing_chains), ("testing_recording", testing_recording),
                            ("paused_by", paused_by_states), ("taxonomy_flow", taxonomy_flow),
                            ("taxonomy_categories", taxonomy_categories), ("taxonomy_silent", taxonomy_silent)):
            p = OUT / f"{name}{suffix}.svg"
            p.write_text(build(lang), encoding="utf-8")
            print("written", p)


if __name__ == "__main__":
    main()
