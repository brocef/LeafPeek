# Spec: every leafpeek command except host-process limits NumPy's OpenBLAS threads

## Capability changes

None. No capability record or taxonomy term describes memory use or threads (searched docs/capabilities and docs/taxonomy for
"OpenBLAS", "thread" and "memory": nothing relevant), and no command gains or loses anything a player can do. On Windows, the
commands that lack the limit today use about 480 MB less memory while they run. `capabilities.yaml` declares nothing.

## Problem

Facts, each checked on 2026-12-14 in this repository (macOS 27.2, Apple silicon, NumPy 2.5.5, Python 3.14.10) unless it
says Windows:

1. **Today's limit.** `leafpeek/cli.py:44` `LIMITED = ("run", "record", "browser-app")`. `limit_threads` (:47-55) takes the
   first argument that does not start with `-` as the command and, if it is in `LIMITED`, does
   `os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")`, so a value the player set is kept. `main` (:58-59) calls it first.
2. **Every invocation imports NumPy, and always after `limit_threads`.** `main` builds the parser (`build_parser`, :30), whose
   `_commands` (:20-27) imports every command's module, and those import NumPy (`leafpeek/platform/base.py:17`, among others).
   Measured with a watcher on Python's import machinery, through `main([<command>, "--help"])`, for all 19 registered
   commands, and for `main([])` and `main(["--version"])`: NumPy is imported every time, and only after `limit_threads` has
   run (the value seen at that moment is `"1"` for `run`, `record` and `browser-app`, unset for the rest). Importing
   `leafpeek.cli` alone does not import NumPy (tests/test_cli_openblas.py `limited` asserts it). So a limit set in
   `limit_threads` takes effect for whichever commands it covers; nothing else needs to move earlier.
