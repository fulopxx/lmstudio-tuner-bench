"""Start the web server: python -m web.server [--port 8770] [--dev]

It listens on 127.0.0.1 only (IF-03); there is no option for another address. --dev also accepts requests whose
Origin is the Vite development server (127.0.0.1:5173)."""
import argparse

import uvicorn

from .app import PORT, create_app


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m web.server", description=__doc__.splitlines()[0])
    ap.add_argument("--port", type=int, default=PORT, help=f"port on 127.0.0.1 (default {PORT})")
    ap.add_argument("--dev", action="store_true", help="accept requests from the Vite development server")
    a = ap.parse_args(argv)
    uvicorn.run(create_app(port=a.port, dev=a.dev), host="127.0.0.1", port=a.port, log_level="info")


if __name__ == "__main__":
    main()
