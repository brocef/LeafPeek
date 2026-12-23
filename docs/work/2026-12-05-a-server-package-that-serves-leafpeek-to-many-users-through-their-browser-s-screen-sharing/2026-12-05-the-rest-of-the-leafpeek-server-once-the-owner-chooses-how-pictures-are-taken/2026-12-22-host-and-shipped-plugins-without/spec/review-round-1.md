# Review round 1 of the spec and the plan

2026-12-22, of commit 7ab5719d, before any code. Three readers: a reviewer that ran a copy of the prototype (H), Codex (C, by question) and the local model (bllm).
The orchestrator decided; the spec and the plan are corrected in the same commit as this file.

## Accepted

| Finding | What changed |
|---|---|
| **H1** A plugin turned off just before LeafPeek ends was left running by the prototype: `aside` made both threads ones that Python does not wait for | `aside` keeps each thread's kind. Plan step 4 has a test, which fails with the prototype's way |
| **H2, C6** Criterion 1's test passes while a thread is started, since the host catches the error; and it could pass with no plugin running | Each refused call is written down with its stack and fails the test. The walk asserts that all three run, what each interaction changes, and clean logs |
| **H3, C3** "Locks stay, so none waits" was wrong: a line about a log that cannot be written could come back to the lock it was written under, for ever | Such a line is dropped. The sentence is corrected, also for `submit`, `send` and `view` from other threads |
| **H4** Python's logging is shared, and was not named | A row in section 5: a plugin's handlers are taken off. The build does it after every call and not only at the end of the run: the same few lines, and it also keeps one plugin's lines out of another's log |
| **H5** `import helper` does not give "could not start" | The run stops with exit code 1, as a program's does |
| **H6, C6** A clock that stands still hides what the Market Analyzer does by time; equal and empty drawings pass | The clock moves with each step; a visit ends by time, an open one is written again; the effects are looked for by themselves |
| **H7** The text of `sys.exit("…")` was lost | It is written to the log first |
| **H8** A file without `Plugin.run()` was not cleaned up, and its log said "started" just before "could not start" | Such a run has stopped, as its program would have, and is let go like every other. Its log says why |
| **H9** `start()` after `stop()` was not described | `RuntimeError`. `stop()` before `start()` is allowed |
| **H10** "Today's behaviour" was half true for messages | Corrected; the owner hands over a picture just before the step that should read it |
| **H11** `sys.__stderr__` goes past the log | A line under "Not kept apart" |
| **H12** The public name comes before its first user | The cheaper way: `DrivenHost` stays in `leafpeek.host.driven`, out of the package's names and the README. The capability is Partial |
| **C1** Two waits were missing from the list | `Engine.wait()` and `wait(0.0)` in `PushInput.next` |
| **C2** Clicks lost at a start, the first events after `begin()`, and "the next step works" | All three are said as they are in the code, and tested |
| **C3** The limits on checking, `output_ended`, `aside` and `settled` had no stated meaning in the second way | Section 4, "What the inherited parts mean here" |
| **C4** The handover, code after `run()`, letting go | The variable is put back, also after an error; a second handover is refused; code after `run()` at the start is a stated limit; a failed load is let go with its traceback |
| **C5** The empty file was left open; an error inside `os.link` was caught too | Closed before the rename; only the look-up is caught |
| **C6** No floor under the tests that run both ways; `lines_read` is no answer; step 5 was too large | A count and a list; the test also waits for the check; step 5 is three steps |
| **bllm A** `send` and `submit` after `stop` | As `Host` today: taken and not handled. Said in section 1 |

## Narrowed

- **C4, pickling:** a class of a main file cannot be pickled by name. No shipped plugin does it, so it is one line in the guide.
- **C4, `gc.collect()`:** it frees what nothing holds any more. A plugin that hangs a reference on LeafPeek keeps its data: one line under "Not kept apart".
- **C5, the empty file:** no claim is made against another program that takes it away. This way runs only where no other program shares the files.
- **bllm B1, two files `utils.py`:** the folder is not on the import path. A plugin that changes `sys.path` is on its own: one line.

## Rejected

- **bllm B2,** a drawing over several lines: a drawing is always one line. **bllm B4,** no criterion for trust: there is nothing to test.
- **bllm A,** a picture lost at `stop`: one that is not read yet is out of date by design. **bllm A,** the timing of restarts: tested today, and the code is inherited.

## Passed on

**H13** (the reading time by itself) to child 4 and **H14** (which plugin loops) to child 7. The parent's section 3 says that `os.link` "always fails"; the orchestrator corrects it.
