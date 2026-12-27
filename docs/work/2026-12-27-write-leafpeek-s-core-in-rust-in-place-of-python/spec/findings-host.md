Survey of host, plugins, system parts, tools and tests for the Rust plan (main at b3b6a846, nothing changed)

**In short:** the outside surfaces are written down and can mostly stay. The tests cannot check a Rust program as they are: nearly all call Python functions. "Python" is itself part of two surfaces, the plugin command and embedding.

## 1. Surfaces

| Surface | Defined | Tested | Can it stay? |
|---|---|---|---|
| Page: `/view`, `/send`, icons, plugin pages | host/web_page.py:85-215, docs/displays.md:109 | test_web_page, test_web_answers | Yes |
| `host-process`: length, kind, content | host/process.py:1-20, 70, 163 | test_host_process* | Yes. Also meant for Linux servers, so a third build |
| Browser worker | host/in_browser.py:51, web/library/src/reader/worker.ts:30, 134, 174 | test_reader_in_browser | The JSON answers and `Core` (reading.ts:22) can. `loadPython`, `folderOf` and `coreOf` use Pyodide and must change |
| Plugin protocol 1: JSON lines | host/plugins.py:40, docs/plugins.md:813 | test_plugins, test_ui_parts_host | Messages yes; `python` in the command: see 7 |
| Overlay link, port 8773 | host/page_link.py:48-98 | test_page_link, test_overlay_page | Yes. The owner's review rule applies |
| Command line | cli.py:20, 20 commands | test_cli and others | Yes, but README and the site print `.venv/bin/leafpeek` (official-web-app/app/(player)/overlay-words.ts:22) |
| Settings YAML | host/settings.py:402-438 | test_settings | Risky: PyYAML reads `on`/`yes` as true and writes with its own quoting. Many YAML packages do not |
| Market database `scans.sqlite3` | market_analyzer/store.py:39-84 | test_market_* | Yes; keep the added columns and never use WAL |
| `sessions.jsonl`, `current.json`, `overlay.json`, `overlay-page.json`, `items/seen.json`, recordings, icons | their modules | yes | Yes |
| Variables `LEAFPEEK_DATA`, `LEAFPEEK_DEVELOPMENT` | frames/data.py:20, tools/run.py:50 | yes | Yes |

**The TypeScript part does not stay wholly untouched:** the worker; the site's scripts, which run `tools/build_reader.py` (scripts/reader.ts:27, scripts/site/deploy.ts:40); and problem reports, which parse a log line with Python file places (shared/feedback.ts:178, host/driven.py:146).

`KEPT_FORMAT` (in_browser.py:24) can stay 1 if the files stay the same.

## 2. System parts (4,853 lines)

- **Shared:** interfaces 525, POSIX processes 91.
- **Mac, 1,148:** capture 162 (ScreenCaptureKit), windows 188 (CGWindowList, NSScreen), overlay 529 (AppKit windows, paths, fonts), permission 32, bridge 65, opening files 16, a one-off probe 138.
- **Windows, 3,089:** capture 237, wgc 268 and session 64 (Windows.Graphics.Capture, Direct3D); windows 169, _system 64, dpi 63 (user32, dwmapi); overlay 766, drawing 674, _own_windows 141, controls 136, stacking 125 (layered windows, GDI text); processes 166 and _jobs 92 (job objects); small rest.
- `drawing`, `controls` and `stacking` call no Windows function, so they can be built and tested anywhere.

## 3. Bundled plugins (11,032 lines)

Market Analyzer 7,650 (SQLite), Progression Tracker 1,731, Debugger 978, Party Quester 670.

- **They use more than the kit:** `builtin`, `helpers`, `tables`, `look`, `host.ui_parts`. The tables and helpers must come first.
- **Today:** on a computer each is a program. In the browser `SamePython` (host/driven.py:88) runs the same file inside the host's Python.
- **In Rust:** one plugin interface with two runners: a program over JSON lines, and a direct call in WebAssembly.
- **In the browser** the Market Analyzer needs SQLite in WebAssembly on a file system that the worker can list, read and write (`Folder`, keeping.ts:14), with no journal left between steps.

