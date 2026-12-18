# Spec: commands that rewrite LeafPeek's own files refuse to write into another tree than the one they are run in

## Capability changes

- New: `leafpeek.capabilities/tools/writes-stay-in-own-tree`. As a developer working in a Git worktree (or any second copy of
  LeafPeek), the commands that rewrite LeafPeek's own files (`tables update`, `build-templates`, `minimap-font`,
  `description-font`, `python -m leafpeek.look.build`, `tools/learn_pictures.py` and `tools/cut_pointer_hand.py`) never change
  another copy's files. When the program running is
  not the copy my working folder is in, the command stops before writing anything, names both folders, and prints the exact
  command that runs my copy's own code.
- No existing capability changes wording. `game-data/*`, `tools/description-font` and `tools/label-and-build` describe what
  those commands make, which is unchanged.
- No taxonomy changes. The new capability links the existing terms `leafpeek.taxonomy/fixed-game-table`,
  `leafpeek.taxonomy/template` and `leafpeek.taxonomy/look` as its subjects.

## Problem

### Where `tables update` writes

`leafpeek tables update` writes into a folder fixed by where its own code file sits:

- `leafpeek/tools/tables.py:51`: `TABLES = Path(__file__).resolve().parent.parent / "tables"`.
- `leafpeek/tools/tables.py:293`: `update(source, into=TABLES, ...)`; `_run` (line 310-312) calls `update(args.source)`, so the
  target is always `TABLES`. `write` (line 244-256) then replaces `items.json`, `maps.json` and `equipment.json` there.

Nothing looks at the working folder.

### Why a worktree run hits the main tree

The shared `.venv` holds an editable install of the main tree (`.venv/lib/python3.14/site-packages/__editable___leafpeek_0_0_1_finder.py`).
A worktree has no `.venv` of its own, so agents run the main tree's programs by their full path, as they do for
`check-rules` (AGENTS.md:63, CONTRIBUTING.md:23) and pytest (CONTRIBUTING.md:66-67). (AGENTS.md itself only says this about
pytest, at line 47; the request's "as AGENTS.md tells it" is the habit, not a written instruction. That does not change the
fault.)

How the program finds `leafpeek` depends on how it is started. Checked on 2026-12-16 from the worktree
`.claude/worktrees/agent-a17fb68aff8212166`, read-only:

- The `leafpeek` program (`.venv/bin/leafpeek`, a script that runs `from leafpeek.cli import main`) puts its own folder,
  `.venv/bin`, first on the import path, so the editable install answers and it imports the **main tree's** code. Its
  `TABLES` is the main tree's `leafpeek/tables`. This is the reported fault.
- `/Users/brian/Projects/LeafPeek/.venv/bin/python -c "import leafpeek; print(leafpeek.__file__)"` run from the worktree's
  top folder prints the **worktree's** `leafpeek/__init__.py`. `python -m site` there shows the working folder first on the
  import path, ahead of the editable install. So `<main>/.venv/bin/python -m leafpeek ...` run from a worktree's top folder
  already runs, and writes into, that worktree. Run from any other folder (a subfolder of the worktree, `/tmp`), the same
  command imports the main tree.

So the fault is that the program writes into its own copy without checking that this is the copy the developer is working
in.

### The same fault in other commands (repository-wide sweep)

Every `Path(__file__)`-based folder in `leafpeek/` was listed (`grep -rn "__file__" leafpeek --include=*.py`), and every
write in `leafpeek/tools`, `leafpeek/look`, `leafpeek/devtools`, `leafpeek/tables`, `leafpeek/engine`, `leafpeek/builtin`,
`leafpeek/host`, `leafpeek/frames` and `leafpeek/plugins` was checked for its target. Those that write into the program's own
tree:

