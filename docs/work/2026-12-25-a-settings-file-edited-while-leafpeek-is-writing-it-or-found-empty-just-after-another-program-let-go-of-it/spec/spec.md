# Spec: an edit of a settings file is not written over

## Behaviour

1. **Between the tries of a write** (`File._write`): just before each try to replace the file, it is looked at again. When it is neither gone nor what LeafPeek last took in, nothing is written and no further try is made: another
   program has saved it. `check` takes that edit in, after two looks as ever, and puts the waiting changes of the displays on top. A file that is held at that look is not replaced in that try.
2. **An empty file is not believed at one look**, since a program that saves empties the file first.
   - `set`: the change waits, as on a held file, and the player is told. `check` writes it once the file is the same at two looks. A file that stays empty is filled with the defaults and the change, a second or two later than today.
   - `open`, and `read_values` (which LeafPeek's commands and the choice of the data folder use): the file is looked at a second time after 0.1 seconds.

## Left as it is

- An edit saved in the instant between the look and the replacing, well under a millisecond apart, is still written over. No lock would help: editors do not ask for one.
- A file that is half written but not empty is believed by `set`, if it reads as valid. Settings files are a few kilobytes, which programs write in one piece.
- When LeafPeek stops and the player saves between its last tries, the edit is kept and the display's change is not, since no `check` follows. The player is told which settings were not saved.
- A file that is gone for an instant while another program replaces it is made again. That program's own file then takes its place, and `check` takes it in; the change made just then is lost.

## Criteria

Tests in `tests/test_held_files.py`: an edit between the first and second try, and the second and third, is taken in and the change is kept; an empty or damaged content there is left alone; a file held at the look is not
replaced; a deleted one is made again; an empty file at a click and at the start; one that stays empty is filled. No answer to a click gets noticeably slower.