## 4. Cuts and order

Python's packages import each other in circles: `engine`↔`builtin`↔`tables`, `frames`→`host`, `plugin`↔`host`, `tables`→`plugin`. Rust packages cannot, so agree on the shared types first.

| Cut | Lines |
|---|---|
| A. Shared types, look (602), UI parts and plugin kit (2,112) | 2,700 |
| B. Settings, logs, hiding | 1,700 |
| C. Host core, driven and browser host | 2,600 |
| D. Web server, overlay link, host-process, icons | 2,200 |
| E. Overlay layout and settings window | 4,000 |
| F. Mac | 1,150 |
| G. Windows | 3,100 |
| H. Market Analyzer | 7,650 |
| I. Other three plugins | 3,400 |
| J. Commands and tools | 5,100 + 5,000 |

**Order in which LeafPeek keeps working:**

1. A, then bundled plugins as Rust programs under today's Python host. The protocol allows this on a computer. The browser keeps the Python ones until step 4, so two copies exist.
2. The overlay as its own Rust program: `leafpeek overlay` already takes views on standard input. `run --overlay` draws in-process, so it needs joining.
3. The reader (others' survey), called from Python.
4. Host, then the browser: one switch, once reader, host and all four plugins are Rust.
5. Tools; Python goes last.

B, D, E, F, G, H and I can run side by side after A.

## 5. Tests

291 test files, 111,000 lines, 7,057 test functions. My sorting is by script, one group per file, so approximate.

- **269 files import `leafpeek`; 161 use `monkeypatch`** to replace things in Python.
- **5 files start the real program;** only test_host_process does so throughout (20 tests). Even these run `python -m leafpeek` and import Python helpers, so they need a small change.
- **22 files import nothing of it,** but most check the repository, the tools or the web library's worker, not LeafPeek's behaviour.
- **30 files (938 tests) go through `Host`.** An adapter could aim some at a Rust host; 22 of them also use `monkeypatch`.
- **The rest call functions:** plugin modules 61 files (2,393 tests), system parts 48, reader functions 48, pictures through the engine 41.

**Equal behaviour is best proven by running both:**

- Pictures: tools/compare_reader.py and browser_reading/reading.py already compare values, reasons, areas, events.
- Plugins: tests/both_ways.py compares drawings, files and database contents step by step.
- Shared JSON cases: tests/web_cases, ui_parts, overlay_link.
- 13 test plugins without `leafpeek` already speak the raw protocol.

Python must therefore stay runnable as the reference until the end. The function tests need translating.

## 6. Tools

- **Players:** run, overlay, browser-app/-share/-check, doctor, read, events, price; also record, recording, items.
- **Developers:** label (Tk window), collect, tables, build-templates, minimap-font, description-font, the look's build, build_reader.py, README pictures, all `measure_*`.
- **check-rules** scans only `*.py` (tools/rules.py:219), so on Rust it would pass without looking. Extend it before the first Rust merge. test_os_boundary and test_win_act_only read Python syntax trees and need Rust counterparts.

## 7. Biggest risks

1. **Other people's Python.** `command: [python, …]` means the Python that LeafPeek runs with (host/plugins.py:113). With a Rust host there is none: players would need Python and a kit package. The kit imports `engine` and `host`. Embedding programs (`Engine`, `Host`, `PushInput`) and extensions, which get NumPy arrays, end unless a Python binding is kept. The owner must decide (question 3).
2. **Proof.** With few tests that carry over, small differences (rounding, YAML, text widths, sort order) can slip into players' files and prices.
3. **The browser switch is all or nothing** for the download gain: Python goes only when reader, host, SQLite and four plugins are ready.

**Not looked at:** the reader's insides, Rust packages, ~/LeafPeekData, most of the site's code, and most test bodies. I ran no tests.

