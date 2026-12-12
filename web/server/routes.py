"""The route table (WEB-03, WEB-54): every API route with the command it runs and the options it passes. The server
builds its routes from this table, the parity test checks it against `bench commands --json` (WEB-04), and the
coverage document is generated from it (WEB-55). Architecture section 11.4 lists the same routes."""
import math
import re
from dataclasses import dataclass

PREFIX = "/api/v1"

# An identifier given to the command line (run id, attempt id, task set, model key): no leading "-" or ".", so a
# value can never be read as an option or a relative path.
ID = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.:/@-]{0,127}$")
# A run id (WEB-64): also the name of a folder under state/runs, so only the characters the core accepts for
# `bench status --run` (letters, digits, "_" and "-"), at most 64 of them: no ".", "/" or ":" can reach a file path.
# Not "-" first, as for ID: a positional run id must never be read as an option.
RUN_ID = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_-]{0,63}$")
# A capability filter of --where, e.g. "tool_use,!vision" or "architecture=qwen3".
WHERE = re.compile(r"^[A-Za-z0-9_!][A-Za-z0-9_!=.,:/-]{0,255}$")
# A grid or task set file as `bench grids` and `bench agent tasks` list it: relative to the program folder
# ("configs/quick.json") or absolute, also with a Windows drive, backslashes and spaces ("F:\bench\tasks\m1.json").
# Not "-" or "." first, as for ID; one line; passed as one argument, never through a shell (step F2).
FILE = re.compile(r"^(?:[A-Za-z]:[\\/]|[A-Za-z0-9_/\\])[A-Za-z0-9_.:/\\ ()@+-]{0,259}$")
# The id of an export the server started (WEB-102): the name of its folder below report/web/.
EXPORT_ID = re.compile(r"^[0-9]{8}_[0-9]{6}_[0-9a-f]{6}$")
# The reason of `bench close`: one line of text, not starting with "-" (it would be read as an option).
REASON = re.compile(r"^[^-\r\n][^\r\n]{0,199}$")


@dataclass(frozen=True)
class Param:
    """One value a route passes on. `flag` is the command line option, None for a positional argument."""
    name: str
    flag: str | None
    kind: str = "query"          # "path", "query", "body" (a field of the JSON body) or "server" (set by the server)
    type: type = str              # str, int, float or bool (bool: the flag is given when true)
    pattern: re.Pattern | None = ID
    many: bool = False            # a list of values (body only), each checked against the pattern; with a flag the
                                  # values are joined with "," (e.g. --models a,b), without one they are positional


@dataclass(frozen=True)
class Route:
    method: str
    path: str                     # below PREFIX
    command: tuple[str, ...] | None  # None: a direct file read (architecture section 11.1, decision 2)
    params: tuple[Param, ...] = ()
    step: str = "E"
    timeout_s: float = 60.0
    name: str = ""                # handler name of a direct read, an export or a detached start ("spawn")
    fixed: tuple[str, ...] = ()   # arguments passed on every call, e.g. --no-write (WEB-71) or --source web (WEB-119)


RUN = Param("run", "--run", kind="path", pattern=RUN_ID)
WEB = ("--source", "web")  # WEB-119: every pause, stop and resume of the server shows the web as its source


def _body(name: str, flag: str, type_=str, pattern=ID, many=False) -> Param:
    return Param(name, flag, kind="body", type=type_, pattern=None if type_ is not str else pattern, many=many)


# The options of the three starts (step F, WEB-121 to WEB-125): every option of `bench run`, `bench agent run` and
# `bench sequence` except --dry-run (a fixed argument of the plan routes), --json (added by the adapter) and
# --scripted / --agent-scripted (WEB-12). The coverage test fails on an option of these commands that is neither here
# nor classified (WEB-56).
SWEEP_OPTIONS = (
    _body("grid", "--grid", pattern=FILE), _body("models", "--models", many=True), _body("where", "--where", pattern=WHERE),
    _body("repeats", "--repeats", int), _body("gen_tokens", "--gen-tokens", int),
    _body("prompt_lines", "--prompt-lines", int), _body("load_timeout", "--load-timeout", int),
    _body("gen_timeout", "--gen-timeout", int), _body("min_free_mib", "--min-free-mib", int),
    _body("max_util", "--max-util", int), _body("busy_retry", "--busy-retry", int),
)


