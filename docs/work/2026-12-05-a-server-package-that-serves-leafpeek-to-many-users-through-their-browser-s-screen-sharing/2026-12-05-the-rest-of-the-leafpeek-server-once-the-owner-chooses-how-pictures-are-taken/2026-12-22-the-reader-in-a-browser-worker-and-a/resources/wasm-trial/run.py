"""Gives out LeafPeek's trial that runs wholly in the browser: README.md beside this file.

This program only gives out files. It has no address that takes a picture, a value or anything else: it answers GET, for the
fixed list of files in `everything`. Any other request is refused with 404 and named in the terminal, so that one that should not have come here is seen."""
import argparse
import hashlib
import io
import json
import re
import sys
import tarfile
import tempfile
import urllib.request
import webbrowser
import zipfile
from http.server import BaseHTTPRequestHandler
from pathlib import Path

HERE = Path(__file__).resolve().parent
VERSION = "314.0.8"
NPM = f"https://registry.npmjs.org/pyodide/-/pyodide-{VERSION}.tgz", "9a52704e0ae5b07aaacb8e4fed9f1658e8024694a078695ea45ac79dee4cefcb"
PYODIDE = "pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"
RELEASE = f"https://cdn.jsdelivr.net/pyodide/v{VERSION}/full/"
PACKAGES = {
    "numpy-2.4.6-cp314-cp314-pyemscripten_2026_0_wasm32.whl": "a292c1f5d7d8a2208cd5e94fc467604c131cabcd2fc14fed6eefde121e7fabdf",
    "opencv_python-4.11.0.86-cp314-cp314-pyemscripten_2026_0_wasm32.whl": "469a8ba6758ec4e0bce12436da977a1db3a953e320927c3f55ca6233a5d20acf",
    "pyyaml-6.0.3-cp314-cp314-pyemscripten_2026_0_wasm32.whl": "a05d2a48c13ed72a8c60c73b30b753a25c3a591bb66c15428b7e95e69a9e806f",
}
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".mjs": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".json": "application/json", ".svg": "image/svg+xml", ".png": "image/png", ".wasm": "application/wasm"}
PY = f"/py/{VERSION}/"  # the version is in the address, so the browser may keep these files
# The page and the worker may reach this address and nothing else on the internet.
PAGE_POLICY = ("default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; "
               "object-src 'none'; form-action 'none'")
WORKER_POLICY = "default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; connect-src 'self'"


def fetched(address: str, sha256: str) -> bytes:
    print("downloading", address, flush=True)
    with urllib.request.urlopen(urllib.request.Request(address, headers={"User-Agent": "Mozilla/5.0"}), timeout=300) as answer:
        data = answer.read()
    if hashlib.sha256(data).hexdigest() != sha256:
        raise SystemExit(f"{address} does not have the expected checksum; nothing of it was kept")
    return data


def kept(folder: Path, address: str, sha256: str) -> bytes:
    """A download, from `folder` when it is there and whole. The checksum is compared each time."""
    file = folder / address.rsplit("/", 1)[1]
    if file.exists() and hashlib.sha256(data := file.read_bytes()).hexdigest() == sha256:
        return data
    data = fetched(address, sha256)
    folder.mkdir(parents=True, exist_ok=True)
    file.write_bytes(data)
    return data


def python_files(folder: Path) -> dict[str, bytes]:
    """Python for the browser and its three packages, by address."""
    with tarfile.open(fileobj=io.BytesIO(kept(folder, *NPM))) as archive:
        found = {PY + name: archive.extractfile(f"package/{name}").read() for name in PYODIDE}
    return found | {PY + name: kept(folder, RELEASE + name, sha256) for name, sha256 in PACKAGES.items()}


def packed(repository: Path) -> bytes:
    """LeafPeek as it is in this tree, without its web pages, tools and capture code."""
    out, skip = io.BytesIO(), ("host/web/", "tools/", "devtools/", "platform/win/", "platform/mac/")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted((repository / "leafpeek").rglob("*")):
            name = path.relative_to(repository / "leafpeek").as_posix()
            if path.is_file() and "__pycache__" not in name and not name.startswith(skip):
                archive.write(path, "leafpeek/" + name)
        archive.write(HERE / "reader.py", "reader.py")
    return out.getvalue()


def front_page(built: str) -> str:
    """The page of `leafpeek run`, as it was built, with the trial's script started in place of the app's. That one starts the app itself, once the reader is ready."""
    page, found = re.subn(r'<script type="module" crossorigin src="([^"]+)"></script>',
                          r'<link rel="stylesheet" href="/trial/page.css">\n    <script type="module" src="/trial/page.js" data-app="\1"></script>', built)
    if found != 1:
        raise SystemExit("the built page leafpeek/host/web/app/index.html has another form than this trial knows")
    return page.replace("<title>LeafPeek</title>", "<title>LeafPeek in the browser (trial)</title>")


