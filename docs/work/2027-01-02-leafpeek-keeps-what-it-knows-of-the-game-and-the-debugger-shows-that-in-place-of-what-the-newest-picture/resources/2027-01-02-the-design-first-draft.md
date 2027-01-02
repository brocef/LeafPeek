# What LeafPeek knows: the design, first draft

Put together on 2 January 2027 from three designs, made apart from each other by Fable, Opus and Sonnet, and a small one by a local model. Not decided yet. "Row n" is a row of the table in `2027-01-02-what-remembers-what-today.md`.

## 1. The idea

1. **Read:** `read(picture, setup)` gives a **snapshot**: what this one picture shows, and what it does not show and why.
2. **Apply:** `apply(state, snapshot, time)` gives the new **state**. Nothing else changes it.
3. **Show:** plugins get `game`, what is known, and `picture`, the snapshot alone.

**One question decides where something belongs:** does it need pixels? Then it is in the snapshot. Does it need another picture? Then it is in the state. Is it what somebody did or counted? Then it is the plugin's.

**Four rules of evidence**

- What is seen now wins over what is remembered.
- Believe on two looks where one misreading would matter. Doubt on one.
- A look renews only what it shows. That a slot still looks like one of 52 scrolls does not say which one it is.
- In doubt it is not known.

## 2. The snapshot

Every field of every part says what was seen of it:

| | |
|---|---|
| `Read(value)` | seen |
| `OneOf(group)` | seen, and it is the picture of several items. The group's number, not 52 names |
| `Empty` | seen, and nothing is there |
| `Unlisted` | in plain view, and in no table |
| `Covered(by)` | the hand, a description, a window, or not certain |
| `Unread(why)` | in view, and does not read now |

A panel is `Found` with its parts, `NotFound`, `NotLookedFor`, or `CannotBeRead(why)`, such as an inventory at the smallest size in a browser. `NotFound` does not say "closed": that is the state's to conclude.

**What is added to today's `Analysis`,** so that nothing after it touches a pixel:

- **The screen:** how dark, before play, the channel list, the Cash Shop.
- **Of a slot under the hand:** whether the telling part is free, and the count.
- **Marks of a player's shop** wherever they stand, each with its place.
- **Pictures of slots while something is dragged,** to compare and not to show. Plugins get them only as today.

**`setup`** is what does not come from earlier pictures: tables, the panels wanted, how the picture was made, with which letters. It travels with the picture.

**The build holds the rule.** The state is a package of its own, `rust/known`, that depends neither on `picture` nor on `reader`. And a test reads stored pictures in two orders, and wants the same snapshots.

## 3. The state

Everything known is a **fact**: a value, `seen_at`, `since`, where it is from (`read`, `pointed`, `worked_out`), and a **standing**:

| Standing | Means | Example |
|---|---|---|
| `now` | the newest look shows it | a count in plain view |
| `holds` | the newest look does not show it, and nothing can have changed it without being seen | the name of a scroll after the mouse left |
| `last` | it was so when last seen, and can have changed | a stack under a window, another tab |

No fact means: not known.

**Standing belongs to the field,** not to the slot. Once a slot is uncovered its count is `now`, and its name may be `last`.

There are three holders, and everything is one of them: **a value** (map, mesos), **a group** that is accepted together (level and EXP), and **a list**.

### Lists

- **A part is held by its place in the game's own list:** the tab and the slot, or the page and the row. Never by its place in the picture, and never by "the same item".
- **Where the list stands** comes from the scroll bar. Where that does not say it, from the one shift at which everything seen now fits what is known. If two shifts fit, nobody knows.
- **Until it is known, the look is kept as a loose piece,** with what was pointed at in it. It joins the list when a later look fits both, and changes nothing until then.
- **A shop can lose a row, and those below move up.** So what is covered keeps its value only while the parts that are seen around it stand as before.

### When a pointed name goes

1. Its place shows another look: that name goes.
2. **Two or more places of one group of look-alikes changed between two looks:** the pointed names of that group go, since they may have changed places. One place alone is a stack used or filled.
3. A seen drag of one of the group: the same.
4. The next description says otherwise: the names of the group go.

**It `holds`** while the list stays in sight without a break, and no other place has the same look and the same count. **Else it is `last`:** after the window was closed, after a break without pictures, and for two equal stacks of look-alikes, whose exchange no picture can show.

