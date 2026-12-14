# Windows bold letters: learn F, L, M, b and p from the name samples kept in play

The owner played with LeafPeek in development mode on 2026-12-14, and it kept 9 samples of description names it could not
read (`samples/bold14/` in the data folder). A dry run of `leafpeek description-font --font-set windows` over them takes
7 of the 9 lines and learns 5 new letters, F, L, M, b and p, losing none (25 in all). The owner asked for them to be
written (chat, 2026-12-14).

Do it as `docs/recordings.md` says: check each name taken against its picture by eye, run the tool without `--dry-run`, and
add the name line of each new picture taken to `tests/fixtures/windows/bold14/` with its name in `names.json`.

## Origin

The bold-letters item (2026-12-12-learn-the-bold-description-letters-from-windows-pictures), whose samples kept in play
are meant for exactly this (design section 12.5).

## References

- docs/recordings.md, "The bold letters of descriptions' names": the steps.
- The six new lines: Orihalcon Arbion, Meba, Cape INT Scroll: Chaos, Leather, Fragment of Magic and Firewood. The seventh,
  Earring Crit. Damage Scroll: Greater, is already committed. The two One-Handed Axe Attack Scroll samples were set aside
  because their letters touch ("tt").
