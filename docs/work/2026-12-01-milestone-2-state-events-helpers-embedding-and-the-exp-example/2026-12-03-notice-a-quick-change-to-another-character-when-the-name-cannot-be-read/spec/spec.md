# Tell characters apart by the folded name

The **folded name** is the value `character_name_folded`: the character's name with every capital I written as a lowercase l.
The game draws the two letters with the same pixels, so a name with either is never accepted as `character_name`. The folded
name is read for such names too.

**Decision:** the folded name, not `character_name`, tells the state which character is played.

This closes situations 2 and 3 below wherever the name can be seen, and situation 1 from the first picture that shows the new name.
Where no name can be read at all, the rules stay as they are.

**Split off on 2026-12-19.** An earlier form of this spec had a second rule: values wait for the name after the status bar was away. It is
now an item of its own, `2026-12-19-hold-values-until-the-character-s-name-is-read-when-the-status-bar-comes-back`, and waits for a
recording of a real change of character. Its design, numbers and criteria are in this file at commit 33b6e298.

## Capability changes

- `state/sessions` changes: a switch is noticed for a character whose name has a capital I or a lowercase l, whatever its level
  and however short the time away. Its Gaps line gains two limits: what can enter the old stint before the new name is read, and that
  without any name a switch in under 10 seconds to the same or a higher level is not noticed.
- None is added or removed, and no taxonomy term changes.

## Problem

### What the code does

Lines are those of 4affd0fb.

- The state compares names through the one value marked `identity`, which is `character_name`
  (`leafpeek/builtin/status_bar.py:372`, `leafpeek/engine/state.py:124`).
- A name with I or l gives no such value (`status_bar.py:219-229`). The state then goes by a lower level, a lower need, or 10
  seconds away (`state.py:219-231`).
- The folded name is read from the same pixels (`status_bar.py:232-247`), but the state never compares it.

### Which situations still happen

Made-up readings through the real `GameState` on 4affd0fb, 4 pictures a second. The old character is "Wlllow" (folded), level 41.

| Situation | Today |
|---|---|
| 1. 5 s away, then "lvy", level 60 | **Still happens.** HP, MP and job enter the old stint in the first picture, level and EXP in the second. No check starts. |
| 1, with level 42, or level 41 and a little more EXP | **Still happens.** With level 41 everything enters in the first picture. |
| 1, with both levels unread and a higher need | **Still happens**, level and EXP in the second picture. |
| 1, from a name without I or l to one with it | **Still happens.** The old `character_name` stays beside the new values. |
| 2. Level 14 misread in one picture | **Still happens.** Everything is silent for 30 s. With an accepted name there is no silence. |
| 3. Name and level unread, 12 s away | **Mostly solved since 2026-12-16.** The same need keeps the stint, after 30 s of silence. |
| 3, with the EXP lower after a death, or below 0.5% | **Still ends** the stint as `character_unknown`. EXP is then accepted again without a level, from 0.5%. |

The comment of 2026-12-18 (new name, job and HP beside the old level and EXP for one picture) is situation 1.

### What the recordings show

All 90 recordings were read: 7,032 frames, 6,477 of them with the status bar, 1,962 seconds (33 minutes) with it in view.

- **No recording holds a switch.** Two characters appear, never in one recording. How long a real switch hides the status bar,
  and which values change first, is therefore **not known**.
- The folded name was read in 6,081 of the 6,477 frames, and was right in all of them: one text for each character, at every size.
- 393 of the other 396 frames are eight recordings of 2 December 2026. The name is in plain view there but drawn darker than the
  reader accepts, so it is reported `covered`. No later recording has this.
- **The last 3 are fades.** In recordings whose name is readable, the status bar came back 15 times. In 2 of them the first picture
  gave level, EXP, HP and MP but neither name nor job; the next picture, 0.25 to 0.35 s later, gave both. The third is a fade out.
- No level lower than the one before was read in 6,000 comparisons, and no need that fell.

