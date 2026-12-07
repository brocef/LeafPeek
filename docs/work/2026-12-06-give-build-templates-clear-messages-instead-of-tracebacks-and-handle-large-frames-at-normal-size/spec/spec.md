# Spec: clear refusals from build-templates, and tall frames at normal size

## Design

1. **One line for each refusal.** The tool raises `Refused` (a `ValueError`) for every reason it can name; `run` catches only
   that, prints `build-templates: <frame>: <reason>; nothing was written` on standard error, and returns 1. Any other error
   (a bug) still shows its traceback.
2. **Nothing written on a refusal, in the full build too.** The full build wrote the label pictures (`hp.png` and the
   others) from the first frame before checking the rest; they are now written at the end with the other files.
3. **Frame names.** `RECORDING:FRAME` is split at its last ":"; a name without one, or with either side empty, is refused
   with an example. A labelled frame whose picture is missing is refused naming the file. The full build refuses a frame
   without a label, or without a status bar, instead of failing with a KeyError or an AttributeError.
4. **An empty level.** A label whose level is `null` is refused as "no label with the level".
5. **Tall frames.** The status bar is looked for at the frame's own size first; only when it is not there, and the frame is
   1440 or more tall, is the frame halved, with the exact-double check of the badge as before. When neither shows a bar:
   "no status bar at the frame's own size, nor in the halved picture".
6. **The data test** of the level-up from 44 to 45 requires exactly frames 000063 to 000065 to have no bar.

## Acceptance criteria

1. Each refusal (a differing digit, an unchecked label, not an exact double, a level that does not fit, a bad frame name, a
   missing picture, an empty level, the full build's missing label) exits 1 with exactly one line on standard error that
   starts `build-templates: `, and nothing on standard output, and changes no template file.
2. A frame 1440 tall at normal size adds its digit; a doubled frame (no bar at its own size) is still halved.
3. The tests fail before the change (11 of the 13 refusal tests, and the tall-frame test).
4. The data test passes; the existing tests pass.

## Records

`tools/label-and-build` already names `--levels-only`; its wording does not change. `docs/recordings.md` and the design's
list of tools say how a refusal looks and that a tall frame at its own size is used as it is.
