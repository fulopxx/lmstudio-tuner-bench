# Web interface

[Magyar](README.hu.md)

The web interface of lmstudio-tuner-bench (roadmap steps E and F; design: [architecture](../docs/architecture.md),
section 11, requirements: [requirements](../docs/requirements.md), section 12). It is a thin layer: the server answers
every route by running the `bench` command line with `--json`, so the interface can do no more than the command line.
It listens on `127.0.0.1` only.

## Install

The dependencies are pinned; install them yourself.

Server (Python, in its own virtual environment; the core needs none of these packages):

```powershell
python -m venv web\.venv
web\.venv\Scripts\python -m pip install -r web\server\requirements.txt
```

Interface (Node.js 24 or newer, without install scripts):

```powershell
cd web\frontend
npm.cmd ci --ignore-scripts
```

## Run

Built interface and server on <http://127.0.0.1:8770>:

```powershell
cd web\frontend; npm.cmd run build; cd ..\..
web\.venv\Scripts\python -m web.server
```

The console shows no line per request (`--access-log` turns them on): while text is selected in a Windows console
window, every write to it waits, so with a line per request a click into the window would stop the server. If the
window title starts with "Select", press Esc.

During development, the server with `--dev` and the Vite development server on <http://127.0.0.1:5173>, which passes
`/api` to the server:

```powershell
web\.venv\Scripts\python -m web.server --dev
cd web\frontend; npm.cmd run dev
```

The server of a worktree can show the runs of another checkout: `BENCH_WEB_CLI` names its command line as a JSON
list, and `BENCH_WEB_STATE` its `state` folder, from which the logs are read. Both must belong to the same checkout.

## Tests

```powershell
web\.venv\Scripts\python -m unittest discover -s web/tests -t .
cd web\frontend; npm.cmd run typecheck; npm.cmd test
```

The end-to-end tests open the built interface in a browser, with the server on port 8771 and the fake command
line (`docs/testing.md`, section 4.7). They need the Chromium pinned with Playwright once per Playwright version, and
Google Chrome for the second browser; not during a measurement:

```powershell
cd web\frontend; npx.cmd playwright install chromium
npm.cmd run e2e
```

After a change of the route table or of the commands of `bench`, write the interface coverage again
(`docs/interface_coverage.md`, WEB-55); a test fails while it is out of date or an option is not classified in
`web/coverage.py` (WEB-56):

```powershell
python -m web.coverage
```

The server tests use a fake command line (`web/tests/fake_bench.py`) that answers from the documents in
`web/fixtures/`; they need no GPU and no LM Studio.
