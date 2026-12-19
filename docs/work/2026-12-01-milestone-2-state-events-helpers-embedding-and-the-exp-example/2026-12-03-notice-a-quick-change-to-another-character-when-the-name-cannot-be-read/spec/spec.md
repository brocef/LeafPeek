# Tell characters apart by the folded name

The **folded name** is the value `character_name_folded`: the character's name with every capital I written as a lowercase l.
The game draws the two letters with the same pixels, so a name with either is never accepted as `character_name`. The folded
name is read for such names too.

**Decision:** two rules together.

1. The folded name, not `character_name`, tells the state which character is played.
2. When the status bar comes back after being away, values wait until the name is read too, for at most 2 seconds. There is at
   most one such wait until the name has been read again.

This closes situations 2 and 3 wherever the name can be seen, and situation 1 under the conditions of Goal 1.
Where no name can be read at all, the rules stay as they are.

## Capability changes

- `state/sessions` changes: a switch is noticed for a character whose name has a capital I or a lowercase l, whatever its level
  and however short the time away. Its Gaps line gains: where no name is read, a switch in under 10 seconds to a higher level is
  not noticed.
- None is added or removed, and no taxonomy term changes.

## Problem

### What the code does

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
- A debug picture of 2026-12-16 shows the character-select screen. Such a picture is saved after 5 seconds without a status bar
  (`leafpeek/host/diagnostics.py:24`), so it was away at least that long that time.
- The status bar was away for more than 0.6 s 21 times: 14 times for 0.6 to 1.35 s (map changes among them), once for 6.5 s, and 6
  times for 15 to 52 s (settings, window sizes, a restart).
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
   the level and the time away. No value of the new character enters the old stint, if either of these is true:
   - the first picture of the new character shows its name; or
   - at least one observation before it had no status bar (or was a capture failure), the old name was read since the last wait began,
     and the new name is read within 2 seconds of the first picture back.

   Otherwise the first pictures can enter the old stint, as today, until the new name is read (criterion 14).
2. A character with I or l in its name is treated as one without: one misread level, or a long time away, causes no silence while
   the name can be read.
3. No silence in normal play beyond the pictures of a fade.

## Non-goals

- Switches where no name can be read: a covered name, or a browser's picture at normal size, where name and job are reported
  `covered`. Today's rules stay (see "Rules compared").
- Two characters whose names differ only in I against l. Their folded names are the same, so the name says "same
  character". Today such a switch is noticed only by a lower level or 10 s away.
- Guessing `character_name`, or announcing the folded name as an event.
- Reading the darker names of the eight old recordings, and the browser's names at normal size.
- `AWAY`, `NAME_WAIT`, the group's rules, and anything in `leafpeek/platform/`.

## Design

### Rule 1: the folded name is the identity

- `character_name_folded` becomes the value marked `identity`. `character_name` becomes an ordinary value, accepted at once.
- That is safe. `character_name` is read only when the name has neither letter, and the folded name is then the same text from the
  same picture. So a different `character_name` always comes with a different folded name, which holds everything.
- `stint_ended` goes on carrying the accepted `character_name`, and None for a name with I or l. It must not carry the folded name,
  which would be a guess under that key. Today the state takes it from the identity value (`state.py:207-217`), so this needs care.
- The folded name stays unannounced (`announced=False`).

### Rule 2: values wait for the name after the bar was away

**Terms.** The bar is **away** in an observation with no status bar value at all, or in a capture failure. A picture is **back**
when it has a status bar value and the observation just before it was away. **The name** is the folded name.

**When a wait begins.** In a picture that is back, when all of these are true:

- the stint's name is known, and this picture does not show a name;
- the name was read since the last wait began (or no wait has begun in this stint);
- no identity check was running before this picture, and none starts in it.

**While it lasts**, nothing read is accepted, and nothing read is announced. Old values are shown as not visible. It has no event of its
own. Capture events go on as usual.

**When it ends.** At the first of these:

- a picture shows the stint's name: that picture is judged as usual;
- an identity check starts (below);
- a picture with a status bar value comes 2 seconds or more after the picture that began the wait: that picture is judged as usual;
- the stint ends.

The 2 seconds are time, not a number of pictures. Being away again neither restarts nor lengthens them, and a picture back after they
have passed is judged at once.