| Command | Target | Where |
|---|---|---|
| `leafpeek tables update` | `leafpeek/tables/` | `tools/tables.py:51`, `244-256` |
| `leafpeek build-templates` (and `--levels-only`) | `leafpeek/builtin/templates/` | `engine/glyphs.py:21`; `tools/build_templates.py:48`, `83`, `169-171` |
| `leafpeek minimap-font` | the templates folder, through `write_letters` | `tools/minimap_font.py:186`; `engine/glyphs.py:97-109` |
| `leafpeek description-font` | the templates folder, through `write_letters`; it also reads committed lines from the program's own `tests/fixtures` | `tools/description_font.py:55`, `729`; `engine/glyphs.py:97-109` |
| `python -m leafpeek.look.build` | `leafpeek/look/look.css`, `mark.svg`, `docs/look.md`, `web/library/look/` | `look/build.py:17-19`, `164-184` |

| `tools/learn_pictures.py` (added on 2026-12-18) | `leafpeek/tables/pictures.json` and `item-pictures/` of the tree the script is in | `tools/learn_pictures.py`, `TABLE` and `PICTURES` |
| `tools/cut_pointer_hand.py` (added on 2026-12-18) | `leafpeek/builtin/templates/pointer-hand/` of the tree the script is in, unless `--out` names another folder | `tools/cut_pointer_hand.py`, `FOLDER` |

The sweep above looked only in `leafpeek/` and missed `tools/`. The two scripts have the fault the other way round: they write
into their own tree, but import the installed `leafpeek`, so in a worktree the main tree's code writes the worktree's files.

No other script in `tools/` has it. `build_letters.py` puts its own tree first on the import path, so its code and its files are
one copy's. `measure_browser_gains.py` writes into the folder it is given, and `check_share_page.py` into a temporary folder. The
rest write no files.

`look.build` is only ever run as `python -m`, so it is safe from a worktree's top folder and wrong from anywhere else in it.

Not affected, and why:

- Everything under the data folder (`collect.py:174`, `moments.py`, `browser_check.py:112`, `tables/seen.py`,
  `engine/samples.py`, `frames/*`, `host/collecting.py`, `host/settings.py`, `host/screen.py`, the progression tracker): the
  data folder is shared on purpose and is not part of any tree.
- `devtools/canvas_sample.py:116`: writes only to the path given on its command line.
- `leafpeek run`'s Development plugin and `leafpeek info` read `tasks/` beside the program's own package
  (`tools/run.py:40`, `devtools/development/main.py:14`, `tools/info.py:145`). They read, never write, and are run by the
  owner from the main tree. Left as they are (Non-goals).
- `check-rules` already judges the folder it is given (item `2026-12-15-check-rules-run-from-...`).

## Goals

1. None of the first five commands above can change files of a LeafPeek copy other than the one the working folder is in, and
   the two scripts cannot write into their own tree with another copy's code.
2. When the program running is not that copy, the command stops before it downloads, reads pictures or writes anything,
   and says what to run instead, in a form that can be copied.
3. Nothing changes for the usual cases: the main tree's program run in the main tree, a Windows clone's own program run in
   that clone, and a program run from a folder that is not inside any LeafPeek copy.
4. AGENTS.md and CONTRIBUTING.md say how to run these commands from a worktree.

## Non-goals

- Making the main tree's program write into the worktree's files. Rejected under Design.
- Giving worktrees their own `.venv`, or changing how the shared `.venv` is installed.
- The Development plugin's and `leafpeek info`'s reading of `tasks/` from the program's own tree.
- What these commands compute, their other options, and their outputs' formats.
- Guarding writes made through the library functions (`tables.update(..., into=...)`, `glyphs.write_letters`) when called
  from other code, such as tests. The guard sits at the commands, where a person or agent starts them.

## Design

### Refuse, do not redirect

The request offers two routes: write into the working folder's tree, or refuse. This spec refuses.

