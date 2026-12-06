"""The export of the Export view (step E8): `bench export` into a folder of the server's own below report/web/, and the
download of its files (WEB-100 to WEB-104; architecture section 11.1, decisions 2 and 11, and section 12).

The core writes every file; the server only chooses the folder, so that two exports never share one (WEB-102), and
reads the files of that folder back for the download, one file as it is or several as one zip (WEB-103)."""
import json
import secrets
import tempfile
import time
import zipfile
from pathlib import Path

from fastapi import Request
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from starlette.concurrency import run_in_threadpool

from .bench_cli import BenchCli, server_error, to_http
from .routes import EXPORT_ID, ParamError, Route, arguments, convert

EXPORT_HEADER = "X-Bench-Export"  # the id of the export, for its download route
ZIP_IN_MEMORY = 32 * 1024 * 1024  # a larger zip is spooled to a temporary file


def new_export_id() -> str:
    """A folder name no earlier export used: the time to the second and six random hex digits (WEB-102)."""
    return time.strftime("%Y%m%d_%H%M%S") + "_" + secrets.token_hex(3)


def body_values(route: Route, body) -> dict:
    """The typed values of the JSON body of an export request; unknown or malformed fields are refused."""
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
        else:
            if not isinstance(raw, str):
                raise ParamError(f"{name}: expected a text")
            values[name] = convert(p, raw)
    if "runs" not in values:
        raise ParamError("runs: at least one run is needed")
    return values


def export_handler(route: Route, cli: BenchCli, root: Path):
    async def export(request: Request) -> Response:
        """WEB-100: runs the export into a new folder of the server and returns the command's manifest unchanged."""
        try:
            if set(request.query_params):
                raise ParamError("unknown parameter: " + ", ".join(sorted(request.query_params)))
            try:
                body = json.loads(await request.body() or b"null")
            except ValueError:
                raise ParamError("the request body must be JSON") from None
            values = body_values(route, body)
        except ParamError as e:
            return JSONResponse(server_error(str(e)), status_code=422)
        export_id = new_export_id()
        folder = root / export_id
        values["out"] = str(folder)
        args = arguments(route, values)
        result = await run_in_threadpool(cli.run, args, route.timeout_s)  # the command may take minutes
        shown = [f"report/web/{export_id}" if a == str(folder) else a for a in args]  # no local path in a message
        status, doc = to_http(result, shown, route.timeout_s)
        if status != 200:
            _remove_empty(folder)
            if result.code is None and folder.is_dir():
                # the time limit ended the command: what it wrote is incomplete, and nothing removes it (the core has
                # no cleanup); the message names the folder without the local path
                doc = server_error(doc["error"]["message"] + f"; the folder report/web/{export_id} may hold "
                                   "incomplete files")
            return JSONResponse(doc, status_code=status)
        return JSONResponse(doc, headers={EXPORT_HEADER: export_id})
    return export


def download_handler(root: Path):
    def download(request: Request) -> Response:
        """WEB-103, WEB-104: the files of one export the server started, never a file outside its folder."""
        if set(request.query_params):
            return JSONResponse(server_error("unknown parameter: " + ", ".join(sorted(request.query_params))),
                                status_code=422)
        export_id = request.path_params["export"]
        files = export_files(root, export_id)
        if not files:
            return JSONResponse(server_error(f"no export {export_id}"), status_code=404)
        if len(files) == 1:
            return FileResponse(files[0], filename=files[0].name)
        spool = tempfile.SpooledTemporaryFile(max_size=ZIP_IN_MEMORY)
        with zipfile.ZipFile(spool, "w", zipfile.ZIP_DEFLATED) as z:
            for f in files:
                z.write(f, arcname=f.name)
        size = spool.tell()
        spool.seek(0)

        def chunks():
            try:
                while block := spool.read(64 * 1024):
                    yield block
            finally:
                spool.close()
        name = f"bench-export_{export_id}.zip"
        return StreamingResponse(chunks(), media_type="application/zip",
                                 headers={"Content-Disposition": f'attachment; filename="{name}"',
                                          "Content-Length": str(size)})
    return download


def export_files(root: Path, export_id: str) -> list[Path]:
    """The regular files directly in the folder of an export, sorted by name; [] for an id that names none (WEB-104).
    Links are left out, so nothing outside the folder can be reached through one."""
    if not EXPORT_ID.fullmatch(export_id):
        return []
    folder = root / export_id
    if folder.is_symlink() or not folder.is_dir():
        return []
    root_resolved = root.resolve()
    files = []
    for f in sorted(folder.iterdir()):
        if f.is_symlink() or not f.is_file():
            continue
        if f.resolve().parent != root_resolved / export_id:
            continue
        files.append(f)
    return files


def _remove_empty(folder: Path) -> None:
    """A refused export leaves no folder behind; a folder with files in it is kept (never delete what the core wrote)."""
    try:
        if folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()
    except OSError:
        pass