**At most one wait until the name is read again (decided).** Otherwise a bar that flickers with its name covered would start the 2
seconds again and again, and programs would see old, invisible values for ever without any event. So a covered name costs at most 2
seconds each time it goes from read to unread, however often the bar goes away.

**The 2 seconds are a choice, not a measurement (decided).** In the recordings the name was one picture late after a map change. A
browser may send only about one picture a second, so 2 seconds leave room for one more. No recording shows a switch. The
collection task `tasks/character-switch.yaml` asks for one; the build does not wait for it, and the number can be changed after it.

### What the wait loses

Values read during the wait are **thrown away, not kept for later**. Judging goes on from the first picture after it.

- A change that is undone within the wait is never seen: HP that falls and is healed, or an extension's value that changes and
  changes back.
- Several gains become one. EXP 1,000, then 1,100 and 1,200 during the wait, is announced as one gain of 200 afterwards. The sum is
  right; the steps and their times are gone.
- A level-up is confirmed later than it happened. HP that is 0 only within the wait is never seen as 0, so that death may not be announced.

An identity check loses the same today, and for longer: until the name is read, or for 30 seconds with the status bar in view.

### The wait and an identity check

The two never run together, and the check always comes first.

- **A check starts during the wait.** Every picture of the wait is first looked at for the causes of a check, as today: another name, a
  lower level or need, 10 seconds away. If one is there, the wait is over and the check runs from that picture, with its own 30 seconds.
- **The 2 seconds pass while a check runs.** Nothing happens. The wait ended when the check started, so it releases nothing; only the
  check's own end does.
- **The bar goes away during a check.** No wait begins when it comes back. The check goes on as today: a different name seen once still
  counts, so the same name in a later picture confirms it, and the time with the bar in view is kept and goes on. More than 10
  seconds away starts the check afresh, as today.
- **A check that ends without a name** (after 30 seconds) changes nothing here. The next return begins a wait only if the name was read
  since the last wait began, so at most one wait follows.
- **A picture sent again** (`again=True`). Time goes on: a repeat 2 seconds or more after the wait began ends it, and is judged by
  the rules for repeats. It confirms nothing: an unusual change in it is held, and only a new picture can confirm it. Nor can it confirm a
  different name.

### Rules compared

- **A:** rule 1. Rule 2 changes none of A's numbers in the two tables below; its own are after them.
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
- The 1 and 2 missed by B and C are joins between recordings of nearly the same moment (same level and maxima), not a weakness
  a real pair of characters would often show.
- The 45 switches to a lower level are noticed by every rule, today's included.
- After a switch, A is silent for one picture (0.25 s); B and C for 30 s.

**Why rule 2 is needed.** The same 45 switches, with name and job left out of the first pictures, as in a fade. "Wrong" counts the
switches that put a value of the new character into the old stint.

| Pictures without a name | Today | Rule 1 alone | Both rules |
|---|---|---|---|
| 0 | 45 wrong | 0 | **0** |
| 1, 2 or 8 | 45 wrong | 45 wrong | **0** |
| 9 (the ninth comes at 2 s) | 45 wrong | 45 wrong | 45 wrong |

In normal play rule 2 held back 2 pictures in all 90 recordings, about 0.6 s of 33 minutes, and started no check. A
bar that flickers every other picture for 20 s, with the name covered, has 4 of its 40 pictures held: the first 2 seconds.

**With no name read at all**, A changes nothing: 4 checks and 77 s silent, and 45 of 45 quick switches to a higher level missed.

### Why not B or C

- A is better than B and C on both counts, and shortens today's silence too.
- B costs a 30 s silence after map changes at 1 s, and at 2 s or more depends on the unknown length of a real switch.
- C would help where no name is read, and caused no false check here. But 21 absences of mostly one character are too few to trust it:
  an effect that raises the maxima and ends during a map change, or changed equipment, would silence 30 s. If a real switch
  hides the status bar for more than 10 s, today's rule already notices it and C adds nothing.
- Comparing the name's pixels without reading them would need a new reader value. It would gain only the eight old recordings: a
  browser's pictures change the colours around the letters.

C can be looked at again once the collection task's recording shows how long a real switch takes.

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

After "Capture failures do not end a stint", two paragraphs. The first:

> **Which name is compared.** Characters are told apart by `character_name_folded`, the name with every capital I written as a
> lowercase l, because the game draws both letters alike and `character_name` is not read for a name with either. "The name"
> below means this one. `character_name` itself is never guessed, and `stint_ended` carries it only when it was accepted. Two
> characters whose names differ only in I against l count as one character by name.

