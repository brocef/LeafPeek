# Plan: refuse to start on a port that another program already serves, on the Mac

1. **`tests/test_port_in_use.py`** (new), seen failing before step 2. Ports are picked by the system, and nothing sleeps.
   - Each command refuses a port with a listener on 0.0.0.0, or on `[::]` with IPv4, with one line and nothing started (criterion 1).
   - `--network` refuses a port served at 127.0.0.1 (criterion 2).
   - A start on all addresses also asks the computer's own network address; a start on this computer only does not (criterion 3).
   - A port whose server closed its connections first can be bound again at once, with a connection still open on the other side
     (criterion 4).
   - Each outcome of the connection, and that its socket is closed in every one (criterion 5).
   - No connection is tried where the option is not set, or for port 0 (criterion 6).
   - A LeafPeek server that is asked this way ends its handler at once, and does not wait for `idle`.
2. **`leafpeek/host/quiet_server.py`**: the check in `QuietServer.server_bind` (D1 to D5), and the docstring (criterion 8).
   Nothing in `leafpeek/platform/`.
3. **Servers started again inside one program**: look for them, and name them in the round. The tests of `browser-share` that do it pass.
4. **Restart trial** with the real code and the real commands, from the scratch folder: the trial of the spec, once.
5. **Documentation Sync**
   - `docs/capabilities/tools/plugins-web-page/description.md`: the sentence about a taken port.
   - `docs/displays.md` and `README.md`: a start on a taken port is refused, and `--port` picks another.
   - `docs/design.md`: the section on the security of the connection, where the servers' listening is described, and the review history.
   - `docs/release-notes/upcoming/`: one note for players.
   - Not fired: `docs/compatibility.md` (no system, way of getting pictures, window size or reader's limit changes), and
     `examples/web_page.py` (what it calls is unchanged).
   - A search of the documents, printed messages, `tasks/` and `examples/` for two servers on one port.

## Verification

The tests named in the orchestrator's answer, `check-rules leafpeek/` and `tcw validate`. The orchestrator runs the full suite.
Windows is not checked; criterion 6 stands in for it.