So LeafPeek still says which scroll it was, and never says more than it knows.

## 4. Applying

```
1 the same picture again   -> only times move, and nothing is confirmed
2 the screen               -> world, channel, map; what ended takes with it all that lived in it
3 who is playing           -> in doubt, all of the character's is withheld; decided, it goes or comes back
4 standing                 -> what was `now` and is not in this snapshot becomes `holds` or `last`
5 values and groups        -> accept, wait for a second look, or refuse
6 lists                    -> where does it stand, what was exchanged, what is new
7 one panel about another  -> a description names the part under the mouse; a drag; the seller's name
8 events                   -> from what differs, and for how long it was not seen
```

A picture between two looks is applied to a copy, which is only drawn.

**Whoever adds a reader writes the rules for its kind,** as a declaration beside it:

```rust
list!(inventory {
    lives_in: Character,
    key: tab, stands: by_rows,
    look: item, pointed: name,
    changes_unseen: [count],
    twice: [name],
});
```

Nobody writes a memory. A kind that needs more than the declaration can say adds one named function, and the review asks why.

## 5. The exceptions

**None.** What today depends on an earlier picture:

| Row | What | Becomes |
|---|---|---|
| 1 | answers kept by exact pixels | stays. It is no state: without it the same comes out, later |
| 2 | the hand on a description, by a nearly alike picture | goes. Searched each time, or kept by exact pixels |
| 3 | the corner of the player's shop | the snapshot lists marks, the state asks whether one stands where the shop stood |
| 4, 11 | learned pictures | go with the table of all items |
| 5 to 8 | the slot under the hand in LeafPeek's own capture | goes the browser's way, by names |
| 9, 10 | the slot under the hand in a browser | step 7 |
| 12, 13, 15 to 17 | scale, letters, parts left out, before play, choosing a world | 12, 15, 16, 17 into the state; 13 travels with the picture |
| 14 | pictures in parts | goes with the programs that send them |
| 21 | the level from the EXP | a rule of its group |
| 31, 32 | labels that follow a row; sentences that flicker | a label hangs on a part of a list; a part has "unread since" |
| 44, 48, 56 | pointed while the bar is hidden; a hover that waits; the drag | the loose piece; step 7 |

**To be shown by measurement:** rows 2 and 3, and the Cash Shop, cost little enough in each picture. If one does not, it is made faster. Only if that fails is it an exception, with the numbers beside it.

## 6. The interface for plugins

```ts
type Standing = "now" | "holds" | "last";
interface Fact<T> { value: T; standing: Standing; seen_at: number; since: number; from: "read" | "pointed" | "worked_out" }

interface State {                 // today's fields stay beside these two, unchanged, until the last of LeafPeek's plugins has moved
  game: Game;
  picture: Picture;
}
interface Game {                  // a field that is not there is not known
  character: { name?: Fact<string>; level?: Fact<number>; job?: Fact<string>; exp?: Fact<Exp> };
  where: { map?: Fact<GameMap>; world?: Fact<string>; channel?: Fact<number> };
  mesos?: Fact<number>;
  inventory: { open: boolean; tabs: Partial<Record<Tab, List<Stack>>>; cannot_read?: Why };
  npc_shop?: NpcShop;
  player_shop?: PlayerShop;
  under_mouse?: { description: Description; part?: PartRef };
  in_hand?: Fact<Item>;
}
interface List<P> { parts: { at: At; place: Place | null; part: P }[]; whole_at: number | null }   // `whole_at`: when every part was last seen
interface Stack { item?: Fact<Item | "empty" | { one_of: GroupId }>; name?: Fact<Item>; count?: Fact<number> }
```

**Promised:** the meaning of the three standings; a fact was seen; what is missing is not known; fields are only added; the first message has all of it.

**Not promised:** how long something stays known, by which rule it ended, how many looks confirm it. A rule may become more careful at any time.

**The interface is not the core's own form.** Its types stand in `types`, and one function makes them from the state. So the state can be rebuilt without a plugin noticing. The kit has a builder of `game` for tests, so a plugin can be written before the core fills it.

**What a plugin remembers:** what happened, what it counted, what the player typed. If it has to remember how the game is, `game` lacks something, and that is a fault of LeafPeek's.

