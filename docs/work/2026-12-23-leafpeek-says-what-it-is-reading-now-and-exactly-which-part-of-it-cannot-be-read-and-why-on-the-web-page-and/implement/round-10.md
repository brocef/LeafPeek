# Implement round 10: the first review's findings on step 4

Branch `host-now`, after daff1a8c. Not merged. Each point is a commit of its own.

## What changed

- **Nobody said it.** The Market Analyzer's `explains` in `plugin.yaml` named every part of the item details beside a shop, also those of which it says nothing. The overlay's line gave way all the same.
  A plugin now marks what it draws (`leafpeek.plugin.Explains`), with the reader, part and code of each thing that it tells of.
- **"Not in the picture" of an open box.** A box of which nothing reads has an entry in `now` from the first picture, and the page goes by that. Where too many places look like item details (`gave_up`),
  the host sends no entry until that is said.
- **Somebody's own reader on one of LeafPeek's panels** gets the general words, and its facts are not looked at.
- **Faults in turn.** Each part that does not read has its own time, and a sentence is made of those that have failed for a second.
- **The seller's sentence** no longer stands twice on the Overview.
- **A line of a test that tested nothing** is an assertion now.

## Autonomous decisions

1. **The mark replaces `explains` in `plugin.yaml`.** Nothing had been released with it. It is smaller for an author: one word around the part, with entries of `state.unread`.
2. **The mark is sent beside the panel** and not in its parts. An older host refuses a part with a field that it does not know, and criterion 10 wants a new plugin to work there.
3. **The Overview leaves out the marked parts alone,** and no longer whole groups (decision 6 of round 9). So the Debugger's card there shows again what it reads of an item.
4. **Lines of the stats without a name are counted,** and are not told apart by their number: the sentence names none, and is true whichever line it is.

## Open

- **One part that fails for another reason in every picture** is still not said, since no reason holds for a second.
- **A long card of the Debugger** shows its first lines and how many more there are. LeafPeek's line gives way also to a marked line among the rest.

## Checked

- The test over the real Market Analyzer and a real overlay (`tests/test_market_under_mouse.py`) goes through every code of the item details. On the code before, 12 of its cases failed.
- Each new rule was broken once, and a test failed each time.
- **Not run:** the full suites, `npm run test:full`, anything on Windows, and no new pictures of the page or the overlay were looked at.