Neither character has an I or an l in its name. The counts below for such a name come from leaving `character_name` out of the
readings and keeping the folded name.

### What tells a switch from other changes

| Change | Name | Other values |
|---|---|---|
| Switch | differs | level, EXP, HP and MP maxima and perhaps the job, all at once |
| Level-up | same | level + 1, EXP near 0, both maxima rise |
| Death | same | HP 0, EXP falls, level the same (design 8.3; not in these recordings) |
| Job change | same | the job changes (not recorded) |
| Cover | not read | the values that can be seen go on as before |

Only the name separates a switch from all the others.

## Goals

1. A switch between two characters whose folded names differ is noticed by the first picture that shows the new name, whatever
   the level and the time away. When the first picture of the new character shows its name, none of its values enters the old stint.
   - **Not reached:** pictures of a fade that come before the new name is read. They can still enter the old stint, as today: HP and
     MP at once; level and EXP when they look like ordinary play (the same level and a little more EXP), or after two such pictures.
     That is the split-off item.
2. A character with I or l in its name is treated as one without: one misread level, or a long time away, causes no silence while
   the name can be read.
3. No new silence in normal play.
   - **Not reached:** after more than 10 s away with the name covered, or after a lower level beside a covered name, everything is silent
     until the name is read, for up to 30 s, as today.

## Non-goals

- Holding values until the name is read after the status bar was away (the split-off item).
- Switches where no name can be read: a covered name, or a browser's picture at normal size, where name and job are reported
  `covered`. Today's rules stay (see "Rules compared").
- Two characters whose names differ only in I against l. Their folded names are the same, so the name says "same
  character" (see Risks).
- Guessing `character_name`, or announcing the folded name as an event.
- Reading the darker names of the eight old recordings, and the browser's names at normal size.
- `AWAY`, `NAME_WAIT`, the group's rules, and anything in `leafpeek/platform/`.

## Design

### The folded name is the identity

- `character_name_folded` becomes the value marked `identity`. `character_name` becomes an ordinary value, accepted at once.
- That is safe. `character_name` is read only when the name has neither letter, and the folded name is then the same text from the
  same picture. So a different `character_name` always comes with a different folded name, which starts a check before anything is accepted.
- `stint_ended` goes on carrying the accepted `character_name`, and None for a name with I or l. It must not carry the folded name,
  which would be a guess under that key. Today the state takes it from the identity value (`state.py:207-217`), so this needs care.
- The folded name stays unannounced (`announced=False`).

### Extensions

- **An extension that gives its own `character_name` and no folded name no longer takes part** in telling characters apart. Before, its
  `character_name` was the value compared. To take part it gives `character_name_folded` too, the name with every capital I written
  as a lowercase l.
- **Two values marked `identity`:** the state uses the first it finds, in the order the extensions were given, and ignores the mark on the
  other (`state.py:124`). The engine puts the built-in extensions first (`leafpeek/engine/loop.py:94`), so there it is always the status bar's. This
  does not change.
- Both are written where extension authors look: the comment on `identity` in `leafpeek/extend.py`, and design 7.1 and 12.6.

### Rules compared

- **A:** the rule of this spec.
- **B:** a shorter time away starts a check (today 10 s).
- **C:** after more than 1 s away with no name read, another job or another HP or MP maximum starts a check.

**False checks**, over all recordings, for a name with I or l. No rule ended a stint wrongly.

| Rule | Checks started | Silent, of 1,962 s |
|---|---|---|
| Today | 4 | 77 s (3.9%) |
| **A** | **1** | **11 s (0.5%)** |
| B, 5, 3 or 2 s | 5 | 91 s (4.6%) |
| B, 1 s | 12 | 178 s (9.0%) |
| C | 4 | 77 s (3.9%) |

A's one check is in a recording of 2 December whose name is not read at all, after 15 s away.

