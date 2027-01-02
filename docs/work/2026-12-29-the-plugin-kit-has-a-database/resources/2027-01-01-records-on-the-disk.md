# Proposal: a plugin's database stays on the disk

1 January 2027. Measured on the Mac (M5 Max) in headless browsers, load 2.6 to 4.4; what is reckoned says so. All numbers, and what was not tried: `2027-01-01-records-on-the-disk-measurements.md` beside this file.

## Recommendation

**Keep the file in IndexedDB as Blobs, and let SQLite read pieces of them at once.** A Blob is a handle on bytes that the browser keeps in files of its own. A worker can read a piece of one without waiting (`FileReaderSync`), and the plugin's shut-in worker may be handed one. So SQLite stays where it is, and **`ask`, `change` and `whole` still answer at once.**

**It needs a store that is arranged for it.** Today the rows for one item lie all over the file. Ordered by item, the same year takes 45 MB in place of 122 (tried).

| One shop opened, SQL alone, empty cache | Reads | Middle | Longest |
|---|---|---|---|
| Today's store, from Blobs (5 shops, cache of 16 MB) | 9,200 | 918 ms | 1,021 ms |
| **Arranged store, from Blobs** (40 shops, 8 MB) | 73 | 13 ms | 27 ms, 38 in one run |
| Arranged store, all in memory | – | 7 ms | 17 ms |

With the plugin's own work I reckon under 50 ms to the labels. The limit is 100.

## The ways (arranged store, cache of 8 MB, Chromium)

RAM is what page, a small stand-in for the reader, and plugin take beyond an empty page.

| Way | Shop: middle / longest | RAM | `ask` | Records and risk | Work |
|---|---|---|---|---|---|
| **Blobs in IndexedDB** | 13 / 38 ms | 114 MB | at once | saved together with LeafPeek's other files; a new form of storing | middle |
| WebAssembly that waits (JSPI) | 17 / 152 ms | 120 MB | promise | today's form of storing | middle; drawing must learn to wait |
| Worker of LeafPeek's own, browser's private files | 8 / 25 ms | 46 MB | promise | not saved together with the other files; not IndexedDB; a stranger's SQL runs in LeafPeek's origin | large |
| Ask again | 35 / 59 ms | not measured | promise | today's form; up to 288 rounds for one statement, 27 s for the totals of all items | middle |
| Shared memory | not measured | – | at once | two headers on every page with LeafPeek, which limit what it embeds and opens | middle |
| To compare: today's store in memory | 15 / 105 ms | 175 MB, and 122 in the reader (reckoned) | at once | | |

- **JSPI** is in Chrome and Edge since 137 and in Firefox since 153. I found no source for a released Safari. It is the way to fall back on.
- **Blobs in Firefox and WebKit** work too: 14 ms (longest 31), and 40 to 49 (one shop only).
- **Cache: 8 MB.** With 2 MB a shop takes 40 ms (longest 87) and RAM rises, since so much is read again. 16 gains little.

## What speaks against it

- **114 MB is not little.** Most of it is the browser's own, which clears up slowly after reads. But it no longer grows with the records.
- **Damaged files.** Reading a shortened file in the usual way (`arrayBuffer()`) hung Chromium or closed it; `FileReaderSync` gave a clean error each time. WebKit gave fewer bytes without an error. So LeafPeek reads only by `FileReaderSync`, and checks each block's length and checksum.
- **WebKit's storage grew to 16 GB** in two runs, probably from the way the trial rewrote old Blobs (assumed, not looked into). Step 2 has to settle it, with a test on the room used.
- **The disk was warm.** A cold one adds some 7 to 40 ms for a shop on an SSD, about a second on a hard disk (reckoned). Windows was not tried.

## How it works

- **On the disk:** Blobs of 8 MB, and one small Blob with the changed pages for each save. A list says where each page lies. Out-of-date Blobs are written anew one at a time (0.2 s in Chromium).
- **A visit written:** 2 to 7 ms for the change, 2 to 10 for the save in one copy, 0.4 MB.
- **The reader** keeps the list, and changed pages until the next save. They go into one transaction with its other files. The plugin keeps them until that is confirmed.
- **The second copy stays.** A bad block ends the plugin, and the reader goes on with the other copy as it does now.
- **After a fault in LeafPeek's program** the new one gets the list and the unsaved pages.
- **Opening:** 10 to 26 ms. `quick_check` reads everything (0.15 s for 45 MB, 1.8 for 122). With checksums it is needed only for a file from elsewhere or from an older version.
- **Deletion** can happen while a plugin reads: old handles stayed readable. **Export** goes block by block.
- **With Node** SQLite reads the real file in pieces; a save writes a new file and renames it. **The overlay** only draws and does not change.

## What an author notices

- **The calls stay.** `saved()` can now mean that the disk has it.
- **One change may touch 32 MB at most,** else `"too much"`. Large conversions go in portions.
- **The guide says:** order tables by what is asked, and keep totals in a table. Totals of all items took 2.5 s.

## Steps 1 to 6

| Step | Stays | Changes or goes |
|---|---|---|
| 1 | statements, values, limits | the search for changed parts becomes a file layer |
| 2 | the rules for a hand-over | the file in the reader's memory goes |
| 3, 4 | all | |
| 5 | calls, errors, tests | the inside of opening and saving |
| 6 | policy, messages, room, the notice of what was not kept | **the new start after a large change goes;** Blobs are let through, towards the plugin only. **Not to be merged as it is** |

## Steps to build it, each merged by itself

1. The file layer in `rust/kit-store`, with checksums.
2. Blobs in the store, in both copies: damage, tidying, deletion, in three browsers.
3. The reader keeps only the list.
4. Kit and step 6 joined to it. Plugins then have databases in the browser.
5. Measured on the Windows PC, also right after its start. **Above 100 ms for a shop: stop, and look at JSPI.**
6. Node.
7. The Market Analyzer's arranged store. The kit must first be able to read an old file while it writes the new one.

## What only the owner can decide

1. **Is about 115 MB enough of a saving,** if it stays so however many records there are? Private files would take 46, with the drawbacks above.
2. **May a shop's places go after 30 days?** The 45 MB rest on that. Prices, amounts and sales stay, but the dates of some old sales may depend on them.
3. **May `rust/kit-store` have two more `unsafe` places?** One makes the file layer known to SQLite, one is the call that reads. I know of no safe way.
