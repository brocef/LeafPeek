# LeafPeek, redesigned

## 1. The idea in ten lines

1. A reader is a pure function: **picture + what was asked → snapshot**. No memory, no second pass over pixels.
2. The snapshot says only what one picture shows. Every part is a value, a reason, or "not asked for".
3. A name the reader cannot get from one picture is **not guessed**: it hands over the picture (checksum, or a 32×32 tile) and lets the state name it.
4. The state is the one place that knows the game. Snapshots are applied to it, one at a time, in order.
5. A known thing is a value, when it was read, when it was first seen, whether it is visible now, and **what identifies it**.
6. Identity comes from content, never from place, so scroll and sort cannot confuse a slot with another.
7. Two looks are needed only where a rule says a value may change unseen. Everywhere else one picture is enough.
8. Knowledge ends by one table of rules: closed, stint ended, identity lost, superseded, no longer asked.
9. Plugins see their own interface: known values with their times, plus the raw snapshot only for the Debugger.
10. Nothing unknown is filled in. In doubt it is not known.

## 2. The snapshot

```ts
type Snapshot = {
  at: Time;                      // when the picture was taken
  askedFor: PanelName[];
  panels: Record<PanelName, Panel>;
  unread: { where: Area; code: UnreadCode }[];
  scale: Scale | { code: UnreadCode };
};

type Panel =
  | { kind: "closed" }
  | { kind: "open"; areas: Area[]; parts: Part[] };

type Part<T> =
  | { seen:   "value";   value: T;  at: Time; where: Area }
  | { seen:   "empty";                  where: Area }   // looked at, clearly nothing
  | { seen:   "covered"; sure: true|false|null; where: Area } // another window in front
  | { seen:   "unread";  code: UnreadCode; where?: Area }
  | { seen:   "notAsked" };                             // no plugin needs it

type Token = { checksum: string; box: Area; tile?: Tile };  // tile only for slots

type Slot  = { token: Token; name?: string; count?: number };
type Row   = { token: Token; name?: string; count?: number; price?: number };
```

