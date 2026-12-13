# Bold description letters on Windows

On Windows the game smooths bold text (item descriptions, bold12 and bold14) in a way neither GDI nor FreeType reproduces: Windows
part 4's probe ran tools/build_letters.py with Windows' own arial.ttf and arialbd.ttf (version 7.07) and got the shared letters
exactly, which do not read the Windows description box. The letters must be learned from labelled Windows pictures: a tool about
the size of leafpeek minimap-font with tests, writing an overlay to templates/windows/, and labelling 20 to 40 descriptions. The
win-fonts-descriptions task's results (Windows part 4) are kept for it. Whole frames stay on the Windows PC; only cropped panel
areas may be committed.

## Origin

Plan review 1 of Windows part 4, 2026-12-13, and its build_letters.py probe.
