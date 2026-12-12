# Spec: a task file can say which computer it is for, and the panel shows only the tasks that fit

## Capability changes

- **Changed** `leafpeek.capabilities/tools/development-tasks`: its description gains one sentence: "A task can say which
  computer's pictures it is for (`mac`, `windows` or `any`); the panel shows only the tasks that fit where the game's pictures
  come from, and says how many others there are." Status stays Supported; gaps unchanged ("Mac only (like leafpeek run)").
- No taxonomy change: "collection task" (`leafpeek.taxonomy/frame/recording/collection-task`) already names the thing; the
  new field is a detail of it.

## Problem

Task files (`tasks/<id>.yaml`) are tracked by Git and so reach both the Mac and the owner's Windows PC, where Windows support
(milestone 6) is now being built. Nothing in a task file says which computer it is for. The loader accepts exactly the fields
`title`, `work`, `kind`, `amount`, `seconds`, `delay` and `instructions` (leafpeek/devtools/development/tasks.py:20) and refuses
any other (tasks.py:69-71), and the panel shows every task that loads (tasks.py:114-119, :136-146).

That matters for two reasons. The one that holds today: each computer's results, and its `tasks/events.jsonl`, are in its own
data folder and are seen only by that computer's Claude session, so a task planned by the Mac session but collected on Windows
never reaches the session waiting for it, and the owner cannot tell from the panel which computer a task is for. The second
may hold: the game's system-drawn text (names, chat, tooltips) may have a different **font set** (the shapes of the letters the
operating system draws) under CrossOver on the Mac than on real Windows, from Wine's smoothing and hinting against Windows'
(docs/design.md section 9). Both look like real Arial so far (design 9; the Windows survey on milestone 6), but they have not
been compared picture for picture, so a task that reads system-drawn text, such as `market-value-item` (an item's
description), is safest collected where it was planned.

### What LeafPeek knows today about where the pictures come from

- `leafpeek run` always reads the game through `Clips(LocalCapture())` (leafpeek/tools/run.py:74): the game on the same computer.
  The collector is built around that same `Clips` (run.py:49), so a task's result is always a picture taken on the computer
  running the host. There is no frame-stream input or capture agent in the code yet: design 5.5 describes them, but no
  module implements them (`grep -rn "capture.agent\|websocket" leafpeek` finds nothing).
- The other frame inputs are `Replay` (leafpeek/engine/inputs.py:101), `PushInput` (inputs.py:130) and the browser's
  `SharedInput` (leafpeek/tools/browser_share.py:161). None of them is used by `leafpeek run`. `PushInput` and `SharedInput`
  cannot know which computer their pictures came from. `Replay` could: the recording's header holds `platform`
  (leafpeek/frames/recording.py:63). But `FrameInput` (inputs.py:52-61) has no such field, and since `leafpeek run` never
  replays, `Replay` stays "not known" in this change (Non-goals).
- The Development plugin is a separate process that the host starts on its own computer (leafpeek/host/plugins.py:243-244).
  All it is told is the `hello` message: `protocol`, `data_folder`, `settings`, and `tasks_folder` (plugins.py:247-249). It
  is told nothing about the frame input.
- Font sets are not implemented yet: no code mentions them (`grep -rn "font_set\|font set" leafpeek` finds nothing).
- A recording's header already notes the computer that wrote it, as `platform` `mac` or `windows`
  (leafpeek/frames/recording.py:63).

## Goals

1. A task file may have `platform`: `mac`, `windows` or `any`; left out, it is `any`. Any other value makes the file wrong,
   like any other wrong field.
2. Whether a task fits follows **the computer the game's pictures come from**, which the host learns from its frame input and
   tells the Development plugin. When the host cannot tell, every task is shown.
3. A task that does not fit is not shown and cannot be collected; the panel says how many tasks are not shown, and for which
   computer, so a task never seems to have disappeared.
4. A task for one computer says so in its heading.
5. The two existing tasks, `market-value-item` and `shop-scrolling`, get `platform: mac`.
6. docs/recordings.md's field table gains the `platform` row; design 12.5 and "How it works inside" name the new `hello` field.

## Non-goals

- A `platform` field in `tasks/events.jsonl` lines (decision 5 below).
- The collector refusing a request for a task that does not fit. The host never reads task files (the plugin is their only
  reader, as decided 2026-12-11); the plugin offers no button for such a task.