def _agent_options(prefix: str = "") -> tuple[Param, ...]:
    """The options of `bench agent run`; with prefix "agent", those of the agent part of `bench sequence`."""
    n = (lambda s: f"{prefix}_{s}") if prefix else (lambda s: s)
    f = (lambda s: f"--{prefix}-{s}") if prefix else (lambda s: f"--{s}")
    return (
        _body(n("model"), f("model")), _body(n("models"), f("models"), many=True),
        _body(n("where"), f("where"), pattern=WHERE), _body(n("tasks"), f("tasks"), pattern=FILE),
        _body(n("only"), f("only"), many=True), _body(n("repeats"), f("repeats"), int),
        _body(n("context"), f("context"), int), _body(n("offload"), f("offload"), float),
        _body(n("threads"), f("threads"), int), _body(n("temperature"), f("temperature"), float),
        _body(n("load_timeout"), f("load-timeout"), int), _body(n("run_timeout"), f("run-timeout"), int),
        _body(n("min_free_mib"), f("min-free-mib"), int), _body(n("max_util"), f("max-util"), int),
        _body(n("busy_retry"), f("busy-retry"), int),
    )


AGENT_OPTIONS = _agent_options()
SEQUENCE_OPTIONS = SWEEP_OPTIONS + _agent_options("agent")

ROUTES: tuple[Route, ...] = (
    Route("GET", "/runs", ("runs",)),
    Route("GET", "/runs/current", ("status",), (Param("jobs", "--jobs", type=bool, pattern=None),)),
    Route("GET", "/runs/{run}/status", ("status",), (RUN, Param("jobs", "--jobs", type=bool, pattern=None))),
    Route("GET", "/runs/{run}/log", None, (Param("run", None, kind="path", pattern=RUN_ID),
                                           Param("offset", None, type=int, pattern=None)), name="log"),
    Route("GET", "/runs/{run}/evaluation", ("evaluate",),
          (RUN, Param("in_tokens", "--in-tokens", type=int, pattern=None),
           Param("out_tokens", "--out-tokens", type=int, pattern=None)), fixed=("--no-write",)),
    Route("GET", "/agent-runs/{run}/report", ("agent", "report"),
          (RUN, Param("tasks", "--tasks"), Param("k", "--k", type=int, pattern=None),
           Param("reliable", "--reliable", type=float, pattern=None)), timeout_s=120.0, fixed=("--no-write",)),
    Route("GET", "/agent-runs/{run}/attempts/{attempt}", ("agent", "show"),
          (Param("run", None, kind="path", pattern=RUN_ID), Param("attempt", None, kind="path"),
           Param("model", "--model"))),
    Route("GET", "/machine/check", ("check",),
          (Param("min_free_mib", "--min-free-mib", type=int, pattern=None),
           Param("max_util", "--max-util", type=int, pattern=None))),
    Route("GET", "/models", ("models", "list"),
          (Param("where", "--where", pattern=WHERE), Param("new", "--new", type=int, pattern=None))),
    Route("GET", "/task-sets", ("agent", "tasks")),
    Route("GET", "/task-sets/{name}", ("agent", "tasks"), (Param("name", None, kind="path"),)),
    Route("GET", "/grids", ("grids",)),
    Route("GET", "/commands", ("commands",)),
    Route("GET", "/rules", ("rules",)),  # the rule texts in English and Hungarian (IF-66, WEB-117)
    # the export (step E8; WEB-100 to WEB-104): the formats, the export into a folder of the server, its download
    Route("GET", "/exports/formats", ("export",), fixed=("--list-formats",)),
    Route("POST", "/exports", ("export",),
          (Param("runs", None, kind="body", pattern=RUN_ID, many=True),
           Param("format", "--format", kind="body"),
           Param("lang", "--lang", kind="body"),
           Param("with_events", "--with-events", kind="body", type=bool, pattern=None),
           Param("out", "--out", kind="server", pattern=None)),
          timeout_s=300.0, name="export"),
    Route("GET", "/exports/{export}/download", None,
          (Param("export", None, kind="path", pattern=EXPORT_ID),), name="download"),
    # step F: the plans (--dry-run, WEB-125), the detached starts (WEB-10, WEB-11), the control requests (WEB-119)
    Route("POST", "/plans", ("run",), SWEEP_OPTIONS, step="F", fixed=("--dry-run",)),
    Route("POST", "/agent-plans", ("agent", "run"), AGENT_OPTIONS, step="F", fixed=("--dry-run",)),
    Route("POST", "/sequence-plans", ("sequence",), SEQUENCE_OPTIONS, step="F", fixed=("--dry-run",)),
    Route("POST", "/runs", ("run",), SWEEP_OPTIONS, step="F", name="spawn"),
    Route("POST", "/agent-runs", ("agent", "run"), AGENT_OPTIONS, step="F", name="spawn"),
    Route("POST", "/sequences", ("sequence",), SEQUENCE_OPTIONS, step="F", name="spawn"),
    Route("POST", "/runs/{run}/resume", ("resume",),
          (RUN, _body("from_job", "--from", int), _body("redo_failed", "--redo-failed", bool),
           _body("allow_env_change", "--allow-env-change", bool)), step="F", name="spawn", fixed=WEB),
    Route("POST", "/runs/current/pause", ("pause",), (_body("now", "--now", bool),), step="F", timeout_s=30.0,
          fixed=WEB),
    Route("POST", "/runs/current/stop", ("stop",), (_body("now", "--now", bool),), step="F", timeout_s=30.0,
          fixed=WEB),
    Route("POST", "/runs/{run}/close", ("close",),
          (Param("run", None, kind="path", pattern=RUN_ID), _body("reason", "--reason", pattern=REASON)), step="F",
          timeout_s=30.0),
    Route("POST", "/models/refresh", ("models", "refresh"), step="F", timeout_s=120.0),
)


