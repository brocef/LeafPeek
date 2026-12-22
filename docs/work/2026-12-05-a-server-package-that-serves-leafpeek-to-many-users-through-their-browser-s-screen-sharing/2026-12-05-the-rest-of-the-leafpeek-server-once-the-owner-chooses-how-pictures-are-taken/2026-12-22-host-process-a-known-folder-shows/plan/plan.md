# Plan

Each step begins with its tests, seen failing, and ends with `tests/test_hide.py` passing. Criteria are those of the spec.

## Steps

1. **The decoded copies** (`leafpeek/host/hide.py`, `tests/test_hide.py`; criteria 1 to 4).
   - Tests: the forms of the spec's table; names with spaces, other letters and an emoji, and Windows folders, in an address and in JSON inside one;
     texts with codes and no known folder; folders beside a known one; the existing test of a long text cut at every place, with the new forms.
   - Code: two functions that decode a text and say where each letter stood; `_by_name` collects what the search finds in the text and in the
     copies, by its place in the text, and then writes the names; `&name=` in `AFTER`; more room in `_longest`.
2. **The time** (`tests/test_hide.py`, and `hide.py` if a text is slow; criterion 5). New pieces in `HOSTILE`, run alone in one process. Then a
   script in the scratch folder measures many more made-up texts, at the 40,000 letters that LeafPeek reads at most.
3. **The panel** (`leafpeek/host/ui_parts.py`, `leafpeek/host/plugins.py`, `tests/test_hide.py`; criterion 6).
   - Tests: a real plugin whose `draw` raises an error with a path in a known folder, in a host that hides and in one that does not; ids unchanged.
   - Code: a function in `ui_parts.py` that gives a checked panel with its texts cleaned; `Running` hands its `Hide` to `_Process`, whose checking
     thread uses it after `Drawing.of`.
4. **Documents**, below (criterion 7).

## Documentation Sync

| Document | Trigger | Change |
| --- | --- | --- |
| `docs/displays.md` | Public-Display-API | "What a player's logs hide": the encoded forms, the panel, and what stays uncovered |
| `docs/plugins.md` | Public-Plugin-API | "Logs": the panel's texts are cleaned too, on a server |
| `docs/design.md` | Design-Decision | section 12.5: the decoded copy, the panel; a dated line in the review history |
| `docs/capabilities/host/process/description.md` | the capability | the panel |
| `docs/release-notes/upcoming/2026-12-22-host-process-a-known-folder-shows.md` | User-Visible | one line for operators, one for plugin authors |

No other entry fires: no command, option, exported name, setting or message changes.

## Verification

- With `-n 2`: every test file that names `hide`, `hide_computer`, `host_process` or the plugin library's error text. Then the timing tests of those
  files in one process.
- `check-rules leafpeek/` and `tcw validate`.
- Not run: the full suite, which the orchestrator runs, and Windows.