The second:

> **After the status bar was away, values wait for the name.** The bar can fade in, and its numbers can then be read a picture before
> its name. When the bar comes back (the observation before had no status bar value, or was a capture failure), the stint's name
> is known and the picture does not show it, nothing read is accepted until the name is read, for at most 2 seconds from that picture.
> Being away again does not restart or lengthen this, and there is at most one such wait until the name has been read again. Old
> values are shown as not visible. The wait has no event. The 2 seconds are a choice; no real switch has been recorded yet.
>
> What is read during the wait is thrown away, not kept, as during an identity check: a change undone within it is never seen, and
> several gains become one.
>
> An identity check always comes first. Its causes are looked at in every picture of the wait; when one starts, the wait is over and only
> the check's end releases values. No wait begins while a check runs, or in the picture in which one ends. A picture sent again (7.2) lets
> the time go on but confirms nothing.

The first cause of an identity check, and the paragraph after the list:

> - a name is read that differs from the stint's name;
>
> A name area that is merely covered or unreadable while the status bar is present does not start an identity check by itself. Nor
> does any of these causes when the same frame shows the stint's name: a lower level is then a misread, and a long time away
> changes nothing.

The end of the section, in place of "If the name is never readable, …":

> If no name can be read (it is covered, or a browser's picture is at normal size), stints still work, but a switch is noticed only by
> the other causes. A switch in under 10 seconds to a character with the same or a higher level is then not noticed, and its values
> enter the old stint. One misread lower level then silences every value for 30 seconds. Both are accepted limits (work item
> `2026-12-03-notice-a-quick-change-to-another-character-when-the-name-cannot-be-read`, which counted the other rules).

The rest of 7.4 stays. These places change with it:

- 7.1: the comment on `identity` says "only the folded character name".
- 7.2, the row "`character_name` changes": it becomes "the name changes (`character_name_folded`, 7.4)".
- 6.5: the folded name is also what tells characters apart.
- 7.3: the sentence on old values shown as not visible during an identity check also names this wait.
- `FoldedName`'s docstring (`status_bar.py:233-236`) says that `character_name` tells characters and stints apart. It changes too.

## Acceptance criteria

Criteria 1 to 8 and 13 to 18 are tests with made-up readings through `GameState([EXTENSION])`, 0.25 s apart unless they say otherwise,
as `Player` in `tests/test_state.py` does. "Wlllow" and "lvy" are folded names with `character_name` unread.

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
6. **A fade.** "Wlllow" at level 41; one picture or 5 s without a status bar; then level 60 with other HP and MP and both names
   unread. Those pictures give no identity check, no `value_changed` and no visible value while less than 2 s have passed since the
   first of them.
   - Then "lvy" is read twice: the result is that of criterion 1, with no value of the new character in stint 1.
   - "Wlllow" is read instead, at level 41: the values of that picture are accepted, with no identity check.
   - A lower level in the first picture starts an identity check in that picture.
   - A stint whose name was never read does not wait.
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
11. **Recordings.** Replaying all recordings with `character_name` left out gives at most 1 identity check, no stint ended as
    `character_changed` or `character_unknown`, and at most 2 pictures held by rule 2. This is measured once and
    written in the implement round, since the recordings are not in the repository.
12. **Documents.** Design 6.5, 7.1, 7.2, 7.3 and 7.4 say what is above, and a release note tells players about it.

The next six are about the wait. Each begins with a picture of "Wlllow" at level 41, HP 100, EXP 1,000. "Unnamed" means that both
names and the job are unread.

13. **Time, not pictures.** With pictures 1 s apart: an observation without a bar, then unnamed pictures with HP 90. Those at 0 and 1 s
    give no `value_changed`; the one at 2 s accepts HP 90. Run it twice: with an absent bar, and with a capture failure
    (`no_picture`, reason `MINIMIZED`) in its place. With "lvy" in the pictures at 1 and 2 s instead, the new stint starts at 2 s and
    stint 1 has none of its values.
14. **No absence was seen.** The next picture is unnamed, with HP 90 and EXP 1,010 at 50.5%, and no observation was without a bar. Both
    enter stint 1 at once. "lvy" read in the two pictures after it starts stint 2. This pins the limit of Goal 1.
15. **A flickering bar.** For 20 s, pictures without a bar and unnamed pictures take turns, HP changing each time. Nothing is accepted
    before 2 s after the first unnamed picture; the first one at 2 s or later is accepted, and every one after it. Then "Wlllow" is
    read once and the bar goes away once more: the next unnamed picture waits again.
16. **What is lost.** After an observation without a bar: unnamed with HP 50, unnamed with HP 100, then "Wlllow" with HP 100 gives no HP
    event. EXP 1,100 and 1,200 in unnamed pictures, then "Wlllow" with 1,200, gives one `value_changed` for EXP, from 1,000 to 1,200.
17. **The wait and a check.**
    - *Check in the wait:* a wait begins; the next picture is unnamed with level 14 and gives `identity_check_started`. Unnamed
      pictures with level 41 and HP 90 follow for 3 s: no value is accepted. "Wlllow" then ends the check as `same_character`. Without
      it, the check ends 30 s after it started, and the next return of the bar starts no wait.
    - *Absence in a check:* "lvy" once starts a check; one observation has no bar; then an unnamed picture gives no event; then "lvy"
      ends stint 1 as `character_changed` in that picture.
    - *Time in a check:* a check that starts with "lvy" and then sees unnamed pictures, with 1 s without a bar among them, ends after 30 s
      with the bar in view, not later because of a wait.
18. **A picture sent again.** After an observation without a bar, an unnamed picture with level 42, EXP 5 and HP 90 begins a wait.
    Sent again (`again=True`) 1 s after it, nothing is accepted. Sent again at 2 s, HP 90 is accepted and the level stays 41; at 3 s it
    still does. A new picture with the same readings then makes it 42.

**Tried already**, in a scratch folder only: both rules laid over today's code, with the folded name filled in as criterion 10 says.
Of 733 tests in 14 test files (state, helpers, status bar, engine, subscriptions, extensions, host, plugins, replay) 731 passed. Only
the two of criterion 9 failed. The sequences of criteria 13 to 18 were run too and gave the results above.

With the limit of one wait, A's false checks, the pictures held in the recordings and the table of pictures without a name were worked out
again and did not change. The table of missed switches was not: the name is read in every picture there, so no wait begins. The full suite was
not run with the trial.

## Risks

- **A name read wrong.** Read once, it costs one picture of silence. Read wrong the same way twice, it would end the stint. There were
  0 wrong names in 6,081 frames, and a partly covered name is refused (`tests/test_status_bar.py`, the covered-name tests).
- **Names that differ only in I against l.** The check after 10 s away now ends at once as "same character", where today the
  level and EXP decide after 30 s. A player would need two such characters.
- **Values lost in the wait.** What is read in up to 2 seconds is thrown away (see "What the wait loses"), where today it is accepted.
  It cost 2 pictures in all recordings. An identity check does the same today for up to 30 seconds, and rule 1 makes those rarer.
- **An absence no picture shows.** At 4 pictures a second a bar away for less than 0.25 s can be missed, and from a browser at about one a
  second, less than 1 s. If the new character's first picture is then unnamed, its values enter the old stint (criterion 14).
  Whether a real switch can be that short is not known; the time a map change takes makes it unlikely.
- **A wait used up before the switch.** If the bar blinks while the name is covered, and the switch follows before the name is read
  again, there is no second wait. The first unnamed pictures after the switch then enter the old stint.
- **No recording of a real switch.** That the return from character select fades like a map change, and that 2 seconds are enough, are
  assumptions. `tasks/character-switch.yaml` collects the evidence.
- **Few characters.** Two names were seen. A name with I or l was only simulated from them, and drawn by the tests' letters.

## QA plan

To be posted as the item's comment; the agent that wrote this spec does not post comments.

- **Product change:** a player whose character's name has an I or an l changes to another character. LeafPeek must start afresh:
  level, EXP, HP, MP and job are the new character's, with none of the old ones shown as current.
- **How to check:** run LeafPeek with the Debugger, change to a higher-level character as fast as the game allows, then back. The log
  must show the old stint ending as "character_changed" each time.
- **Needed:** two characters, at least one with an I or an l in its name, on a Mac or Windows at a size where the name is read.
- **Should not change:** map changes, level-ups and deaths start no new stint.
- **Not tested:** a covered name, a browser's picture at normal size, and two names that differ only in I against l.