| Plugin | What goes | What stays its own |
|---|---|---|
| Debugger | `memory.ts`, nearly all of `between.ts` | draws `game`, or `picture` by its setting |
| Party Quester | `stacks.ts` | stage, party, typed numbers |
| Progression Tracker | its places and its guess whether a shop is open | sessions, sums, messages |
| Market Analyzer | remembered rows, pages, hovers, the seller's letters | visits, checks, prices |

**The kit's helpers:** `covered`, `RememberedShop`, `ShopSlots` and the points of the mouse become needless. Rates, stretches, presence, names and words stay for everybody.

## 7. Two walks

- **A reader for a new window with a list:** the reader; one declaration; its public type. Scrolling, covering, sorting, ages and the Debugger's drawing are there. Tested by snapshots that are written down, without a picture.
- **A plugin that counts scrolls:** it goes through `game.inventory.tabs.use`, adds up the counts by name, and says how many are not pointed at yet. It remembers nothing.

## 8. The cases

| | Case | What is known |
|---|---|---|
| a | A scroll is pointed at, the mouse leaves | Name `holds`, count `now`. With an equal stack of look-alikes beside it: name `last` |
| b | Sorted while open | Names of look-alikes go. Sorted while closed: on opening, a place with another look loses its name, and a group with two or more changes loses all; the rest stays `last` |
| c | Two look-alikes exchanged | Other counts: two changes, the names go. Equal counts: nothing shows, and the names were `last` already |
| d | 10 used down to 7 under a window | 10 `last`. Uncovered: 7 `now`, the name stays |
| e | Three pages, two rows covered, one sold | Covered rows `last`. Rows around them moved: they are not known. Other pages `last`. A sale is told when it is seen |
| f | The coin is hidden | A mark at the shop's corner: open. None: open `last`, and after 2 seconds no shop |
| g | Another character | Withheld at the first doubt. Two looks agree: what was the old one's goes |
| h | A level misread once | The old one is `last` for a look, then `now`. No event |
| i | Another tab for 5 minutes | `last`. Back: looks and counts `now`, pointed names `last` |
| j | The same picture twice | Nothing is confirmed. Two looks lost: more can have changed between, so more becomes `last` |
| k | A plugin starts late | Its first message has everything, with ages |

## 9. The way there

1. **The interface first:** types of `game` and `picture`, the builder for tests. From here on plugins and the core are worked on side by side.
2. **The snapshot whole,** and the test of two orders. Answers as before.
3. **`rust/known` with `apply`** around today's rules, unchanged. Single values in `game`.
4. **The inventory as a list.** The Debugger with its setting, then Party Quester. The part of the item table that waits goes in here.
5. **Shops,** marks, labels. Then the Progression Tracker.
6. **The Market Analyzer,** once its move to TypeScript has ended on today's values.
7. **Today's `values` and the needless helpers go,** in Rust and in the kit.

The answer books hold through 2 and 3, since today's `values` go on being made. What differs later is named with its reason.

## 10. Where the designers disagreed

| Question | Said | Taken, and why |
|---|---|---|
| The name of a look-alike after the mouse left | Fable and Opus: holds, though an unseen exchange makes it wrong. Sonnet: `last` where an equal stack is there | Sonnet's: nothing wrong is ever shown as certain, and the name stays readable |
| When are names of look-alikes forgotten | Fable, Sonnet: two places changed. Opus: something left one place and arrived at another | Two changes within one group of look-alikes. Two potions used at once do not count, and an exchange with one used at the same time does |
| What a part is held by | Fable, Sonnet: its place. Opus: an `id` as well, as long as it is surely the same | The place. An `id` promises more than pictures can show. Whether the Market Analyzer's sales need it is open |
| The state asks the reader to look somewhere | Fable: perhaps, as a recorded question. Opus, Sonnet: never | Never |
| Everything worked out from a list of snapshots, without a state | Opus and Sonnet nearly took it | No: it needs forgetting, and that is a state again, hidden in each question |

## 11. Weak points

1. **Where a list stands** is the hardest part. A player's shop often shows its page only later, and lists with many equal entries fit at several shifts.
2. **A wrong rule is wrong for every plugin.** Today it spoils one.
3. **Two forms side by side** from step 1 to 7, and larger messages.
4. **Cost of reading without memory,** until it is measured.
