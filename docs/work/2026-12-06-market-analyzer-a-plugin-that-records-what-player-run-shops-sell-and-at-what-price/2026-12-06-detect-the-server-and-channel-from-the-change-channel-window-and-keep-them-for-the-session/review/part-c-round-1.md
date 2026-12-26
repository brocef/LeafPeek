---
verdict: rejected
judges: 1
---

# Review round 1 of part C (25 December 2026)

Two reviews read round 1's code. The author of the change wrote down their findings here as the orchestrator passed them on, and what was done about them in `implement/part-c-round-2.md`. The orchestrator did not accept the change until these were mended.

| # | Finding | Checked | Done |
|---|---|---|---|
| 1 | While the world is unknown, a shop has the newest visit's prices, even where its seller was seen only in the other world: 50% too dear showed as 50% under the market (both reviews) | Right. The spec asked for it | Mended, and the spec changed |
| 2 | The page never names a world, and says "every shop's prices" | Right | Mended, once two are on record |
| 3 | `leafpeek price` does not say which world it uses | Right | Mended |
| 4a | The guide does not say at which window size the world is read | Right | Added: 1366 x 768 |
| 4b | The release note says "some days", and not that visits without a world count in neither once a name is seen in both | Right | Both said |
| 4c | Round 1's record: the wrong shop "until the seller is seen in the other one too" | Right: the false sale stays. Run: none 10, Zenith 5, Windia 5 keeps a sale of 5 | Corrected there, and a known limit |
| 5 | A stored world that is no valid UTF-8 stops every later visit from being saved | Right, and a seller that is none did the same | Both mended |
| 6 | Windia 10, none 5, Windia 5, then Zenith: the sale leaves the prices | Right | Known limit, with the reason. A test holds what happens |
| 7 | An older LeafPeek that writes after a visit with a world stores a sale twice | Right, run | Known limit |
| 8 | A visit without a world within 60 seconds joins the one before | Right | Known limit |
| 9 | No test of an unknown world at a seller known only in the other one | Right | Added |