- What these commands write is made by the running program's code: the tables' fields (`tools/tables.py` `NEEDED`,
  `STAT_NAMES`, `text`), the templates' format (`engine/glyphs.py`), the look's CSS (`look/build.py`). A branch that changes
  that code must make its files with its own code. Redirecting would put the main tree's output into a branch whose code may
  expect something else, and its tests would then disagree with its own files.
- `check-rules` was redirected because it only judges a folder; it writes nothing whose format its code decides.
- A command that runs the worktree's own code already exists and needs no change: `<main>/.venv/bin/python -m leafpeek ...`
  from the worktree's top folder (Problem). The refusal only has to point at it.

### Which copy the working folder is in

The "working tree" is the nearest folder, among the working folder and its parents, that holds a `leafpeek` folder with an
`__init__.py` in it. Nearest, not outermost, because worktrees sit inside the main tree (`.claude/worktrees/<name>/`): from
a worktree the outermost such folder would be the main tree.

- From the main tree's top folder, or any folder inside it outside a worktree: the main tree.
- From a worktree's top folder or any folder inside it (including inside its `leafpeek/` package): that worktree.
- From a folder inside no copy (home folder, `/tmp`, an installed copy's user anywhere): none.

### The check

Each of the first five commands, first thing when it starts (before parsing pictures, downloading, or opening any file it will
write), compares:

- the running program's package folder: the folder of the imported `leafpeek` package (`leafpeek.__file__`'s folder), and
- the working tree's `leafpeek` folder, if there is a working tree.

They are the same when they are the same folder on disk (compared as the operating system does, so links and the Mac disk's
indifference to capitals do not make one folder look like two). If there is no working tree, or they are the same, the
command goes on as today. Otherwise it stops with exit status 1, writes nothing, and prints one message that:

- says it changed nothing;
- names the folder whose files the program would have changed, and the working tree;
- gives the command to run instead, in the same folder, exactly: `PYTHONPATH=<working tree> <the Python running now> -P -m
  leafpeek <the same command and arguments>` (for `look.build`, `-m leafpeek.look.build <arguments>`). On Windows it is the same
  in PowerShell's form, which puts back the `PYTHONPATH` the window had.

In a working folder that has been deleted, every command and both scripts stop with exit status 1 and a one-line message that
says so. There is no copy to name, and no command to give.

**Changed on 2026-12-18.** The command first began with `cd <working tree>`, which made a relative path given from a subfolder
name another place. Keeping the folder and every word holds for `--from x`, `--from=x` and the recordings and folders
`description-font` takes, with no need to tell paths from other words. `-P` keeps the working folder off the import path.

The two scripts in `tools/` compare the tree they are in with the imported package instead, whatever the working folder is, through
one function. `cut_pointer_hand.py` refuses with every option, `--check` and `--out` too, as `--dry-run` does not excuse the
letter commands. Their message says so, and their command is `PYTHONPATH=<its tree> <the Python running now> -P <the script> <the same arguments>`.

For `tables update` the message keeps its "not updated:" opening, as its other failures do (`tools/tables.py:314`).

The check is one shared function, so the commands cannot drift apart; where it lives is the plan's choice.

### Documents

- **AGENTS.md**, Development section: one bullet. In a worktree, `tables update`, `build-templates`, `minimap-font`,
  `description-font` and the look build must run the worktree's own code: from the worktree's top folder,
  `<main>/.venv/bin/python -m leafpeek <command>` (or `-m leafpeek.look.build`). The `leafpeek` program by full path refuses
  there. `check-rules` and pytest by full path stay correct.
- **CONTRIBUTING.md**: the same, as a short paragraph after "Running the tests" names the worktree case (around line 66),
  and a pointer from the look build line (line 29).