**Switches missed**, over 45 made-up switches to a higher level. Each joins the end of one recording to the start of another, as if
they were two characters.

| Rule | 0.5 s away | 1.5 s | 3 s | 6 s | 9 s |
|---|---|---|---|---|---|
| Today | 45 | 45 | 45 | 45 | 45 |
| **A** | **0** | **0** | **0** | **0** | **0** |
| B, 5 s | 45 | 45 | 45 | 1 | 1 |
| B, 2 s | 45 | 45 | 1 | 1 | 1 |
| B, 1 s | 41 | 1 | 1 | 1 | 1 |
| C | 45 | 2 | 2 | 2 | 2 |

- Every missed switch put wrong values into the old stint. A put in none, as the name is read in every picture of this trial.
- With the name and job left out of the first picture, as in a fade, A too let a value of the new character into the old stint in all 45.
  The switch itself is still noticed when the name is read.
- The 1 and 2 missed by B and C are joins between recordings of nearly the same moment (same level and maxima), not a weakness
  a real pair of characters would often show.
- The 45 switches to a lower level are noticed by every rule, today's included.
- After a switch, A is silent for one picture (0.25 s); B and C for 30 s.

**With no name read at all**, A changes nothing: 4 checks and 77 s silent, and 45 of 45 quick switches to a higher level missed.

### Why not B or C

- A is better than B and C on both counts, and shortens today's silence too.
- B costs a 30 s silence after map changes at 1 s, and at 2 s or more depends on the unknown length of a real switch.
- C would help where no name is read, and caused no false check here. But 21 absences of mostly one character are too few to trust it:
  an effect that raises the maxima and ends during a map change, or changed equipment, would silence 30 s. If a real switch
  hides the status bar for more than 10 s, today's rule already notices it and C adds nothing.
- Comparing the name's pixels without reading them would need a new reader value. It would gain only the eight old recordings: a
  browser's pictures change the colours around the letters.

C can be looked at again once the split-off item's recording shows how long a real switch takes.

### Situation 2: the same rule, nothing more

With the folded name read, a misread lower level is thrown away as a misread. Without any name the 30 s silence stays. It needs a
misread level (0 in 6,000) in a picture whose name is also unread. Ending the check early on a good reading would be a new rule for
a case never seen.

### Situation 3: the same rule, nothing more

With the folded name read in the first picture back, no check starts after a long time away. After a fade a check starts, and ends one
picture later. Either way a death or a percentage below 0.5% no longer ends the stint.
Without any name, the rule of 2026-12-16 keeps the stint when the need agrees, and EXP is accepted without a level after it.

### Wording of design 7.4

The section as it would become, where it changes. In "A stint ends":

> - the character changes: a different folded name is confirmed by a second picture (section 7.2).

After "Capture failures do not end a stint", one paragraph:

> **Which name is compared.** Characters are told apart by `character_name_folded`, the name with every capital I written as a
> lowercase l, because the game draws both letters alike and `character_name` is not read for a name with either. "The name"
> below means this one. `character_name` itself is never guessed, and `stint_ended` carries it only when it was accepted. Two
> characters whose names differ only in I against l count as one character by name.

The first cause of an identity check, and the paragraph after the list:

> - a name is read that differs from the stint's name;
>
> A name area that is merely covered or unreadable while the status bar is present does not start an identity check by itself. Nor
> does any of these causes when the same frame shows the stint's name: a lower level is then a misread, and a long time away
> changes nothing.

**A correction.** The section says that values are "held" during a check and "then judged". The code throws them away: while a check runs, `observe`
does not judge the units at all (`state.py`, `observe`), so nothing of those pictures is kept. Only a change that was already held before the check
stays held. The wording becomes:

> - during identity check, nothing read is accepted or announced, built-in or from an extension. It is **thrown away, not kept**: a change
>   undone before the check ends is never seen, and several gains become one. A change already held before the check (7.2) stays held;
> - it ends in one of these ways:
>   - **the name is read**: the same name confirms the old stint, and that picture's values are judged by the normal rules (a lower
>     level is thrown away as a misread). A different name read a second time ends the stint and starts a new one, and the values of the
>     picture that confirms it become the new stint's first values (`first = True`);

