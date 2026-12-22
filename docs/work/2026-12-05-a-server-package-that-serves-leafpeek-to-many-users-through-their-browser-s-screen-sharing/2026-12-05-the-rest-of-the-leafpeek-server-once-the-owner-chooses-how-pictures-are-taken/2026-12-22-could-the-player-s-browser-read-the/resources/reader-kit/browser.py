"""Starts a browser with a profile of its own and speaks its debugging protocol, with Python's standard library alone."""
import base64, json, os, shutil, socket, struct, subprocess, sys, tempfile, threading, time
from pathlib import Path

LIMIT = 60  # seconds to wait for the browser to start; past that the run fails


def found():
    """Edge, or Chrome, where they are usually installed."""
    roots = [os.environ.get(n, "") for n in ("ProgramFiles(x86)", "ProgramFiles", "LocalAppData")]
    places = [Path(r) / p for r in roots if r for p in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe")]
    return next((p for p in places if p.exists()), None)


class Browser:
    def __init__(self, program, headless):
        self.profile = Path(tempfile.mkdtemp(prefix="reader-kit-"))
        self._n = 0
        self.program = subprocess.Popen([str(program), "--remote-debugging-port=0", f"--user-data-dir={self.profile}", "--no-first-run", "--no-default-browser-check",
                                         "--use-mock-keychain", "--password-store=basic",  # the profile is thrown away: it keeps no password in the system's store
                                         "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1, EXCLUDE localhost",  # it reaches this computer only
                                         *(["--headless=new"] if headless else []), "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            self._connect(self._address())
        except BaseException:
            self.close()
            raise

    def _address(self):
        """The browser writes its port and path into its profile once it listens."""
        file, until, pause = self.profile / "DevToolsActivePort", time.monotonic() + LIMIT, threading.Event()
        while time.monotonic() < until:
            try:
                port, path = file.read_text().split()
                return int(port), path
            except (OSError, ValueError):
                pause.wait(.05)
        raise TimeoutError("the browser did not start; is another one running with the same profile, or is a policy forbidding its debugging port?")

    def _connect(self, address):
        port, path = address
        self._socket = socket.create_connection(("127.0.0.1", port), LIMIT)
        self._in = self._socket.makefile("rb")
        key = base64.b64encode(os.urandom(16)).decode()
        self._socket.sendall(f"GET {path} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n".encode())
        if b"101" not in self._in.readline():
            raise ConnectionError("the browser refused the connection")
        while self._in.readline().strip():
            pass

    def _write(self, data, kind=1):
        mask, n = os.urandom(4), len(data)
        size = bytes([128 | n]) if n < 126 else b"\xfe" + struct.pack(">H", n) if n < 65536 else b"\xff" + struct.pack(">Q", n)
        self._socket.sendall(bytes([128 | kind]) + size + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def _read(self):
        whole = b""
        while True:
            head = self._in.read(2)
            if len(head) < 2:
                raise ConnectionError("the browser is gone")
            first, second = head
            n = second & 127
            n = struct.unpack(">H", self._in.read(2))[0] if n == 126 else struct.unpack(">Q", self._in.read(8))[0] if n == 127 else n
            part, kind = self._in.read(n), first & 15
            if kind == 8:
                raise ConnectionError("the browser closed the connection")
            if kind == 9:
                self._write(part, 10)
            if kind in (0, 1):
                whole += part
                if first & 128:
                    return json.loads(whole)

    def send(self, method, params=None, session=None, limit=LIMIT):
        self._n += 1
        self._write(json.dumps({"id": self._n, "method": method, "params": params or {}, **({"sessionId": session} if session else {})}).encode())
        self._socket.settimeout(limit)
        while True:
            m = self._read()
            if m.get("id") == self._n:
                if "error" in m:
                    raise RuntimeError(f"{method}: {m['error'].get('message')}")
                return m["result"]

    def page(self, address, new_window=False):
        return Page(self, self.send("Target.createTarget", {"url": address, "newWindow": new_window})["targetId"], address)

    def processor_seconds(self):
        """Seconds of processor time used so far, by kind of process and its number."""
        return {(p["type"], p["id"]): p["cpuTime"] for p in self.send("SystemInfo.getProcessInfo")["processInfo"]}

    def close(self):
        try:
            self.send("Browser.close", limit=10)
        except Exception:  # it was never connected, or is gone
            self.program.terminate()
        try:
            self.program.wait(20)
        except subprocess.TimeoutExpired:
            self.program.kill()
        shutil.rmtree(self.profile, ignore_errors=True)
        if self.profile.exists():
            print(f"the browser's folder could not be removed whole: {self.profile}", file=sys.stderr)


class Page:
    def __init__(self, browser, target, address):
        self.browser, self.target = browser, target
        self.session = browser.send("Target.attachToTarget", {"targetId": target, "flatten": True})["sessionId"]
        # A new tab first holds an empty page that is complete already: a question must not go to that one.
        until, pause = time.monotonic() + LIMIT, threading.Event()
        while not self._there(address):
            if time.monotonic() > until:
                raise TimeoutError("the page did not open")
            pause.wait(.05)

    def _there(self, address):
        try:
            return self.run(f"location.href.startsWith({json.dumps(address)}) && document.readyState === 'complete'")
        except RuntimeError:  # the empty page went away meanwhile
            return False

    def send(self, method, params=None, limit=LIMIT):
        return self.browser.send(method, params, self.session, limit)

    def run(self, script, limit=LIMIT):
        """The script's answer."""
        r = self.send("Runtime.evaluate", {"expression": script, "awaitPromise": True, "returnByValue": True}, limit)
        if "exceptionDetails" in r:
            raise RuntimeError(r["exceptionDetails"].get("exception", {}).get("description") or r["exceptionDetails"]["text"])
        found = r["result"].get("value")
        if isinstance(found, dict) and "error" in found:
            raise RuntimeError(found["error"])
        return found

    def front(self):
        self.browser.send("Target.activateTarget", {"targetId": self.target})
        self.send("Page.bringToFront")

    def window(self, state):
        self.browser.send("Browser.setWindowBounds", {"windowId": self.browser.send("Browser.getWindowForTarget", {"targetId": self.target})["windowId"], "bounds": {"windowState": state}})

    def close(self):
        self.browser.send("Target.closeTarget", {"targetId": self.target})