- Telling the font set apart (design 9's detection). The computer stands in for it until that exists (Risks).
- Frame streams, a capture agent, or `leafpeek run` on Windows. When a frame-stream input is written, it sets the same field
  from what its capture agent says (Design, decision 1).
- Changing what `Replay`, `PushInput` or `SharedInput` know: they stay "not known".
- Changing the recording header's `platform` (recording.py:63).

## Design

### Decision 1: "fits" follows where the pictures come from, told by the host

**Rule.** A task fits when its `platform` is `any`, or equals the computer the pictures come from. That computer is a
property of the **frame input**, not of the computer the plugin runs on.

**Reason.** Where a result is useful, and any difference in the font set, follow the computer the game runs on and is
captured on. Today that is always the host's
computer (run.py:74), but design 5.5 allows a capture agent on Windows to feed an engine on a Mac; the plugin's own
`platform.system()` would then say "mac" for Windows pictures. Only the frame input can know, so it is asked.

**How.**

- `leafpeek/platform/__init__.py` gains `here(system: str | None = None) -> str | None`: `"mac"` for `Darwin`, `"windows"`
  for `Windows`, `None` for anything else (`system` defaults to `platform.system()`; a test passes it).
- `FrameInput` (inputs.py:52) gains a class attribute `pictures_from: str | None = None`: the computer the pictures come
  from, `"mac"` or `"windows"`, or `None` when this input cannot tell. `LocalCapture` gives `here()`. `Clips` (clips.py:32)
  passes on its source's value. `Replay`, `PushInput`, `SharedInput` and every test input keep `None` without change. A
  future frame-stream input gives what its capture agent reports.
- `TaskCollector` (leafpeek/host/collecting.py:56) gains a read-only `pictures_from`, its `Clips`' value.
- `Running` passes `self._collector.pictures_from` to `_Process` beside the tasks folder (plugins.py:539-541), only when the
  plugin is allowed to collect; `_Process` adds `"pictures_from": "mac"` or `"windows"` to the `hello` only when it is one of
  those (plugins.py:248-249). It is left out when not known, just as `tasks_folder` is left out when not given.
- The plugin (leafpeek/devtools/development/main.py:31-34) builds its panel from each `hello` with `Panel.from_hello`
  (tasks.py), which reads `tasks_folder` and `pictures_from`, taking any value other than `"mac"` or `"windows"` (or none) as
  not known.

**When it cannot be told** (replay, pushed or browser-shared frames, an operating system other than macOS or Windows, or a
host from before this change that sends no `pictures_from`): every task is shown, each for one computer with its computer in
its heading (decision 2), and, when at least one shown task is not `any`, one row says "Where the pictures come from is not
known: check which computer each task is for." Reason: hiding everything would stop collecting entirely on a source that may
well be right; showing every task with its computer marked leaves the decision to the owner, who can see where the game is.

### Decision 2: a task that does not fit is hidden, with a count of what is hidden

**Rule.** The panel's list holds only the tasks that fit: Previous and Next move among them, "task N of M" counts them, the
panel starts on the first unfinished one of them, and no button is ever offered for a task that does not fit. When any task is
hidden, a row under the first one says `Not shown: 2 tasks for Windows` (or `1 task for Mac`; one row per computer hidden).
When no task fits, the panel says `No collection tasks for pictures from Windows.` (or `from a Mac.`), then the "Not shown"
row, then any wrong files in red as today.

A task for one computer has it in its heading: `(Capture x5, Mac only) Market-value item`,
`(Recording x1, Windows only) Shop scrolling`. A task for `any` keeps today's heading, `(Capture x5) Market-value item`.

**Reason.** Greyed-out tasks would still be paged through with Previous and Next, would need the panel to drop their buttons
on some pages and not others, and would still invite the owner to read and follow instructions meant for another computer;
the owner must not collect them by mistake. Hiding them alone would confuse ("where did my task go?"), so the "Not shown" row
says that they exist and where they belong. Marking only the tasks that are for one computer keeps today's headings for the
common case and puts the mark where it matters; in the "cannot tell" case it is what tells the owner which ones to skip.

### Decision 3: validation

`platform` joins `FIELDS` (tasks.py:20). In `load`, after `kind` and before `amount`: `platform = entries.get("platform",
"any")`; unless it is one of `"mac"`, `"windows"`, `"any"` (so not `true`, `1`, `Mac` or `""`), the file is wrong with
`platform must be mac, windows or any`. `Task` gains `platform: str = "any"` as its last field, so the existing positional
construction (tests/test_development.py:53) still holds. A wrong value is listed in red by the panel like any wrong file
(tasks.py:139), and `tests/test_tasks.py` fails on it through `load`, with no change to that test. docs/recordings.md's table
gains the row:

| `platform` | no, default `any` | which computer's pictures the task is for: `mac`, `windows` or `any`; the panel shows a task only when it fits where the game's pictures come from |

and the paragraph under it names a wrong `platform` among what makes a file wrong.

### Decision 4: the two existing tasks

`tasks/market-value-item.yaml` and `tasks/shop-scrolling.yaml` gain `platform: mac` (with the comment `# mac, windows or any`),
after `kind`. Both were planned from Mac recordings: the first reads an item's description, which is system-drawn text; the
second's work item tunes the shop list against Mac recordings.

### Decision 5: events.jsonl lines do not carry the platform

**Reason.** Each line names its task, whose file says the platform, and each result's recording header already says which
computer wrote it (recording.py:63). Each computer writes its own `tasks/events.jsonl` in its own data folder, which is never
in the repository, so an agent watching one file sees only that computer's results. Adding a field would change a format
agents already parse for no information they lack.

### Sweep

Every place a task's computer could matter: `load` and `FIELDS` (tasks.py:20, :58-86), the panel's list and start
(tasks.py:114-119), its rows and headings (tasks.py:35-37, :136-146), Previous and Next (:162-168), the plugin's two
`Panel(...)` calls (main.py:23, :33), the `hello` (plugins.py:247-249) and the one `_Process(...)` call (plugins.py:540-541).
The one real collector is built in run.py:49 and needs no change, since it reads its `Clips`. Frame inputs: `FrameInput` and
its subclasses (inputs.py:52, :64, :101, :130; clips.py:32; browser_share.py:161; tests/test_engine.py:81, :100, :172), all of
which inherit `None` except `LocalCapture` and `Clips`.

## Acceptance criteria

1. A task file with `platform: mac`, `windows` or `any` loads with that value; one without it loads with `any`. One with
   `platform` `linux`, `Mac`, `""`, `true` or `1` raises `TaskError` with `tasks/<name>.yaml: platform must be mac, windows or any`.
2. `load(...).heading` is `(Capture x5, Mac only) Market-value item` for `platform: mac`, `(Recording x1, Windows only) Shop
   scrolling` for `platform: windows`, and unchanged (`(Capture x5) Market-value item`) for `any` or none.
3. With tasks `a` (`mac`), `b` (`windows`) and `c` (`any`), a `Panel(..., pictures_from="windows")` shows "task 1 of 2", lists
   `b` and `c` with Next, never `a`, and has a row `Not shown: 1 task for Mac`; with `pictures_from="mac"` it is `a` and `c`
   and `Not shown: 1 task for Windows`.
4. With only `mac` tasks and `pictures_from="windows"`, the panel's rows are `No collection tasks for pictures from Windows.`
   and `Not shown: 2 tasks for Mac` (plus any wrong files in red), with no button.
5. With `pictures_from=None` the panel lists all three, with the row `Where the pictures come from is not known: check which
   computer each task is for.`; with only `any` tasks and `pictures_from=None`, that row is absent and the rows are exactly as
   before this change.
6. The panel starts on the first unfinished task among those shown, even when an unfinished task that does not fit comes
   before it in name order.
7. `here("Darwin") == "mac"`, `here("Windows") == "windows"`, `here("Linux") is None`; `LocalCapture().pictures_from` equals
   `here()` with `platform.system` patched to return `Windows`; `Clips(PushInput()).pictures_from is None`; `Clips` over an input
   whose `pictures_from` is `"windows"` gives `"windows"`; `TaskCollector(clips, folder).pictures_from` is its `Clips`' value.
8. The `hello` a plugin allowed to collect receives holds `pictures_from` `"windows"` when its collector's is `"windows"`; it has
   no `pictures_from` when the collector's is `None`, and none for a plugin not allowed to collect.
9. `tasks.pictures_from(hello)` gives `"windows"` for a `hello` with `pictures_from` `"windows"`, `"mac"` for `"mac"`, and
   `None` for `"linux"`, `5`, `None` or no field; `Panel.from_hello(folder, hello)`, which the Development plugin uses to build
   its panel from each `hello` (main.py), hides a task that does not fit when the `hello` says where the pictures come from.
10. `tasks/market-value-item.yaml` and `tasks/shop-scrolling.yaml` hold `platform: mac` and load with it.
11. docs/recordings.md's field table has the `platform` row and its "How it works inside" names `pictures_from`; design 12.5
    names `pictures_from` in the `hello`; the capability description has the new sentence.
12. `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` and `tcw validate` pass.

## Risks

- **The font sets may turn out the same.** CrossOver on this Mac shows real Arial (design 9) and the Windows survey found
  Arial too; they may differ only in smoothing and hinting, or not at all. The field is still worth having, because each
  computer's results and events file are seen only by its own session; if the fonts match, a task can simply say `any`.
- **The computer is not the font set.** A Mac capturing the game running in Parallels (real Windows, real Arial, design 9)
  would say `mac`. Accepted: the owner runs the game in CrossOver on the Mac and natively on Windows. When font-set detection
  exists, a later item can let tasks name a font set instead.
- **A frame stream's source is known late.** The `hello` is sent once, when the plugin starts, but a frame-stream input would
  learn where its pictures come from only when its capture agent connects, perhaps later, and from a different computer each
  time. This change cannot tell a running plugin that the source changed. That is for the frame-stream item to settle (for
  example with a new message to the plugin), not this one.
- **Under a frame stream, where the pictures come from and where the results land differ.** A capture agent on Windows
  feeding an engine on the Mac would show Windows tasks on the Mac, and their results would land in the Mac's data folder and
  events file, seen by the Mac session. Which of the two a task's `platform` should follow then is for the frame-stream item
  to settle; today they are always the same computer.
- **A plugin process from before this change**, started by a new host, ignores `pictures_from` and shows every task, as
  today; a new plugin under an old host gets no `pictures_from` and shows every task with the "not known" row when any task is
  for one computer. Neither can hide a task wrongly.
- **Hidden tasks are easy to forget.** The "Not shown" row keeps them visible as a count, and the task files stay in Git.