The end of the section, in place of "If the name is never readable, …":

> **What is not noticed.** Pictures of a new character that come before its name is read can enter the old stint, when no check is
> running: HP and MP at once, level and EXP by the rules of 7.2. If no name can be read at all (it is covered, or a browser's picture is at
> normal size), stints still work, but a switch is noticed only by the other causes. A switch in under 10 seconds to a character with
> the same or a higher level is then not noticed, and one misread lower level silences every value for up to 30 seconds. These are accepted
> limits.

The rest of 7.4 stays. These places change with it:

- 7.1: the comment on `identity` says "only the folded character name", and a paragraph gives the two rules of "Extensions" above. 12.6 points to it.
- 7.2, the row "`character_name` changes": it becomes "the name changes (`character_name_folded`, 7.4)".
- 6.5: the folded name is also what tells characters apart.
- `FoldedName`'s docstring (`status_bar.py:233-236`) says that `character_name` tells characters and stints apart. It changes too.

## Acceptance criteria

Criteria 1 to 8 and 13 to 16 are tests with made-up readings through `GameState([EXTENSION])`, 0.25 s apart, as `Player` in
`tests/test_state.py` does. "Wlllow" and "lvy" are folded names with `character_name` unread. "Unnamed" means that both names and the
job are unread.

1. **Quick switch.** "Wlllow" at level 41; status bar away for 5 s; then "lvy" with other EXP, HP, MP and job. The first picture
   gives only `identity_check_started`, and no value in the snapshot is visible. The second gives `stint_ended`
   (`character_changed`), `stint_started`, `identity_check_ended` (`different_character`), and every `value_changed` has
   `first = True`. It holds for new level 60, level 42, level 41 with more EXP, and both levels unread with a higher need; and for 0 s
   away.
2. **Mixed names.** The same holds from "Snow" (both names read) to "lvy", and from "lvy" to "Snow". After the first, the snapshot
   has no `character_name`.
3. **One misread name.** "Wlllow", one picture with "lvy", then "Wlllow": the check ends as `same_character` in that picture, in the
   same stint. The picture with "lvy" sent once more with `again=True` does not end the stint.
4. **Situation 2.** "Wlllow", one picture with level 14, then level 41 with more EXP: no identity check starts, and the new EXP is
   accepted in that last picture.
5. **Situation 3.** "Wlllow", no level, 12 s away, then the same name with no level: no identity check starts and the stint goes on.
   With the same need and more EXP, the EXP is accepted in the first picture. With less EXP at the same need, it is accepted in
   the second. Below 0.5% the old EXP stays.
6. **A fade.** "Wlllow" at level 41; 5 s without a status bar; then one unnamed picture with level 60 and other EXP, HP and MP. HP and MP enter
   stint 1, level and EXP are held and stay as they were, and no check starts. Then "lvy" is read twice: the second picture starts stint 2,
   and level 60 never entered stint 1. This pins the limit of Goal 1.
7. **No name at all.** With both names unread from the start of the stint the results are as today: 30 s of silence after a lower level
   or 12 s away, and no check for a higher level after 5 s.
8. **Events.** `stint_ended` carries "Snow" for a stint of "Snow", and None for a stint of "Wlllow". No `value_changed` ever names
   `character_name_folded`.
9. **The host's values.** In `tests/test_host.py`, `test_a_character_with_a_lower_level_leaves_no_old_value_looking_current` and
   `test_a_character_with_a_higher_level_replaces_the_old_values_without_an_old_one_looking_current` describe today's fault. They
   change to: the first picture of the new character shows the old values, each with an age; the second shows only the new
   character's, with no age, and no value that the second picture did not read.
