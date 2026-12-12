"""A page that shows the plugins of one host on this computer (docs/displays.md): used by `leafpeek browser-app` and
`examples/web_page.py`."""

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

from leafpeek.host.host import Host

PAGE = """<!doctype html><meta charset="utf-8"><title>LeafPeek</title>
<style>
  body { font: 15px system-ui; background: #12171c; color: #dde; margin: 24px; }
  section { display: inline-block; vertical-align: top; margin: 0 20px 20px 0; }
  iframe { border: 1px solid #456; width: 460px; height: 560px; display: block; margin-top: 8px; }
  [hidden] { display: none; }
</style>
<h1>LeafPeek</h1><p id="notice" role="status"></p><div id="plugins"></div>
<script>
const shown = new Map();  // by the plugin's name
const send = message => fetch("/send", {method: "POST", body: JSON.stringify(message)});

function add(plugin) {
  const part = document.createElement("section"), label = document.createElement("label"), box = document.createElement("input"), frame = document.createElement("iframe");
  box.type = "checkbox";
  box.onchange = () => send({type: "turn", plugin: plugin.name, on: box.checked});
  label.append(box, " " + plugin.title);
  frame.title = plugin.title;
  frame.setAttribute("sandbox", "allow-scripts");
  frame.src = "/plugins/" + encodeURIComponent(plugin.name);
  part.append(label, frame);
  document.getElementById("plugins").append(part);
  shown.set(plugin.name, {box, frame, ready: false, plugin});
}

const pass = one => one.ready && one.frame.contentWindow.postMessage({type: "view", plugin: one.plugin}, "*");

addEventListener("message", event => {
  for (const [name, one] of shown) {
    if (event.source !== one.frame.contentWindow) continue;  // the only way to tell who sent it
    if (event.data.type === "ready") { one.ready = true; pass(one); }
    if (event.data.type === "click") send({type: "click", plugin: name, id: event.data.id});
  }
});

async function update() {
  try {
    const view = await (await fetch("/view")).json();
    document.getElementById("notice").textContent = view.notice;
    for (const plugin of view.plugins) {
      if (!shown.has(plugin.name)) add(plugin);
      const one = shown.get(plugin.name);
      one.plugin = plugin;
      one.box.checked = plugin.on;
      one.frame.hidden = !plugin.panel.length && !plugin.problem;  // some plugins only draw on the game
      pass(one);
    }
  } catch { document.getElementById("notice").textContent = "LeafPeek is not running."; }
  setTimeout(update, 200);
}
update();
</script>"""


class QuietServer(ThreadingHTTPServer):
    """A reader that goes away mid-answer (a broken pipe, or on Windows a reset connection) is ordinary: nothing is printed for it."""

    def handle_error(self, request, client_address):  # noqa: ANN001 - as the standard library names them
        if isinstance(sys.exc_info()[1], ConnectionError):
            return
        super().handle_error(request, client_address)


def serve(host: Host, port: int = 8770) -> ThreadingHTTPServer:
    """Only this computer can connect, and no other web site can use it through your browser."""

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_) -> None:
            pass

        def _answer(self, status: int, body: bytes = b"", kind: str = "text/plain", **headers: str) -> None:
            self.send_response(status)
            for name, value in {"Content-Type": f"{kind}; charset=utf-8", "Content-Length": str(len(body)), "Cache-Control": "no-store", **headers}.items():
                self.send_header(name.replace("_", "-"), value)
            self.end_headers()
            self.wfile.write(body)

        def _own(self) -> bool:
            return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

        def do_GET(self) -> None:
            if not self._own():
                self._answer(403)
            elif self.path == "/":
                self._answer(200, PAGE.encode(), "text/html")
            elif self.path == "/view":
                self._answer(200, json.dumps(host.view()).encode(), "application/json")
            else:
                try:
                    page = host.page(self.path.removeprefix("/plugins/"))
                except KeyError:
                    self._answer(404)
                    return
                self._answer(200, page.read_bytes(), "text/html", Content_Security_Policy="sandbox allow-scripts")

        def do_POST(self) -> None:
            if not self._own() or self.headers.get("Origin") != f"http://127.0.0.1:{self.server.server_port}":
                self._answer(403)
                return
            try:
                host.send(json.loads(self.rfile.read(min(int(self.headers["Content-Length"]), 10_000))))
                self._answer(204)
            except (ValueError, TypeError):
                self._answer(400)

    server = QuietServer(("127.0.0.1", port), Handler)
    Thread(target=server.serve_forever, daemon=True).start()
    print(f"The plugins are at http://127.0.0.1:{server.server_port}")
    return server
