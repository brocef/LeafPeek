"""Gives out the small page on which LeafPeek reads the game in the browser itself, to try it or to build on it (docs/displays.md, "LeafPeek's reader in a page
of your own").

    npm run build:reader-page             once, and after each change under web/
    python tools/reader_page.py --open

It only hands out files, on this computer alone, and has no address that takes anything: the pictures and what is read stay in the browser.
`--to FOLDER` writes the same files into a folder instead, for any other web server."""

from __future__ import annotations

import argparse
import json
import sys
import webbrowser
from collections.abc import Mapping
from http.server import BaseHTTPRequestHandler
from pathlib import Path

TREE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(TREE), str(Path(__file__).resolve().parent)]  # this tree's LeafPeek, and the tools beside this file

import build_reader  # noqa: E402
from leafpeek.host import quiet_server  # noqa: E402

PAGE = TREE / "build" / "reader-page"
PORT = 8780
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".mjs": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".json": "application/json", ".txt": "text/plain; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png", ".wasm": "application/wasm"}
PAGE_POLICY = "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; worker-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"


def everything(page: Path, version: str, reader: Mapping[str, bytes]) -> dict[str, bytes]:
    """Every file there is to get, by its address without the first slash: the built page, the reader's files, and which of them the page starts."""
    if not (page / "index.html").is_file():
        raise build_reader.Stop(f"The page is not built yet: there is no index.html in {page}. Run npm run build:reader-page at the repository's root.")
    files = {path.relative_to(page).as_posix(): path.read_bytes() for path in sorted(page.rglob("*")) if path.is_file()}
    files |= {f"reader/{version}/{name}": data for name, data in reader.items()}
    return files | {"reader.json": json.dumps({"worker": f"reader/{version}/worker.js"}).encode()}


def policy_of(address: str, host: str) -> str | None:
    """What a file may do, for the browser. The reader's own may load what lies beside it, and nothing else: a worker has the policy that its file came with."""
    if address.startswith("reader/"):
        only = f"{host}/{address.rsplit('/', 1)[0]}/"
        return f"default-src 'none'; script-src {only} 'wasm-unsafe-eval'; connect-src {only}"
    return PAGE_POLICY if address.endswith(".html") else None


def handler(files: Mapping[str, bytes]) -> type[BaseHTTPRequestHandler]:
    class FilesOnly(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def do_GET(self) -> None:
            host, address = f"127.0.0.1:{self.server.server_port}", self.path.removeprefix("/") or "index.html"
            if self.headers.get("Host") != host:  # no other site can reach this one through a name of its own
                self._answer(403, f"Open http://{host} instead.".encode(), {"Content-Type": "text/plain"})
            elif (data := files.get(address)) is None:
                self._answer(404, b"There is no such file.", {"Content-Type": "text/plain"})
            else:
                policy = policy_of(address, host)
                kept = address.startswith("reader/") and not address.endswith("/worker.js")  # the version is in the address, but a policy may change
                self._answer(200, data, {"Content-Type": TYPES.get(Path(address).suffix, "application/octet-stream"), "X-Content-Type-Options": "nosniff",
                                         "Cache-Control": "max-age=31536000, immutable" if kept else "no-store", **({"Content-Security-Policy": policy} if policy else {})})

        def _answer(self, status: int, body: bytes, headers: Mapping[str, str]) -> None:
            self.send_response(status)
            for name, value in {**headers, "Content-Length": str(len(body))}.items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_: object) -> None:
            pass

    return FilesOnly


def put(files: Mapping[str, bytes], folder: Path) -> None:
    """Into a new or empty folder, so that nothing of anybody's is written over."""
    if folder.exists() and any(folder.iterdir()):
        raise build_reader.Stop(f"{folder} is not empty. Name a new folder.")
    for name, data in files.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_bytes(data)


def main(arguments: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    p.add_argument("--open", action="store_true", help="open the page in your usual browser, which must be Chrome or Edge")
    p.add_argument("--port", type=int, default=PORT, help="default: %(default)s")
    p.add_argument("--to", type=Path, metavar="FOLDER", help="write everything into this new folder, for another web server, and end")
    p.add_argument("--downloads", type=Path, default=build_reader.downloads_folder(), metavar="FOLDER", help="where Python for the browser is kept; 20 MB are fetched once (default: %(default)s)")
    args = p.parse_args(arguments)
    try:
        everything(PAGE, "", {})  # before anything is fetched
        listed = build_reader.the_list()
        build_reader.fetch(listed["downloads"], args.downloads)
        files = everything(PAGE, *build_reader.make(TREE, build_reader.tracked(TREE), listed, args.downloads))
        if args.to is not None:
            put(files, args.to)
            print(f"{args.to}: {len(files)} files. Give them out with any web server, at https or on 127.0.0.1.")
            return 0
    except build_reader.Stop as error:
        print(error, file=sys.stderr)
        return 1
    try:
        server = quiet_server.bound(args.port, handler(files))
    except OSError as error:
        print(f"Port {args.port} cannot be used ({error}). Is the page given out already? Else choose another with --port.", file=sys.stderr)
        return 1
    address = f"http://127.0.0.1:{server.server_port}/"
    print(f"LeafPeek in the browser: {address}\nOpen it in Chrome or Edge. Ctrl+C ends this program; a page that is loaded reads on without it.", flush=True)
    if args.open:
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
