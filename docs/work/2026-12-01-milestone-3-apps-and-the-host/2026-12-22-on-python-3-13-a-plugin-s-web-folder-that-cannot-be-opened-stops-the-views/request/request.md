`Host.view()` asks `Host.page` for each plugin, which calls `Path.exists()` on its `web/index.html`. On Python 3.13, which LeafPeek supports, that raises `PermissionError` when the `web` folder cannot be opened; Python 3.14 answers False. `Process.views` does not catch it, so by the code `leafpeek host-process` would write no more views. `/view` of the local page would fail the same way.

**Seen** only by calling `view()` with 3.13's behaviour put in place, not on a real 3.13. It takes a plugin's folder with wrong permissions.

**Wanted:** such a plugin is shown as one without a page of its own, and a warning in the log says why, once.

Origin: server part 1's third round. It fixed the same fault for the message `G`.
