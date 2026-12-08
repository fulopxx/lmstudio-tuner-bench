"""Start the web server: python -m web.server [--port 8770] [--dev] [--access-log]

It listens on 127.0.0.1 only (IF-03); there is no option for another address. --dev also accepts requests whose
Origin is the Vite development server (127.0.0.1:5173).

The console gets no line per request unless --access-log is given (WEB-158): a console write blocks while text is
selected in a Windows console, and the views ask every second, so a click into the window would stop the server.
No colour codes either: Windows PowerShell 5.1 shows them as text."""
import argparse

import uvicorn

from .app import PORT, create_app


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m web.server", description=__doc__.splitlines()[0])
    ap.add_argument("--port", type=int, default=PORT, help=f"port on 127.0.0.1 (default {PORT})")
    ap.add_argument("--dev", action="store_true", help="accept requests from the Vite development server")
    ap.add_argument("--access-log", action="store_true", help="write a line per request to the console")
    a = ap.parse_args(argv)
    uvicorn.run(create_app(port=a.port, dev=a.dev), host="127.0.0.1", port=a.port, log_level="info",
                access_log=a.access_log, use_colors=False)


if __name__ == "__main__":
    main()
