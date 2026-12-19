# Implement round 1

Branch `design-unbuilt`, worktree `.claude/worktrees/design-unbuilt`, on main at `fdb2e9bd`.

## What was done

All 73 rows of the spec's table are carried out in `docs/design.md`, with the decisions added to the spec. Four of them (25, 40, 42
and 50) are carried out beside their lines and not in them, because `covered-bar-mac` changes those lines:

| Row | Left as it is | Where the correction stands instead |
|---|---|---|
| 25 | 6.2, the point "A mode that drawing does not match" | at the top of the detection part of 6.2: what exists, and the mark |
| 40 | 7.5, the rows `value_added`, `value_removed` and `helper_restarted` | the paragraph after the table |
| 42 | 7.5, the row `problem` | the same paragraph |
| 50 | 10, the point "The filter needs no templates of its own", which says that the doctor reports the mode | the mark on the point before it says "with the next point"; the branch itself corrects the doctor |

No line that `test-speed-mac` changes (14.4, section 19) was touched. No line of either branch had to be changed.

## Checks

| Criterion | Result |
|---|---|
| 1. Every row carried out | yes, four of them beside their lines (above) |
| 2. Marks | 64 places say "planned, not built"; a script found a milestone, a work item, an open question, "no work item yet" or the section that names the plan beside each |
| 3. Names only in marked text | yes for the 15 names; each line was listed and looked at. `Hotkeys` in the diagram is covered by the mark under it, the rows of 7.5 by the paragraph after the table, and 5.3 already called it deferred. `build-tables` and `leafpeek.testing` also stand in milestone 1's own plan (section 17), which the spec leaves as it is |
| 4. Names gone | `TemplateRef`, `movable:`, `run_forever`, `leafpeek.start()`: 0 each |
| 5. File tree | 48 entries, all in `git ls-files` |
| 6. Listings | `PanelDefinition`, `GroupCheck`, `ValueDefinition`: fields, defaults, methods and arguments the same as in `extend.py` |
| 7. Sections 2 and 19 | the same, letter for letter, as on main |
| 8. Files | only `docs/design.md` and this item's files; `tcw validate` passes |

- **The examples were run as printed**: 12.2 on a made recording (a replay in place of the running game, and a wait for its end),
  12.3 and 12.4 as real plugins started by `leafpeek.host.plugins`, with made events. All three gave what they should.
- **A JPEG's first bytes given to `PushInput.submit`** raise `ValueError`, as 5.5 now says.
- **Merging with the two branches**, tried in memory, one and then both: `docs/design.md` merges with no conflict. `test-speed-mac`
  conflicts in `tests/test_minimap.py`, and did so before this change.
- Not run: the test suite, the game, Windows.

## What the spec or plan got wrong

- Row 11 said only "Correct". By the orchestrator's decision it is now also a mark.
- The design's old plugin example asked the kit for `value_changed:map`. The kit matches whole event names, so in a plugin the
  function asks for `value_changed` and `plugin.yaml` names the value. The new example does that.

## Records

No capability or taxonomy term changes. No release note: nothing a player or plugin author sees changes.

## Autonomous decisions

1. **The section 12.6 list** has one mark at its top that says how far it reaches, in place of one on each point.
2. **The planned commands** of section 13 stand together at its end, by milestone, so that the list above shows only what exists.
3. **Beyond the rows**, where the neighbouring sentence said the same wrong thing: 12.5 and 16.2 said that the host "installs what
   the user names"; they now say that it runs what the user adds. 12.4 marks turning a helper on part-way as planned, with no
   work item.
4. **"No work item yet"** also stands on: converting a recording to crops (14.2), whole frames for programs (12.7), hotkeys, the
   record of each gap, and the panel events.
5. **No history paragraph** in section 19, since criterion 7 keeps it unchanged.

## Left for the orchestrator

- The work item for row 11 ("own work item, 2026-12-19").
- **When `covered-bar-mac` merges**, two places in 6.2 need a short change: the sentence that `unsupported_display_mode` comes
  "from the first picture", and the mark above it, since that branch builds part of what it marks. The paragraph after the table
  in 7.5 should then name the new `problem` as well.
- The owner's answer on extensions from outside and frames for plugins (12.6, 12.7).
- QA plan, not posted: "No product changes. Confirm that only `docs/design.md` and this item's files changed, and that sections 2
  and 19 are untouched."
