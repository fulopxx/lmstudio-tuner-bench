"""The FastAPI application (architecture section 11): routes built from the route table, the request checks of
WEB-20 to WEB-22, the direct log read of WEB-08 and the built interface of WEB-46."""
import hashlib
import json
import os
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException as StarletteHTTPException

from .bench_cli import REPO, SCHEMA_VERSION, BenchCli, server_error, to_http
from .exports import download_handler, export_handler
from .routes import PREFIX, ROUTES, RUN_ID, ParamError, Route, arguments, body_values, convert
from .spawn import RUNTIME, Spawner

PORT = 8770
DEV_ORIGINS = ("http://127.0.0.1:5173", "http://localhost:5173")  # the Vite development server (--dev)
LOG_CHUNK = 256 * 1024  # bytes per log answer at most
UNSAFE = ("POST", "PUT", "PATCH", "DELETE")
# The state folder whose logs are read, when the command line of BENCH_WEB_CLI belongs to another checkout (development
# only: the server of a worktree showing the runs of the main checkout). It must name the state folder of that command
# line, otherwise the log and the other documents come from different places.
ENV_STATE = "BENCH_WEB_STATE"
BUILD_HEADER = "X-Bench-Web-Build"


class BuildId:
    """WEB-74: the id of the built interface the server serves: a short hash of dist/index.html, which names the
    hashed assets of its build. Read again when the file changes, so a rebuild under a running server is seen too.
    None without a build (development with the Vite server)."""

    def __init__(self, index: Path):
        self.index = index
        self._key: tuple[int, int] | None = None
        self._value: str | None = None

    def value(self) -> str | None:
        try:
            st = self.index.stat()
        except OSError:
            return None
        key = (st.st_mtime_ns, st.st_size)
        if key != self._key:
            self._value = hashlib.sha256(self.index.read_bytes()).hexdigest()[:16]
            self._key = key
        return self._value


def default_state_dir() -> Path:
    value = os.environ.get(ENV_STATE)
    return Path(value) if value else REPO / "state"


def create_app(cli: BenchCli | None = None, state_dir: Path | None = None, port: int = PORT, dev: bool = False,
               dist: Path | None = None, export_dir: Path | None = None, runtime: Path | None = None) -> FastAPI:
    cli = cli or BenchCli()
    state_dir = state_dir or default_state_dir()
    dist = dist if dist is not None else REPO / "web" / "frontend" / "dist"
    export_dir = export_dir or REPO / "report" / "web"  # WEB-102: the folders of the exports the server starts
    hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
    origins = {f"http://{h}" for h in hosts} | (set(DEV_ORIGINS) if dev else set())

    app = FastAPI(title="lmstudio-tuner-bench", docs_url=None, redoc_url=None, openapi_url=None)
    build = BuildId(dist / "index.html")

    @app.middleware("http")
    async def check_request(request: Request, call_next):
        # WEB-20: only the server's own address; WEB-21: no unsafe request from a foreign page
        if request.headers.get("host", "") not in hosts:
            return JSONResponse(server_error("refused: unknown Host header"), status_code=403)
        origin = request.headers.get("origin")
        if request.method in UNSAFE and origin is not None and origin not in origins:
            return JSONResponse(server_error("refused: foreign Origin header"), status_code=403)
        response = await call_next(request)  # WEB-22: no CORS middleware, so no CORS headers
        build_id = build.value()
        if build_id and request.url.path.startswith(PREFIX + "/"):
            response.headers[BUILD_HEADER] = build_id  # WEB-74: the page compares it with its own (WEB-75)
        return response

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException):
        return JSONResponse(server_error(str(exc.detail)), status_code=exc.status_code)

    spawner = Spawner(cli, state_dir, runtime=runtime or RUNTIME)
    for route in ROUTES:
        if route.name == "log":
            handler = _log_handler(state_dir)
        elif route.name == "export":
            handler = export_handler(route, cli, export_dir)
        elif route.name == "download":
            handler = download_handler(export_dir)
        elif route.method == "POST":
            handler = _post_handler(route, cli, spawner if route.name == "spawn" else None)
        else:
            handler = _cli_handler(route, cli)
        app.add_api_route(PREFIX + route.path, handler, methods=[route.method], name=route.path)

    @app.api_route(PREFIX + "/{rest:path}", methods=["GET", *UNSAFE])
    async def unknown_route(rest: str):
        return JSONResponse(server_error(f"no route {PREFIX}/{rest}"), status_code=404)

    if dist.is_dir():
        _serve_dist(app, dist.resolve())
    return app


def _values(route: Route, request: Request) -> dict:
    """The typed values of the path and query parameters of a request; unknown query parameters are refused."""
    known = {p.name for p in route.params if p.kind == "query"}
    unknown = sorted(set(request.query_params) - known)
    if unknown:
        raise ParamError(f"unknown parameter: {', '.join(unknown)}")
    values = {}
    for p in route.params:
        raw = request.path_params.get(p.name) if p.kind == "path" else request.query_params.get(p.name)
        if raw is not None:
            values[p.name] = convert(p, raw)
    return values


