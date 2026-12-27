# Where Rust answers differently from Python 0.3 on purpose

The owner sees this list before the switch. Everything that is not here is a fault of the Rust version. Each entry: what, why, and which case of a book holds it.

| What | Python 0.3 | Rust | Why |
|---|---|---|---|
| A settings file with a tag that has no fitting value (`font_set: !!int`, `!!timestamp x`) | LeafPeek stops at its start with an error of the program | It is a broken file like any other, and the player is told so | A fault in Python, met only by somebody who writes such a tag by hand. Book `settings`, the cases marked `raises` |