def everything(repository: Path, downloads: Path, pictures: list[Path], letters: str | None) -> dict[str, bytes]:
    """Every file there is to get, by address."""
    app, look = repository / "leafpeek" / "host" / "web" / "app", repository / "leafpeek" / "look"
    files = {f"/assets/{path.name}": path.read_bytes() for path in (app / "assets").iterdir()}
    files |= {f"/{name}": (look / name).read_bytes() for name in ("look.css", "look.json", "mark.svg")}
    files |= {f"/trial/{name}": (HERE / name).read_bytes() for name in ("page.js", "page.css", "worker.js", "test-pictures.js", "test-clock.js")}
    files["/index.html"] = front_page((app / "index.html").read_text(encoding="utf-8")).encode()
    files["/trial/leafpeek.zip"] = packed(repository)
    files["/trial/settings.json"] = json.dumps({"python": PY, "pictures": len(pictures), "letters": letters}).encode()
    return files | python_files(downloads)


def handler(files: dict[str, bytes], pictures: list[Path]) -> type[BaseHTTPRequestHandler]:
    class FilesOnly(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def do_GET(self) -> None:
            """The path is compared as it was sent; nothing after a `?` is accepted, so no address can carry anything here."""
            port, path = self.server.server_port, "/index.html" if self.path == "/" else self.path
            number = path.removeprefix("/test-picture/").removesuffix(".png")
            if self.headers.get("Host") != f"127.0.0.1:{port}":  # another name would have another store for what LeafPeek keeps
                self.answer(403, f"Open http://127.0.0.1:{port} instead.".encode(), "text/plain")
            elif path in files:
                self.answer(200, files[path], TYPES.get(Path(path).suffix, "application/octet-stream"), path)
            elif path == f"/test-picture/{number}.png" and number.isascii() and number.isdigit() and int(number) < len(pictures):
                self.answer(200, pictures[int(number)].read_bytes(), "image/png")
            else:
                self.refuse()

        def do_POST(self) -> None:
            """Nothing is taken. What was sent is not read, so the connection ends."""
            self.close_connection = True
            self.refuse()

        def refuse(self) -> None:
            print(f"refused: {self.command} {self.path.split('?')[0][:80]!r}", flush=True)
            self.answer(404, b"There is no such file.", "text/plain")

        def answer(self, status: int, body: bytes, kind: str, path: str = "") -> None:
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "max-age=31536000, immutable" if path.startswith(PY) else "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            if path in ("/index.html", "/trial/worker.js"):
                self.send_header("Content-Security-Policy", PAGE_POLICY if path == "/index.html" else WORKER_POLICY)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_: object) -> None:
            pass

    return FilesOnly


def main() -> None:
    p = argparse.ArgumentParser(description="Gives out the trial page on this computer. Everything else happens in the browser.")
    p.add_argument("--open", action="store_true", help="open the page in your usual browser")
    p.add_argument("--port", type=int, default=8775, help="the page's port (default 8775); what LeafPeek keeps in the browser belongs to one port")
    p.add_argument("--pictures", type=Path, help="for tests: a folder with PNG pictures, which the page draws and reads in place of a shared window")
    p.add_argument("--letters", choices=("windows", "mac"), help="for tests: the computer those pictures come from (default: this one)")
    p.add_argument("--downloads", type=Path, default=Path(tempfile.gettempdir()) / f"leafpeek-wasm-trial-{VERSION}", help="where the downloads are kept (default: %(default)s)")
    args = p.parse_args()
    repository = next((q for q in HERE.parents if (q / "pyproject.toml").exists() and (q / "leafpeek").is_dir()), None)
    if repository is None:
        raise SystemExit("this folder must stay inside LeafPeek's repository")
    sys.path.insert(0, str(repository))
    from leafpeek.host import quiet_server

    pictures = sorted(args.pictures.rglob("*.png")) if args.pictures else []
    if args.pictures and not pictures:
        raise SystemExit(f"there are no PNG pictures in {args.pictures}")
    files = everything(repository, args.downloads, pictures, args.letters)
    try:
        server = quiet_server.bound(args.port, handler(files, pictures))
    except OSError as error:
        raise SystemExit(f"port {args.port} cannot be used ({error}). Is the trial running already? Else choose another with --port.") from None
    address = f"http://127.0.0.1:{server.server_port}"
    print(f"LeafPeek in the browser (trial): open {address} in Chrome or Edge.\nLeave this window open while you load the page. Ctrl+C ends it.", flush=True)
    if args.open:
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