def _cli_handler(route: Route, cli: BenchCli):
    def handler(request: Request) -> Response:  # sync: FastAPI runs it in a worker thread
        try:
            args = arguments(route, _values(route, request))
        except ParamError as e:
            return JSONResponse(server_error(str(e)), status_code=422)
        status, body = to_http(cli.run(args, route.timeout_s), args, route.timeout_s)
        return JSONResponse(body, status_code=status)
    handler.__name__ = "route_" + "_".join(route.command or ("read",))
    return handler


def _post_handler(route: Route, cli: BenchCli, spawner: Spawner | None):
    async def handler(request: Request) -> Response:
        """A POST route of step F: the values of the path and of the JSON body; a long run starts detached (WEB-10,
        WEB-11), every other command runs and is waited for."""
        try:
            if set(request.query_params):
                raise ParamError("unknown parameter: " + ", ".join(sorted(request.query_params)))
            try:
                body = json.loads(await request.body() or b"null")
            except ValueError:
                raise ParamError("the request body must be JSON") from None
            values = {p.name: convert(p, request.path_params[p.name]) for p in route.params if p.kind == "path"}
            values.update(body_values(route, body))
            args = arguments(route, values)
        except ParamError as e:
            return JSONResponse(server_error(str(e)), status_code=422)
        if spawner is not None:
            status, doc = await run_in_threadpool(spawner.start, args)
        else:
            result = await run_in_threadpool(cli.run, args, route.timeout_s)
            status, doc = to_http(result, args, route.timeout_s)
        return JSONResponse(doc, status_code=status)
    handler.__name__ = "route_" + "_".join(route.command or ("post",)) + ("_spawn" if spawner else "")
    return handler


def _log_handler(state_dir: Path):
    def log(request: Request) -> Response:
        """WEB-08: the complete lines of a run's progress.log from a byte offset, and the offset after them."""
        run = request.path_params["run"]
        try:
            unknown = sorted(set(request.query_params) - {"offset"})
            if unknown:
                raise ParamError(f"unknown parameter: {', '.join(unknown)}")
            if not RUN_ID.fullmatch(run):  # fullmatch: no trailing newline either
                raise ParamError("run: not a valid value")
            offset = int(request.query_params.get("offset", "0"))
            if offset < 0:
                raise ParamError("offset: must not be negative")
        except (ParamError, ValueError) as e:
            return JSONResponse(server_error(str(e) if isinstance(e, ParamError) else "offset: expected a number"),
                                status_code=422)
        path = state_dir / "runs" / run / "progress.log"
        if not path.is_file():
            return JSONResponse(server_error(f"run {run} has no log"), status_code=404)
        with path.open("rb") as f:  # read only
            size = f.seek(0, 2)
            offset = min(offset, size)
            f.seek(offset)
            data = f.read(LOG_CHUNK)
        end = data.rfind(b"\n") + 1  # complete lines only; a line being written comes with the next call
        if end == 0 and len(data) == LOG_CHUNK:
            end = len(data)  # one line longer than the chunk: pass it on in parts
        lines = data[:end].decode("utf-8", errors="replace").splitlines()
        return JSONResponse({"schema_version": SCHEMA_VERSION, "run": run, "offset": offset + end,
                             "size": size, "lines": lines})
    return log


# WEB-172: the types of the served interface from a fixed table, not from mimetypes, which reads the Windows registry
# (a machine with HKCR\.js set to text/plain got a white page: the browser refuses a module script of that type)
DIST_TYPES = {
    ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
    ".mjs": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".json": "application/json",
    ".svg": "image/svg+xml", ".wasm": "application/wasm", ".woff2": "font/woff2", ".woff": "font/woff",
    ".ttf": "font/ttf", ".png": "image/png", ".ico": "image/x-icon", ".txt": "text/plain; charset=utf-8",
    ".map": "application/json",
}


def dist_type(path: Path) -> str:
    return DIST_TYPES.get(path.suffix.lower(), "application/octet-stream")


def _serve_dist(app: FastAPI, dist: Path) -> None:
    """WEB-46: the built interface; every other address gets index.html, so the interface's own routes work.

    index.html names the hashed assets of the current build, so the browser must ask for it again every time (no-cache);
    otherwise a rebuilt interface is not seen until the cache expires. The hashed assets may be cached."""
    index = dist / "index.html"
    no_cache = {"Cache-Control": "no-cache"}

    @app.get("/{path:path}", include_in_schema=False)
    async def interface(path: str):
        target = (dist / path).resolve()
        if path and target.is_file() and target.is_relative_to(dist) and target != index:
            return FileResponse(target, media_type=dist_type(target))
        return FileResponse(index, headers=no_cache, media_type=dist_type(index))