*Seen* means `value` carries `at` (the picture's time) and `where`. *Empty* is a place looked at with nothing in it — different from *unread*, where a place was looked at and could not be made out. *Covered* says something else is in front; `sure:false|null` means the state of the cover is not certain. *NotAsked* is a part no reader ran for; it says nothing at all.

The reader may look for the shop's corner marks anywhere in the picture (a few numbers) so the hidden coin no longer needs memory. It may cut tiles for slots so the state can name them later. It keeps no memory of either.

## 3. The state

```ts
type Known<T> = {
  value: T;
  readAt: Time;      // picture that gave it
  seenAt: Time;      // first accepted
  visible: boolean;  // still in the newest picture
  by: ThingId;       // identity
};
type ThingId = Token | { token: Token; beside: ThingId }; // see below
```

A **list's parts keep identity by their token**, not by their row number. Sorting, scrolling and dragging move tokens; the state follows them. A token seen in no part of an open list and not covered is *scrolled away*: its value stays, `visible:false`, kept until the panel closes or the stint ends. A token no longer present while its list was wholly visible is *gone*, and that is an event.

A token is not always unique — two look-alike scrolls share one. Then identity is the token **plus the last ThingId seen beside it in the same layout generation**. A layout generation breaks on sort, tab change, scroll past an edge, or reopening. If a shared token cannot be told apart after a break, its id is `unclear` and the value is kept but marked as such; the Debugger shows it, plugins may not treat it as certain.

Only units with a rule wait a second reading (level, EXP, character name). Inventory, shops and descriptions are accepted at once.

## 4. The one step

1. Take the snapshot; note `at`.
2. Mark every known thing of an open panel `visible:false`. Nothing is deleted yet.
3. Resolve tokens to names with the state's learned table (grows here, never in the reader).
4. Apply values. Where a rule demands two looks, hold the value as pending; a second agreeing picture accepts it, a disagreeing one refuses it.
5. Match list parts by identity; mark *gone*, *away*, *unclear*.
6. Derive events (gain, loss, level-up, death, sale) from before and after.
7. End knowledge by the table.
8. Publish to plugins.

**What ends knowledge:** the panel is closed; the panel is no longer asked for; the stint ended; the identity check failed (all values of that panel lose `visible`, none is deleted); a read was refused (the old value stays, its old `readAt`, `visible:true`, and the refusal is recorded for the Debugger); the token is gone while its list was wholly visible.

Mesos stays a field of the inventory and of the NPC shop, with no time of its own, as today.

## 5. What a plugin gets

```ts
type View = {
  pictureTime: Time;
  newPictureTime: Time;
  known(name: ValueName): Known<unknown> | undefined;
  lookedAt(name: ValueName): Time;
  unread: { where: Area; code: UnreadCode }[];
  areas: Area[];
  scale: Scale | null;
};
type Plugin = (view: View) => void;              // the usual plugin
type RawPlugin = (view: View, snap: Snapshot) => void; // every_picture: true
```

`now` is gone: the Debugger is a `RawPlugin`. The core's inside — learner, whereabouts, remembered shops, following — is private; plugins rebuild what they need from `View` and their own memory, which is theirs, not the game's.

## 6. The cases

**a.** The scroll's token is known; its name came from the hover and is stored under that token. After the mouse leaves, the value stays with `visible:false`. The count is the last clear read, never a guess from the look-alike.

**b.** *Sorted while open:* tokens move, ids follow, no event. *Sorted while closed:* the picture did not change; on reopen tokens are matched again, and a shared token that cannot be told apart becomes `unclear` rather than swapped.

**c.** Same token, new place. By content nothing changed, so no event fires. That is the truth, and it is why place is never identity.

**d.** The count is `covered`; the old value stays, `visible:false`, no event. When uncovered, 7 is read and "lost 3" fires. While covered, nothing is inferred.

**e.** Rows keep ids by token. The sold row's token is gone from a wholly visible list: *gone*, one event. The two hovers are two reads; the first description stays with its old `readAt`, not visible. Pages keep their own ids; a page not open keeps its last rows, `visible:false`.

**f.** Openness is proved by the shop's area and rows, not by the coin alone. The corner marks, found anywhere, confirm it. If they are absent or two windows could match, the coin is `unread` and openness rests on the rows — the shop is not called closed.

**g.** The new character fails the identity check: all old values lose `visible`, the name becomes not-read. Two agreeing looks accept it. Until then no name is shown.

**h.** Level has the two-look rule. The first disagreeing read is refused; the old level stays with its old `readAt`; the refusal appears in `unread` and the Debugger. No event.

**i.** Changing tab ends the panel's knowledge (not asked, then closed). Five minutes later the snapshot is read fresh; tokens match where they can; counts and mesos are not carried.

**j.** The same picture twice: times advance, values agree, two-look rules accept, no events. Two looks lost in between: nothing is invented; `newPictureTime` shows the gap and `lookedAt` grows stale. A re-sent old picture is a fresh look and is idempotent.

**k.** A plugin started late gets the current `View` — every known value with its `readAt` and `visible` — and every snapshot from then on. It gets no history, and it can tell old knowledge from new.

## 7. Three weakest points

1. **Shared tokens.** Identical pictures make identity ambiguous, and `unclear` is a new thing every plugin must handle honestly. It is the price of refusing to guess.
2. **Tiles across the wall.** Thirty slots mean some 92 KB per picture at 5 a second. If that proves too heavy, own-capture naming loses its proof and falls back to checksums, which cooldowns and browsers cannot use.
3. **The table of rules that need two looks.** It is policy living in the state, and a plugin cannot see why a value lagged. It couples the reader's speed to what the state accepts, and it will grow.
