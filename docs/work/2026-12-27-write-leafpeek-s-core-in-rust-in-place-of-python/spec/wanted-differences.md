# Where Rust answers differently from Python 0.3 on purpose

The owner sees this list before the switch. Everything that is not here is a fault of the Rust version. Each entry: what, why, and which case of a book holds it.

| What | Python 0.3 | Rust | Why |
|---|---|---|---|
| A settings file with a tag that has no fitting value (`font_set: !!int`, `!!timestamp x`) | LeafPeek stops at its start with an error of the program | It is a broken file like any other, and the player is told so | A fault in Python, met only by somebody who writes such a tag by hand. Book `settings`, the cases marked `raises` |
| `leafpeek recording info` of a recording whose `recording.jsonl` is empty | An error of the program (IndexError) | One line says what is wrong; an error's exit code | A fault in Python. Book `commands`, marked `fails` |
| `leafpeek recording moments` of a recording with a reason for no picture that this version does not know | An error of the program (ValueError) | One line says what is wrong; an error's exit code | A fault in Python. Book `commands`, marked `fails` |
| `leafpeek check-rules` of a folder that does not exist | "No forbidden names found.", exit code 0 | It is refused | A wrong path must not look clean. Book `commands` |
| The overview picture of `leafpeek recording moments` | Times in OpenCV's letters | Times in LeafPeek's own letters | OpenCV is gone; the list of moments is the same |
