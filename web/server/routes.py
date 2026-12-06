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
# The id of an export the server started (WEB-102): the name of its folder below report/web/.
EXPORT_ID = re.compile(r"^[0-9]{8}_[0-9]{6}_[0-9a-f]{6}$")


@dataclass(frozen=True)
class Param:
    """One value a route passes on. `flag` is the command line option, None for a positional argument."""
    name: str
    flag: str | None
    kind: str = "query"          # "path", "query", "body" (a field of the JSON body) or "server" (set by the server)
    type: type = str              # str, int, float or bool (bool: the flag is given when true)
    pattern: re.Pattern | None = ID
    many: bool = False            # a list of values (body only), each checked against the pattern


@dataclass(frozen=True)
class Route:
    method: str
    path: str                     # below PREFIX
    command: tuple[str, ...] | None  # None: a direct file read (architecture section 11.1, decision 2)
    params: tuple[Param, ...] = ()
    step: str = "E"
    timeout_s: float = 60.0
    name: str = ""                # handler name of a direct read
    fixed: tuple[str, ...] = ()   # options passed on every call, e.g. --no-write (WEB-71)


RUN = Param("run", "--run", kind="path", pattern=RUN_ID)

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


def arguments(route: Route, values: dict) -> list[str]:
    """The command line arguments of a route for the given typed values (without --json)."""
    args = [*(route.command or ()), *route.fixed]
    for p in route.params:
        if p.name not in values or values[p.name] is None:
            continue
        v = values[p.name]
        if p.many:
            args += [str(x) for x in v]  # positional values in their order
        elif p.flag is None:
            args.append(str(v))
        elif p.type is bool:
            if v:
                args.append(p.flag)
        else:
            args += [p.flag, str(v)]
    return args
