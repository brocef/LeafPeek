## What is wrong

Found by the Windows agent while planning the bold12 item, 2026-12-15. On Windows,
`leafpeek description-font --font-set windows --dry-run` over the 146 kept samples plus the task and report folders writes
nothing: "the letter 'f' has 2 inks: committed fragment-of-magic.png, sample 33 (Piece of Ice); sample 39 (Blue Calaf)".

The same survey found that names still mostly do not read on Windows: of 1,689 Windows frames, 3 of the 255 with a description
read a name, and 2 of the 19 equipment descriptions (Sai, Lollipop).

## What is asked

Find why two samples give 'f' different inks (a letter pair that touches, a mislabelled sample, or a real second shape such as
a ligature or a different neighbour's overlap), fix the cause or the sample, and get the tool writing the windows bold14 letters
again. Then measure how many Windows descriptions read their name, and report it.

## Origin

The bold-letters item (leafpeek.work/2026-12-01-milestone-6-windows/2026-12-12-learn-the-bold-description-letters-from-windows-pictures),
at qa. Its qa waits on this. The bold12 item depends on names reading only in part (its spec labels value lines without names).
