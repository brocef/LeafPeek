"""Measures LeafPeek's own reader inside a browser on this computer: README.md beside this file."""
import argparse, collections, hashlib, http.server, io, json, os, platform, statistics, sys, tarfile, tempfile, threading, urllib.request, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
VERSION = "314.0.8"
FILES = "pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"
NPM = f"https://registry.npmjs.org/pyodide/-/pyodide-{VERSION}.tgz", "9a52704e0ae5b07aaacb8e4fed9f1658e8024694a078695ea45ac79dee4cefcb"
PACKAGES = {
    "numpy-2.4.6-cp314-cp314-pyemscripten_2026_0_wasm32.whl": "a292c1f5d7d8a2208cd5e94fc467604c131cabcd2fc14fed6eefde121e7fabdf",
    "opencv_python-4.11.0.86-cp314-cp314-pyemscripten_2026_0_wasm32.whl": "469a8ba6758ec4e0bce12436da977a1db3a953e320927c3f55ca6233a5d20acf",
    "pyyaml-6.0.3-cp314-cp314-pyemscripten_2026_0_wasm32.whl": "a05d2a48c13ed72a8c60c73b30b753a25c3a591bb66c15428b7e95e69a9e806f",
}
RELEASE = f"https://cdn.jsdelivr.net/pyodide/v{VERSION}/full/"
KINDS = {".mjs": "text/javascript", ".js": "text/javascript", ".wasm": "application/wasm", ".json": "application/json", ".html": "text/html; charset=utf-8", ".png": "image/png"}


def fetched(address, sha256):
    print("downloading", address, file=sys.stderr)
    with urllib.request.urlopen(urllib.request.Request(address, headers={"User-Agent": "Mozilla/5.0"}), timeout=300) as answer:
        data = answer.read()
    if hashlib.sha256(data).hexdigest() != sha256:
        raise SystemExit(f"{address} does not have the expected checksum; nothing of it was kept")
    return data


def pyodide(folder):
    """Pyodide's files and packages, downloaded once into `folder` and checked."""
    folder.mkdir(parents=True, exist_ok=True)
    if not all((folder / f).exists() for f in FILES):
        with tarfile.open(fileobj=io.BytesIO(fetched(*NPM))) as archive:
            for name in FILES:
                (folder / name).write_bytes(archive.extractfile(f"package/{name}").read())
    for name, sha256 in PACKAGES.items():
        if not (folder / name).exists():
            (folder / name).write_bytes(fetched(RELEASE + name, sha256))
    return {f"/py/{name}": (folder / name).read_bytes() for name in (*FILES, *PACKAGES)}


def packed(repository):
    """LeafPeek as it is in this tree, without its web pages, tools and capture code."""
    out, skip = io.BytesIO(), ("host/web/", "tools/", "devtools/", "platform/win/", "platform/mac/")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted((repository / "leafpeek").rglob("*")):
            name = path.relative_to(repository / "leafpeek").as_posix()
            if path.is_file() and "__pycache__" not in name and not name.startswith(skip):
                archive.write(path, "leafpeek/" + name)
    return out.getvalue()


def serve(files, pictures):
    class Answer(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def do_GET(self):
            if self.path.startswith("/picture/") and self.path[9:].isdigit() and int(self.path[9:]) < len(pictures):
                body, kind, kept = pictures[int(self.path[9:])].read_bytes(), "image/png", "no-store"
            elif self.path in files:
                body, kind, kept = files[self.path], KINDS.get(Path(self.path).suffix or ".html", "application/octet-stream"), "max-age=31536000, immutable"
            else:
                body, kind, kept = b"", "text/plain", "no-store"
            self.send_response(200 if body else 404)
            for name, value in (("Content-Type", kind), ("Content-Length", str(len(body))), ("Cache-Control", kept)):
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Answer)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def times(rows):
    by = collections.defaultdict(list)
    for row in rows[1:]:  # the first picture also fills what the reader keeps
        by[row["kind"]].append(row["ms"])
    return {kind: {"pictures": len(v), "median ms": round(statistics.median(v)), "p95 ms": round(sorted(v)[min(len(v) - 1, int(.95 * len(v)))])} for kind, v in sorted(by.items())}


def compared(ours, theirs):
    c = collections.Counter()
    for a, b in zip(ours, theirs, strict=True):
        for name, one in a["values"].items():
            other = b["values"][name]
            c["values read"] += one[0]
            c["different values"] += one[0] != other[0] or one[2] != other[2]
            c["only another reason for none"] += one[:1] == other[:1] == [False] and one[1] != other[1]
    return dict(c)