- **docs/game-data.md**, "Bringing the tables up to date" (line 94-98): one sentence on running it from a worktree.
- **docs/items.md**, where it says how to run `learn_pictures.py`: that it refuses in a worktree.
- `docs/compatibility.md` is not touched: nothing about systems, picture sources, window sizes or readers changes.
- **docs/design.md**, section 5: one line naming the platform layer's new function, `command_line`. What it says about `tables
  update` does not change.

## Acceptance criteria

1. **The guard exists for every command in the list.** `tables update`, `build-templates` (with and without `--levels-only`),
   `minimap-font`, `description-font` (with and without `--dry-run`) `python -m leafpeek.look.build`, `learn_pictures.py` and
   `cut_pointer_hand.py` each
   run the same shared check before any other work.
2. **Refusal, tested.** A test makes a fake LeafPeek copy in its temporary folder (a folder holding `leafpeek/__init__.py`),
   makes it the working folder, and runs each of the first five commands in the test process. For each: the exit status is 1
   (for `look.build`, which returns nothing today, the plan picks the equivalent and the test checks it); the printed
   message contains the running program's package folder, the fake copy's folder, and the text `-m leafpeek`; and the files
   that command would write, in the running tree, are byte for byte unchanged. For `tables update`, a download would fail
   the test (the network call is replaced by one that raises). The two scripts are run as programs from a copy of the
   package, with another copy's code and with its own; and the printed command is run, from the top folder and below it.
3. **Allowed cases, tested.** With the working folder set to (a) the running tree's own top folder, (b) a folder inside the
   running tree's `leafpeek/` package, and (c) a temporary folder inside no copy, the shared check lets the command go on.
   These tests must not write into the repository: they check the shared function's answer, or run a command whose writing
   step is replaced.
4. **Nearest copy wins, tested.** With a fake copy made inside another fake copy (`outer/leafpeek/__init__.py` and
   `outer/inner/leafpeek/__init__.py`), the working tree found from `outer/inner` is `outer/inner`, and from `outer` is
   `outer`.
5. **The worktree route works.** From a worktree's top folder, `<main>/.venv/bin/python -m leafpeek tables update --help`
   and `... -m leafpeek.look.build --help` start, and `<main>/.venv/bin/python -c "import leafpeek; print(leafpeek.__file__)"`
   prints the worktree's file. (Read-only; checked by hand at implement and reported. Never run a real `tables update`.)
6. **The reported fault, after merge.** After this change is on main, `/Users/brian/Projects/LeafPeek/.venv/bin/leafpeek
   tables update --from <any folder>` run inside a worktree exits 1 with the message, and `git -C /Users/brian/Projects/LeafPeek
   status --short leafpeek/tables` is empty afterwards. (Checked at qa; cannot pass before merge, because that program is
   main's code. The `--from` folder need not hold OSMS's files: the check comes first.)
7. **Docs.** AGENTS.md, CONTRIBUTING.md, docs/game-data.md and docs/items.md say what Design → Documents lists.
8. The full test suite passes; `.venv/bin/leafpeek check-rules leafpeek/` exits 0; `tcw validate` reports no errors; the new
   capability record exists as declared.

## Risks

- **A developer who keeps a second clone open and runs the main program from it** now gets a refusal. That is the point:
  the old behaviour silently changed the other clone.
- **Working folder in a subfolder of the worktree.** `python -m` puts the working folder, not the worktree's top folder, on
  the import path, so from a subfolder it would import the main tree and be refused. The message's command names
  the worktree itself, so it works from there.
- **A test that starts one of these commands from a temporary folder holding a `leafpeek` package** would now be refused.
  The tests that start them today (`tests/test_tables.py`, `test_build_templates.py`, `test_minimap_font.py`,
  `test_description_font.py`, `test_look.py`, `test_web_library.py` and others found by
  `grep -rln "build-templates\|minimap-font\|description-font\|look.build\|\"tables\"" tests`) must be run at implement; any
  that sets its working folder inside a fake copy is adjusted, not the guard.
- **An installed copy** (no source tree anywhere) behaves as today: no working tree, so no check. Whether an installed copy
  should write into its own `site-packages` at all is a separate question, not raised here.