10. **Other tests.** No other expected result changes. Made-up readings that give a `character_name` also give the folded name, as
    the reader does.
11. **Recordings.** Replaying all recordings with `character_name` left out gives at most 1 identity check, and no stint ended as
    `character_changed` or `character_unknown`. This is measured once and written in the implement round, since the recordings are not in the
    repository.
12. **Documents.** Design 6.5, 7.1, 7.2, 7.4 and 12.6 say what is above, and a release note tells players about it.
13. **No absence was seen.** "Wlllow" at level 41, HP 100, EXP 1,000; the next picture is unnamed, with HP 90 and EXP 1,010 at 50.5%. Both
    enter stint 1 at once. "lvy" read in the two pictures after it starts stint 2.
14. **The bar goes away during a check.**
    - "lvy" once starts a check; one observation has no bar; then an unnamed picture gives no event; then "lvy" ends stint 1 as
      `character_changed` in that picture.
    - A check that starts with "lvy" and then sees unnamed pictures, with 1 s without a bar among them, ends after 30 s with the bar in
      view.
15. **Names alike but for I and l.** The same folded name after 12 s away, with level 14, other EXP, HP and job: no check starts. HP and job are the
    new ones; level and EXP stay the old ones however often the new ones are read. This pins the limit in Risks.
16. **Extensions.** An extension after the status bar that marks a value of its own as `identity` does not change which value is compared. With that
    extension alone, its value is compared.

Criterion 14 of commit 33b6e298 is 13 here, and the last two parts of its 17 are 14. Its 6, 13, 15, 16 and 18 and the first part of 17 went with
the split-off rule.

**Tried already**, in a scratch folder only: this rule laid over today's code, with the folded name filled in as criterion 10 says. Only the two
tests of criterion 9 failed, in 14 test files (state, helpers, status bar, engine, subscriptions, extensions, host, plugins, replay).

## Risks

- **A name read wrong.** Read once, it costs one picture of silence. Read wrong the same way twice, it would end the stint. There were
  0 wrong names in 6,081 frames, and a partly covered name is refused (`tests/test_status_bar.py`, the covered-name tests).
- **Names that differ only in I against l now count as the same character at once.** A player would need two such characters.
  - If the second has a lower level (or, with the level unread, a level that needs less EXP), its level and EXP are refused for the whole stint, while its HP, MP and
    job are shown. The old level and EXP stay, with a growing age. Today a new stint follows after 30 s of silence. Tried on the code both ways, with
    5 s and 12 s away.
  - If the second has the same or a higher level, its values enter the old stint, as today after less than 10 s away. After more than 10 s
    away, today's check gives a new stint when the level differs or the EXP is lower.
  - It ends with the next change of window, or a restart of LeafPeek.
- **A fade puts values into the old stint.** See Goal 1. HP and MP, and with the same level and a little more EXP also the EXP, as today.
- **An extension with its own `character_name`** must give the folded name too. No extension outside LeafPeek is known.
- **No recording of a real switch.** `tasks/character-switch.yaml` collects one, for the split-off item.
- **Few characters.** Two names were seen. A name with I or l was only simulated from them, and drawn by the tests' letters.

## QA plan

To be posted as the item's comment; the agent that wrote this spec does not post comments.

- **Product change:** a player whose character's name has an I or an l changes to another character. LeafPeek must start afresh:
  level, EXP, HP, MP and job are the new character's, with none of the old ones shown as current.
- **How to check:** run LeafPeek with the Debugger, change to a higher-level character as fast as the game allows, then back. The log
  must show the old stint ending as "character_changed" each time.
- **Needed:** two characters, at least one with an I or an l in its name, on a Mac or Windows at a size where the name is read.
- **Should not change:** map changes, level-ups and deaths start no new stint.
- **Known and accepted:** for a moment after the change, before the new name is readable, the old session may show the new HP and MP.
- **Not tested:** a covered name, a browser's picture at normal size, and two names that differ only in I against l.