class ParamError(ValueError):
    pass


def convert(param: Param, raw: str):
    """The typed value of one request parameter, or ParamError."""
    if param.type is bool:
        if raw.lower() in ("1", "true", "yes"):
            return True
        if raw.lower() in ("0", "false", "no", ""):
            return False
        raise ParamError(f"{param.name}: expected true or false")
    if param.type in (int, float):
        try:
            value = param.type(raw)
        except ValueError:
            raise ParamError(f"{param.name}: expected a number") from None
        if not math.isfinite(value) or value < 0:
            raise ParamError(f"{param.name}: must be a finite number, not negative")
        return value
    # fullmatch, not match: "$" would also accept a trailing newline ("abc%0A")
    if param.pattern is not None and not param.pattern.fullmatch(raw):
        raise ParamError(f"{param.name}: not a valid value")
    return raw


def body_values(route: Route, body) -> dict:
    """The typed values of the JSON body of a POST request; unknown or malformed fields are refused (ParamError)."""
    if body is None:
        body = {}
    if not isinstance(body, dict):
        raise ParamError("the request body must be a JSON object")
    known = {p.name: p for p in route.params if p.kind == "body"}
    unknown = sorted(set(body) - set(known))
    if unknown:
        raise ParamError(f"unknown parameter: {', '.join(unknown)}")
    values = {}
    for name, p in known.items():
        raw = body.get(name)
        if raw is None:
            continue
        if p.many:
            if not isinstance(raw, list) or not raw or not all(isinstance(x, str) for x in raw):
                raise ParamError(f"{name}: expected a list of at least one text")
            values[name] = [convert(p, x) for x in raw]
        elif p.type is bool:
            if not isinstance(raw, bool):
                raise ParamError(f"{name}: expected true or false")
            values[name] = raw
        elif p.type in (int, float):
            if isinstance(raw, bool) or not isinstance(raw, (int, float)) or (p.type is int and not isinstance(raw, int)):
                raise ParamError(f"{name}: expected {'a whole number' if p.type is int else 'a number'}")
            if not math.isfinite(raw) or raw < 0:
                raise ParamError(f"{name}: must be a finite number, not negative")
            values[name] = raw
        else:
            if not isinstance(raw, str):
                raise ParamError(f"{name}: expected a text")
            values[name] = convert(p, raw)
    return values


def arguments(route: Route, values: dict) -> list[str]:
    """The command line arguments of a route for the given typed values (without --json)."""
    args = [*(route.command or ()), *route.fixed]
    for p in route.params:
        if p.name not in values or values[p.name] is None:
            continue
        v = values[p.name]
        if p.many and p.flag is not None:
            args += [p.flag, ",".join(str(x) for x in v)]  # e.g. --models a,b
        elif p.many:
            args += [str(x) for x in v]  # positional values in their order
        elif p.flag is None:
            args.append(str(v))
        elif p.type is bool:
            if v:
                args.append(p.flag)
        else:
            args += [p.flag, str(v)]
    return args