def live(browser, address, args, count):
    """The reader follows pictures as they come, twice a second: in front, behind another tab, and, when a window is shared, behind another window."""
    game = browser.page(address + "/game", new_window=True) if args.share else None  # something to share, and the window put in front at the end
    page = browser.page(address + "/reader")
    page.front()
    page.run('ask({ask: "start"})', limit=180)
    out, count = {}, min(count, 12)
    try:
        if args.share:
            print("PLEASE: in the browser, press the button, choose a window and press Share. You are asked once.", file=sys.stderr, flush=True)
        out["source"] = page.run(f'{"share" if args.share else "canvas"}("{args.letters}", {count})', limit=1800)
    except RuntimeError as error:
        return {"problem": str(error).splitlines()[0]}  # not asked again

    def phase(name, seconds):
        before = browser.processor_seconds()
        page.run(f'ask({{ask: "phase", name: "{name}", seconds: {seconds}}})', limit=seconds + 60)
        after = browser.processor_seconds()
        used = sorted(((after[k] - before.get(k, 0)) / seconds, k[0]) for k in after)[::-1]
        out.setdefault("share of one core, by process", {})[name] = [[kind, round(share, 2)] for share, kind in used if share >= .01]
        out.setdefault("the reader's page is", {})[name] = page.run("document.visibilityState")

    phase("in front", args.visible)
    front = browser.page(address + "/front")
    front.front()
    phase("behind another tab", args.hidden)
    if game is not None:
        front.close()
        page.front()
        game.window("maximized")
        game.front()
        phase("behind the other window", args.visible)
    out["phases"] = page.run('ask({ask: "phases"})')
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("pictures", type=Path, help="a folder with PNG pictures of the game from a browser's sharing; folders in it count too")
    p.add_argument("--letters", choices=("windows", "mac"), default="windows", help="the computer the pictures were shared from")
    p.add_argument("--most", type=int, default=150, help="pictures to read at most, spread over the folder (default 150)")
    p.add_argument("--visible", type=int, default=30, help="seconds in front, and behind the other window (default 30)")
    p.add_argument("--hidden", type=int, default=420, help="seconds behind another tab (default 420: some limits begin after 5 minutes)")
    p.add_argument("--browser", type=Path, help="the browser's program (default: Edge, else Chrome, where Windows has them)")
    p.add_argument("--share", action="store_true", help="follow a window that the person at the computer chooses; without it, a canvas drawn by the page. Not on a Mac")
    p.add_argument("--headless", action="store_true", help="without windows; not with --share")
    p.add_argument("--downloads", type=Path, default=Path(tempfile.gettempdir()) / f"reader-kit-pyodide-{VERSION}")
    p.add_argument("--repository", type=Path, default=next(q for q in HERE.parents if (q / "pyproject.toml").exists()))
    args = p.parse_args()
    if args.share and (sys.platform == "darwin" or args.headless):
        raise SystemExit("--share needs a person and a browser with windows, and is not used on a Mac, where the system would ask about recording the screen")
    sys.path[:0] = [str(HERE), str(args.repository)]
    import pages
    import reading
    from browser import Browser, found
    pictures = sorted(args.pictures.rglob("*.png"))
    pictures = pictures[::-(-len(pictures) // args.most)] if pictures else []
    program = args.browser or found()
    if not pictures or not program:
        raise SystemExit("there is no PNG in that folder" if program else "no browser was found; name one with --browser")
    files = pyodide(args.downloads) | {"/leafpeek.zip": packed(args.repository), "/reader": pages.READER.encode(), "/game": pages.GAME.replace("COUNT", str(min(len(pictures), 12))).encode(), "/front": pages.FRONT.encode()}
    files |= {"/" + name: (HERE / name).read_bytes() for name in ("worker.js", "reading.py")}
    server = serve(files, pictures)
    address = f"http://127.0.0.1:{server.server_port}"
    result = {"system": platform.platform(), "processor": platform.processor(), "processors": os.cpu_count(), "minutes": {"visible": args.visible / 60, "hidden": args.hidden / 60}, "pictures": len(pictures), "desktop": {}, "browser": {}}

    def say(text):
        print(text, file=sys.stderr, flush=True)

    def desktop():
        reading.cv2.setNumThreads(1)
        session = reading.Session(args.letters)
        return [session.picture(p.read_bytes()) for p in pictures]

    say("reading on the desktop")
    ours = desktop()
    result["desktop"] = {"versions": reading.versions(), "times": times(ours)}
    browser = Browser(program, args.headless)
    try:
        result["browser"]["version"] = browser.send("Browser.getVersion")["product"]
        say("starting three times, then reading in the browser")
        result["browser"]["starts"] = []
        for visit in range(3):
            page = browser.page(address + "/reader")
            page.front()
            result["browser"]["starts"].append(page.run('ask({ask: "start"})', limit=180))
            if visit < 2:
                page.close()
        theirs = page.run(f'ask({{ask: "pictures", computer: "{args.letters}", count: {len(pictures)}}})', limit=1800)
        page.close()
        result["browser"] |= {"times": times(theirs["rows"]), "python memory MB": theirs["heap"]}
        result["compared"] = compared(ours, theirs["rows"])
        say(f"following pictures for about {(args.visible * 2 + args.hidden) // 60 + 1} minutes; leave the browser's windows alone once they come")
        result["live"] = live(browser, address, args, len(pictures))
    finally:
        browser.close()
        server.shutdown()
        print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