3. **The cost is paid on import, on Windows.** Measured on the Windows PC (16 logical processors), 2026-12-13 (the request):
   importing NumPy alone commits 500 MB with 19 threads without the variable, 17 MB with 4 threads with it set to 1. Through
   `cv2`: 537 MB against 54 MB (the plugins item's spec). Set by `limit_threads` itself inside `leafpeek run`: 40 MB against
   523 MB at 20 seconds (overlay-and-run item, implement round 1). So setting it from Python before the import works on
   Windows; it is not only a shell setting.
4. **On this Mac the setting does nothing.** `numpy.show_config()` names `accelerate` for BLAS and LAPACK. It matters on
   Windows, Linux, and Macs whose NumPy uses OpenBLAS (Intel Macs, or older NumPy or macOS; docs/plugins.md:79-81).
5. **No LeafPeek command uses NumPy's matrix arithmetic.** `grep -rnE "linalg|matmul|np\.dot|\.dot\(|einsum|tensordot"`
   over `leafpeek/` finds nothing; the only uses in the repository are `np.linalg.inv` of a 3x3 matrix in tests/browser_like.py
   and tools/measure_tolerant_reading.py (a test helper and a developer script, not commands). OpenBLAS's extra threads only
   speed up such arithmetic, so one thread costs these commands nothing. OpenCV keeps its own thread pool
   (`cv2.setNumThreads`), which this variable does not control (docs/plugins.md:94). The planned `leafpeek price` command
   (the scroll-price item's spec, "policy iteration ... by memoised recursion") does not use matrix arithmetic either.
6. **The commands** (`leafpeek/cli.py:25-26`; the `name` in each module's `COMMAND`), and how long each runs:
   - beside the game until stopped: `run`, `record` (or `--duration`), `browser-app` (limited today); `overlay` (until its
     views end or the player shuts it, tools/overlay.py:52-58), `browser-share` (until Ctrl+C, browser_share.py:220),
     `browser-check` (until Ctrl+C, browser_check.py:240), `read` and `events` without a recording (follow the game until
     Ctrl+C, following.py:56,67), `collect` (a guided session of several steps, collect.py:3-9);
   - interactive, as long as a developer works: `label` (a window, label.py:304), `minimap-font` and `description-font`
     (question loops, minimap_font.py:151, description_font.py:153);
   - short: `doctor`, `recording`, `items`, `tables`, `build-templates`, `check-rules`, and `leafpeek` alone or with
     `--version`;
   - `host-process`: one player's host on a server (docs/displays.md:81-87), left alone on purpose (cli.py:51-52).
7. **Which commands start other programs**, which inherit the environment: `run` and `browser-app` start plugins
   (`Host`, run.py:59, browser_app.py:29; the plugin's environment is a copy of the core's, host/plugins.py:247);
   `host-process` starts plugins (process.py:276). `run` and `overlay` open places the player clicks in the settings window
   (`leafpeek.desktop`, through `host/screen.py:85`; desktop.py:61 passes no `env`, so the program inherits LeafPeek's).
   No command starts another `leafpeek` command.
8. **Entry points.** The `leafpeek` script (`pyproject.toml:43`, `leafpeek.cli:main`) and `python -m leafpeek`
   (`leafpeek/__main__.py`, which calls `main()`) both go through `main`. `examples/web_page.py` and any program that builds
   `leafpeek.Host` do not (docs/plugins.md:94-96 already says they get no limit).

So the list in `LIMITED` leaves out at least six commands that run beside the game for minutes or longer, and each one
pays about 480 MB on Windows for threads it never uses. A list of "long-running" commands would also have to be remembered
for every new command.

## Goals

1. Every command started through `leafpeek.cli.main` starts NumPy's OpenBLAS with one thread, unless the player already set
   `OPENBLAS_NUM_THREADS`, except `leafpeek host-process`. This includes `leafpeek` alone and `leafpeek --version`, and any
   command added later, without anyone adding it to a list.
2. `leafpeek host-process` is left alone, as today.
3. A test checks every command the parser registers, by reading the registered names, so a new command is covered by the
   same test without editing it.
4. design.md section 12 and the docstring of `limit_threads` say the new rule.

## Non-goals

- `host-process`: it runs on a server, and this item's request left it out. The plugins item left the server's memory, and
  how many threads its plugins get there, to whoever builds the server; that item decides whether to limit it too.
- Setting the variable when the `leafpeek` package is imported, so that programs building `leafpeek.Host` themselves get it
  too. A library that changes its caller's environment on import is surprising, and docs/plugins.md already tells such
  programs that they get no limit.
- Taking the variable out of the environment of the programs the settings window opens for the player (fact 7). This is
  already so under `run` today, and now reaches `overlay` too; see Risks.
- OpenCV's and other libraries' thread pools.
- Plugins: already decided and documented. Only `run` and `browser-app` start plugins under the `leafpeek` command (fact 7),
  both already limited, so docs/plugins.md's "NumPy's threads" stays true unchanged.
- Measuring each short command on Windows: the cost is paid on import (fact 3), the same for every command.

## Design

**Decision 1: every command except `host-process`, rather than a list of long-running commands.** Options:

- A. Add the long-running commands to `LIMITED` (`overlay`, `browser-share`, `browser-check`, `read`, `events`, `collect`,
  perhaps `label` and the font commands). Leaves short commands at 500 MB for a few seconds; needs judging and remembering
  for every new command, and `read`/`events` are long or short depending on their arguments.
- B. Every command except `host-process`. One rule; new commands are covered; no command loses anything (fact 5).
- C. Every command, `host-process` included. Cheap, and `host-process` uses no matrix arithmetic either.

Chosen: B. Keeping `host-process` unlimited is only to stay inside this item's request, which left it out. The plugins item did
not decide that a server wants many threads: it left the server's memory to whoever builds the server. Limiting it too
(option C) would cost one word in `UNLIMITED`, and is for the server item to decide (see Risks). *Assumption: the owner would accept limiting the short commands too; the request itself raised it ("a short
command loses nothing from one thread either"), and fact 5 shows it costs nothing.*

**Decision 2: where it lives.** It stays in `leafpeek/cli.py`, not behind `leafpeek/platform`: it is a plain environment
variable, set the same way on every system (on a Mac with Accelerate it is simply not read), as the overlay-and-run item's
decision 10 already settled. No platform-specific code is added.

**cli.py.** `LIMITED` is replaced by `UNLIMITED = ("host-process",)`, with a comment saying why (it runs on a server, not
beside the game). `limit_threads(argv)` keeps its way of finding the command (the first argument not starting with `-`, or
none) and does `os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")` unless that command is in `UNLIMITED`. Its docstring says:
every command but `host-process`; why (each thread reserves memory on the game's computer as soon as NumPy is imported, and no
command uses NumPy's matrix arithmetic); plugins inherit it; a value already set is kept; it must run before NumPy is first
imported. `main` is unchanged.

**Tests** (tests/test_cli_openblas.py, every system; each case in a fresh Python, as today, so the cases see a clean
environment and can check that NumPy is not yet imported):

- Every registered command: one fresh Python imports `leafpeek.cli`, checks that NumPy is not yet imported, reads the
  registered names from `leafpeek.cli._commands()` (after that check, since it imports NumPy), and for each name, with the
  variable removed from `os.environ` before each call, calls `limit_threads([name])` and records the value. The test asserts
  `"1"` for every name but `host-process`, and nothing for `host-process`, and that the list has at least the 19 names known
  today (so an empty list cannot pass).
- Argument shapes: `[]`, `["--version"]`, `["--debug", "run"]`, `["run", "--page"]`, `["record", "--seconds", "5"]` and
  `["read", "host-process"]` (the command is `read`) give `"1"`; `["host-process", "players/17"]` and
  `["--debug", "host-process"]` give nothing.
- A value already set is kept: `"4"` for `browser-share`, `"2"` for `host-process`.
- Through `main`: the existing watcher test gains `browser-share --help`, `overlay --help` and `--version` (expecting `"1"`
  at NumPy's first import) and `host-process --help` (expecting nothing); `info --help` (not a command name, so argparse
  exits with an error after NumPy is imported) moves from `None` to `"1"`.
- `test_other_commands_leave_it_alone` is replaced by the `host-process` cases above.
- No top-level option takes a value: every option of the parser itself (not of a command) is `--help` or `--version`, or
  at least takes no value, so the guess in `limit_threads` stays right (see Risks).
- Many tests call `leafpeek.cli.main` in pytest's own process (tests/test_rules.py, test_tables.py, test_items.py,
  test_replay.py, test_cutting.py, test_cli.py, test_win_dpi.py, test_task_folders.py). After this change the first of them
  would leave `OPENBLAS_NUM_THREADS=1` in pytest's environment for every later test and every program a test starts. An
  automatic fixture in tests/conftest.py saves the variable before each test and puts it back after (a plain fixture, not `monkeypatch`, which records nothing when it removes a variable that is not set).

**Documents.** design.md section 12 (now docs/design.md:1535-1538): "For every `leafpeek` command except `host-process`,
NumPy's OpenBLAS starts one thread unless `OPENBLAS_NUM_THREADS` is already set: ...", keeping the rest of the sentence (the
480 MB, plugins inheriting it, the guide's opt-in, `host-process` on a server).

## Acceptance criteria

1. With `OPENBLAS_NUM_THREADS` unset, `limit_threads([name])` sets it to `"1"` for every name in `leafpeek.cli._commands()`
   except `host-process`, and leaves it unset for `host-process` (test above, run on the Mac now).
2. `limit_threads` gives `"1"` for `[]`, `["--version"]`, `["--debug", "run"]`, `["run", "--page"]`,
   `["record", "--seconds", "5"]` and `["read", "host-process"]`, and leaves it unset for `["host-process", "players/17"]` and
   `["--debug", "host-process"]`.
3. A value already set is kept: `"4"` stays `"4"` for `browser-share`, `"2"` stays `"2"` for `host-process`.
4. Through `main`, NumPy is first imported with the variable already `"1"` for `run`, `record`, `browser-app`,
   `browser-share`, `overlay` (each with `--help`) and `--version`, and with it unset for `host-process --help`.
5. Importing `leafpeek.cli` does not import NumPy (kept from today's test).
6. `grep -n "LIMITED" leafpeek tests` finds no use of the old name; `UNLIMITED` is `("host-process",)`.
7. design.md section 12's sentence names every command except `host-process`; `limit_threads`' docstring says the same.
   docs/plugins.md "NumPy's threads" is unchanged and still true (only `run` and `browser-app` start plugins).
8. A test fails if a top-level option takes a value; the guess in `limit_threads` has a comment saying why. A test that
   calls `main` in pytest's own process leaves `OPENBLAS_NUM_THREADS` as it found it.
9. The whole suite passes; `.venv/bin/leafpeek check-rules leafpeek/` exits 0; `tcw validate` reports no errors.
10. **Waits for a Windows session:** criteria 1-5 pass on Windows (`.venv\Scripts\pytest tests/test_cli_openblas.py`); and
   `leafpeek browser-share`, started with the variable unset, commits tens of MB after 20 seconds (`Get-Process`
   `PagedMemorySize64` of LeafPeek's own Python, not the launcher), against hundreds with `OPENBLAS_NUM_THREADS=16` set in
   the console.

## Risks

- **The player's programs opened from the settings window inherit `OPENBLAS_NUM_THREADS=1`** (fact 7): already so under
  `run`, now also under `overlay`. A file browser, text editor or web browser does not use OpenBLAS. A program that does
  would start with one thread for that session. Accepted; a separate item can strip it from those programs' environment if
  it ever matters.
- **A developer command that someday does heavy matrix arithmetic** runs with one thread. The developer can set the variable
  in the console, which is kept; design.md says so.
- **`host-process` still reserves about 480 MB on Windows for threads it does not use.** Left so on purpose (decision 1):
  the server item decides whether to limit it as well, which is a one-word change.
- **The command is found by a guess**: the first argument not starting with `-`. That holds only while no top-level option
  (one before the command) takes a value: `leafpeek --some-option value run` would take `value` as the command. Today the
  only top-level options are `--help` and `--version`. A comment at the guess says so, and a test fails if a top-level option
  that takes a value is added.
- **The Windows check waits** for a Windows session; the rule itself has no Windows-specific code, and fact 3 shows setting
  it from Python works there.

## Autonomous decisions

The owner is away (2026-12-14); decided here, each to be confirmed by the spec review:

- Decision 1 (every command but `host-process`) and decision 2 (stays in cli.py).
- `host-process` stays unlimited, only to stay inside this item's request; limiting it is for the server item.
- The opened-programs side effect is accepted, not fixed here.
- The item's title still says "every long-running command"; the rule chosen is wider (every command but one). The title is
  kept so references to the item stay valid.
