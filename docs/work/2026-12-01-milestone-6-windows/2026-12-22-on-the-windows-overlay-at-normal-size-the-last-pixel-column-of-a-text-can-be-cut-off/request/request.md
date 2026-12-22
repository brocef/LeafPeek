Seen by the Windows session on 2026-12-22, drawing cards in memory with real GDI text: at 1x, 10-pixel text is tight, letters touch, and the last pixel column of a final "t" or "o" is missing, because the measured width leaves it out ("chart" has ink to column 22, the picture is 22 wide). Not new.

The fix is in `leafpeek/platform/win/`, so the owner reviews it before a merge.
