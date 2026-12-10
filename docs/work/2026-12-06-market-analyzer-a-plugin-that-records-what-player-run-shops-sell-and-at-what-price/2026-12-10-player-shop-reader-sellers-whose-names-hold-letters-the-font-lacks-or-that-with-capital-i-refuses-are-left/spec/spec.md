# Spec: Player-shop reader: sellers whose names hold letters the font lacks, or that with_capital_i refuses

## Capability changes

| Capability | Now | After | Why |
|---|---|---|---|
| `leafpeek.capabilities/reading/player-shops` | Partial | Partial | a seller's name that `with_capital_i` cannot decide (a capital followed only by l's, such as "Vl") is read with each such letter as l instead of being left unread; a seller's name that matches no single text in the names font is still left unread, and is now counted in the log line with its own number |
| `leafpeek.capabilities/plugins/market-analyzer` | Partial | Partial | its Gaps say that a shop whose seller's name cannot be read at all is not recorded, and that the reader's log counts them |

No taxonomy terms change.

## Problem

The seller's name is read by `_seller` (`leafpeek/builtin/player_shop.py:246-252`), which calls `_only` with
`centred=True` (`:193-209`). `_only` returns None (unread) when:

- any pixel of the box is neither the white ink nor the box's blue, or there is ink in the box's first or last two
  columns (`:198`): a cover;
- the ink is not exactly one text of the names font (`_text`, `:183-190`, `limit=2`): a character the font lacks, a
  cover of white, or ink two texts fit;
- the text does not begin where the game centres it, or holds a space (`:206-208`); only these are counted, by
  `_Refusals`, in a log line at most once a minute (`:92-117`);
- `with_capital_i` refuses it (`:209`). `with_capital_i` (`leafpeek/builtin/gain_messages.py:74-87`) returns None for any
  word that is a capital followed only by l's, except "All": "Vl", "Ell", "Kl", and "Al9" (the digit ends the word).

A seller that reads None opens no visit: `Visits.see` does anything only when `seller` is set
(`leafpeek/plugins/market_analyzer/visits.py:194-195`), so the shop is not recorded. The overlay shows "A player's shop
(seller not read)" for it (`leafpeek/plugins/market_analyzer/main.py:184-186`).

The `with_capital_i` refusal is needless for a seller. Its job is to choose between a capital I and a lowercase l for a
name looked up in the item table. A seller is only compared with other sellers and with the character's name. The
own-shop rule uses `same_name`, which folds I into l (`leafpeek/plugin.py:101-107`). Every other comparison is exact: the
visit keys (`visits.py:183-201`), the store's lookup of a shop's last visit (`leafpeek/plugins/market_analyzer/store.py:159`,
`seller = ?`) and the price rules (`leafpeek/plugins/market_analyzer/prices.py:46-62`). What keeps them safe is that the
reading is fixed by the pixels: the same name always gives the same reading (corrected after plan review 1; see
"Changes after plan review 1").

## Measurement (2026-12-10)

A script in the session's scratch folder read every PNG frame in `~/LeafPeekData/recordings` and `~/LeafPeekData/debug`
in place (6,824 frames; it wrote nothing there and printed counts only, never a name or title), ran the player-shop
reader, and sorted each frame showing a shop window by the first check its seller's box failed.

- 1,404 frames show a player shop window, in 23 recordings. The seller was read in all 1,404: none was unread for a
  cover, a character the font lacks, two fitting texts, centring, a space or `with_capital_i`.
- They show 11 distinct sellers. The white ink in each one's box, taken as a fingerprint, was the same in every frame
  of that seller (one fingerprint per seller, across up to 11 recordings), and no fingerprint belonged to two sellers.
- The log files in `~/LeafPeekData/logs` hold no line of the refusal count.

So, in what has been recorded, an unread seller does not happen. Character names seen are letters and digits, all of
which the names font has (the capital I is read as l); that the game allows no other character in a name is an
assumption, not checked.

## Goals

1. A seller's name that `with_capital_i` refuses is read as the font reads it, each I-or-l as l, so the shop is
   recorded like any other.
2. A seller's name refused because its ink matches no single text in the names font is counted in the reader's log
   line, separately from the centring and space refusals, with no name, so that such shops become visible if they occur.

## Non-goals

- Recording a shop whose seller cannot be read at all, under a stand-in seller or a fingerprint of the name's pixels.
  Rejected (Design, "Options weighed").
