# A plugin's folder that cannot be opened stops neither the views nor the start

## Capability changes

None. `docs/plugins.md` already promises that a plugin that cannot be read is left out with a line in the log, and `own_page` keeps its meaning.

## Problem

`Host.page` asks `own.exists()` for a plugin's `web/index.html` (`leafpeek/host/host.py:362`). `Host.view` asks it for every plugin, in each view (`host.py:290`).

Python answers that question in two ways when a folder on the path cannot be opened:

- **3.13:** `Path.exists`, `is_file` and `is_dir` raise. They hide only "no such file", "not a folder", "bad descriptor" and "too many links" (`pathlib/_abc.py`, `_ignore_error`).
- **3.14:** all three answer False, for any `OSError` (`pathlib/__init__.py`, through `os.path`). `os.path.exists` does the same on both.
- **Both:** `Path.stat` and reading the file raise.

This was read in the source of 3.13.18 and 3.14.10, and run with both on a folder with no permissions. LeafPeek supports 3.13 and later (`pyproject.toml`).

### Every place that asks about a plugin's folder

| Place | When | 3.13 | 3.14 |
| --- | --- | --- | --- |
| `Host.page`, from `Host.view` | each view | raises; `Process.views` ends, and `/view` gives no answer | no own page, and nothing says why |
| `Host.page`, from `Handler._own_page` (`web_page.py`) | `/plugins/<name>` | raises; no answer | 404 |
| `Host.page`, from `Process._page` (`process.py`) | message `G` | answered with a problem, told once | answered with `panel.html`, and nothing says why |
| `plugins.find`, `(p / "plugin.yaml").exists()` | the start | raises; no plugin and no host starts | the plugin is left out, and nothing says why |
| `Host._allow_development`, the same question | the start, in development mode without its plugin | raises | False |
| `folder.is_dir()` in those two, about the folder that holds the plugins | the start | raises when a folder above it cannot be opened | False |

The rest of `leafpeek/` was searched for the same questions. Those are about recordings, tasks, settings, logs, fonts and LeafPeek's own files, not about a plugin's folder.

## Goals

- A plugin whose own page cannot be looked for is shown as one without a page of its own. The other plugins and the views go on.
- The log says why, once, on 3.13 and 3.14 alike.
- `G` still says that such a page cannot be read. The operator is told once in all, whether the view or `G` met it first.
- A plugin whose folder cannot be opened is left out at the start, and the log says why.

## Non-goals

- The folder that holds the plugins (the table's last row). One that does not exist is passed over in silence today too; what to say about both is a question of its own.
- Asking less often than once for each view.
- Telling again when a page is mended and then fails in the same way without `G` having read it in between.
- `leafpeek/platform/` and the dependencies.

## Design

**One rule, in `Host.page`:** it gives the plugin's own page, or `PANEL` when there is none. When it cannot find out, it tells the operator and raises the `OSError`, on every Python.

- It asks with `Path.stat`, which raises on both versions. That is one question to the disk, as now. "No such file" and "not a folder" mean that there is no page.
- The host remembers why each plugin's page could not be found or read, as the log last said it. `Process` keeps its own copy of that today; it moves to the host, so that both use one memory.
- Only a page that was read (`G`) clears the memory. A view that finds the page does not: a page can be found and still not be readable, and the log would then repeat with each `G`.

What each caller does with the error is its own answer: the view says `own_page: false`, `/plugins/<name>` gives 404, and `G` gives its problem.

**At the start:** `plugins.find` reads `plugin.yaml` without asking first. A missing file means that the folder is no plugin; any other error is the log line that `find` already writes. `_allow_development` asks with `os.path.exists`, since `find` has already said why.

## Acceptance criteria

1. With a `web` folder that cannot be opened, `Host.view()` answers, with `own_page` false for that plugin and the others unchanged. After three views the log has one warning, which names the plugin and the error.
2. For the same plugin, `G` answers `there is no such page: …`. After views and `G`s in either order, the log has one warning.
3. A page that is found but cannot be read is told once, with views between the `G`s.
4. `/view` answers 200 and `/plugins/<name>` 404 for such a plugin.
5. With a plugin's folder that cannot be opened, the host starts with the other plugins, and the log has one error that names the folder. In development mode too.
6. A folder without `plugin.yaml`, and a file beside the plugins, are still passed over in silence.
7. The tests of 1, 2, 4 and 5 make the question raise, so they fail on today's code with any Python.

## Risks

- **`G` changes on 3.14:** it answered `panel.html` for such a plugin, and now gives the problem, as on 3.13.
- **A page that is a link to itself** counted as no page on both versions. It now counts as one that cannot be read, and is told once.
- The new tests can run with 3.13 only where its packages are installed.