- Changing `with_capital_i` itself, or how the title and row names use it: they still go unread when it refuses.
- Adding characters to the names font, or the colour, edge, centring and space checks.
- Counting covered sellers (a pixel of another colour, or ink at the box's ends): the pointer passing over the box is
  ordinary and would fill the log.
- Anything in `visits.py`, `store.py` or the Market Analyzer's form of a seller: it stays a string.

## Design

### The `with_capital_i` refusal

In `_only`, for centred text only (the seller), when `with_capital_i(raw)` is None the reading is `raw`, the font's
own text, in which every letter that could be I or l is l. When `with_capital_i` gives a text, that text is returned, as
now ("VlP" still reads "VIP"). The title and row names are not centred and keep returning None.

Two players whose names differ only by I and l ("Vl" and "VI") have the same pixels, as capital I and l look the same,
so no reading can tell them apart. The font's reading is fixed by the pixels, so the same name always reads the same, and
two names share a reading only when the screen shows them the same. `with_capital_i` choosing one spelling already joins
such names today, for every name it can decide ("VlP" and "VIP" both read "VIP"). So this adds no new way to mix two
shops, although the store, the visits and the prices compare sellers exactly.

### Counting the names that match no text

`_Refusals` keeps two counts since its last line: `centring` (as now: not centred as the game centres it, or holding a
space) and `unmatched` (centred text whose ink is not exactly one text of the names font, `_text` giving None). `add`
takes which one. The line, still at most once a minute and still written by `write_due` at the next reading a minute
later, reads:

`player shop: <total> seller name(s) left unread (<centring> not centred as the game centres them or holding a space, <unmatched> matching no single text in the names font)`

Only the seller is counted; a title or row that matches no text is not.

### Options weighed for a seller that cannot be read at all

- **A stand-in seller** (one fixed string for every unreadable name). Every such shop would share one identity: on the
  same server, one would continue another's visit within 60 seconds (`JOIN`, `visits.py:22, 200-201`), and each visit
  would be compared with a different shop's last visit (`store.py:159`), so stock that differs between two shops would be
  counted as sales. Prices would treat them as one shop (`prices.py:46-48, 62`). Rejected.
- **A fingerprint of the name's pixels** (a hash of the white ink in the seller's box). Measured stable: one per seller,
  none shared. But it would be shown as the seller on the overlay and the web page, which need a name; the own-shop rule
  compares with the character's name (`visits.py:63-66`), so the player's own shop with such a name would be counted as
  another's, not cut into parts, and its own rows would set the market price its rows are judged against
  (`main.py:146-153`, `leave_out`); and a game update or another display that changes one pixel would split one shop in
  two. With no such seller seen in 1,404 frames, this is not worth it now. Rejected; the log count added here shows if
  it becomes needed.
- **Not at all, counted in the log.** Chosen for the names that match no text.

## Acceptance criteria

Tests are in `tests/test_player_shop.py` and use its helper `_seller_window(text, right=0)`.

1. `player_shop._seller(_seller_window(name)) == name` for each of "Vl", "Ell" and "Al9".
2. `player_shop._seller(_seller_window("VlP")) == "VIP"`, and every existing seller test passes unchanged.
3. With `ink = font().draw("Vl", width=40, start=2)`, `player_shop._only(ink, ~ink)` is None (a title or row name that
   `with_capital_i` refuses stays unread).
4. A window made by `_seller_window("Keeer")` whose seller box is then filled with the box's blue
   (`np.array(player_shop.SELLER_BLUE, np.uint8)[:, None]`) and given a white square at box rows 4-6, columns 41-43,
   reads seller None. With a fresh `player_shop._Refusals()` put in place whose `logged` is set to the current clock (so
   no line is written yet), that reading leaves its `unmatched` count at 1 and its `centring` count at 0.
5. With the clock replaced as in
   `test_sellers_refused_by_the_centring_or_space_check_are_counted_and_logged_once_a_minute`, one centring refusal and
   one unmatched name give one log line containing "2 seller name(s) left unread (1 not centred", "1 matching no single
   text in the names font", and neither "Keeer" nor any drawn name. The two existing refusal tests pass with their
   expected numbers.
6. `tests/test_player_shop.py`'s tests that read the owner's recordings pass (they run where the recordings are), and
   rerunning the measurement script finds the seller read in all 1,404 frames with a shop window.
7. `docs/capabilities/reading/player-shops/description.md` and its Gaps, and the market-analyzer capability's Gaps, say
   what this spec's Capability changes table says; `player_shop.py`'s module docstring and `_Refusals` docstring describe
   the two counts and the seller's I-or-l reading.
9. The same name that `with_capital_i` cannot decide, drawn in two separate windows, gives the same reading each time
   (added after plan review 1).
8. `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` and `tcw validate` pass. `git diff --stat` touches
   only `leafpeek/builtin/player_shop.py`, `tests/test_player_shop.py`, the two capability records and this item's
   folder.

## Risks

- A white cover over the seller's box that matches no text now counts in the log. That is a count, not a wrong reading;
  if it turns out to be common, the line can be split by cause later.
- A cover of exactly the box's blue that leaves a centred "Vl"-like text with no space would now give that text
  instead of nothing. A cover like that over any other name already gives a wrong name today; the centring and space
  checks make it unlikely, and it has not been seen.
- The seller "Vl" is shown as "Vl" on the overlay and the web page even when the player's name is "VI".

## Changes after plan review 1

From the plan review comment of 2026-12-10T18:04 (orchestrator decisions):

1. The spec said sellers are only compared with I and l folded into one letter. That was wrong: only the own-shop rule
   (`same_name`) folds them. The store (`store.py:159`, `seller = ?`), `Visits.ended` (`visits.py:183-201`) and
   `prices.py:46-62` compare sellers exactly. The Problem section and the Design's `with_capital_i` section now give the
   real reason the change adds no new way to mix two shops: the font's reading is fixed by the pixels, and capital I and l
   have the same pixels, so only names the screen cannot tell apart share a reading, which `with_capital_i` choosing one
   spelling already does today.
2. Acceptance criterion 9 is added: the same undecidable seller drawn twice gives the same reading (plan step 1's test).
