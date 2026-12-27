# Where Rust answers differently from Python 0.3 on purpose

The owner sees this list before the switch. Everything that is not here is a fault of the Rust version. Each entry: what, why, and which case of a book holds it.

| What | Python 0.3 | Rust | Why |
|---|---|---|---|
| A settings file with a tag that has no fitting value (`font_set: !!int`, `!!timestamp x`) | LeafPeek stops at its start with an error of the program | It is a broken file like any other, and the player is told so | A fault in Python, met only by somebody who writes such a tag by hand. Book `settings`, the cases marked `raises` |
| `leafpeek recording info` of a recording whose `recording.jsonl` is empty | An error of the program (IndexError) | One line says what is wrong; an error's exit code | A fault in Python. Book `commands`, marked `fails` |
| `leafpeek recording moments` of a recording with a reason for no picture that this version does not know | An error of the program (ValueError) | One line says what is wrong; an error's exit code | A fault in Python. Book `commands`, marked `fails` |
| `leafpeek check-rules` of a folder that does not exist | "No forbidden names found.", exit code 0 | It is refused | A wrong path must not look clean. Book `commands` |
| The overview picture of `leafpeek recording moments` | Times in OpenCV's letters | Times in LeafPeek's own letters | OpenCV is gone; the list of moments is the same |
| One odd recording among many (an entry without a time, a header or last line that is not an object, a category that is not text) | `recording list` stops at it | It is listed as one that cannot be read, and the others are listed | A fault in Python. Book `recordings` |
| A label with U+2028 in it | It is saved, and then the whole `labels.jsonl` cannot be read | Lines end only at line ends, so it reads | A fault in Python. Book `recordings` |
| Replaying a recording with a kind of entry that this version does not know | It ends with a KeyError | The entry is passed over, as reading the entries does | A fault in Python. Book `recordings` |
| A broken `about.json`, or a byte in it that is not UTF-8 | Python's own error | "not a recording", as for other broken ones | A fault in Python. Book `recordings` |
| Two moments of the same name in one second | The second is not saved | Both are saved, the second under a name of its own | A fault in Python. Book `recordings` |
| A moment's recording that fails on a full disk | Its half-made folder stays | It is cleaned away, as captures do | A fault in Python. Book `recordings` |
| A window's mark found at exactly four places, one below the other | OpenCV reads the four rows as something else and says `not_open` | `off_screen`, with an area | A fault in how OpenCV is asked; it cannot happen in a real window |
| The words of an error at opening a file on Windows | "[Errno 13] Permission denied: ..." | "[WinError 32] ..." | Rust's say which refusal it was |
| Files on Windows | Removing a read-only file, replacing a file held with sharing for deleting, and moving a read-only file are refused | They succeed | How Rust asks Windows; nothing is lost by it |
| Headers of the local page's server | `Server` and `Date` are sent | Neither | Nobody reads them, and `Server` named Python's version |
| Malformed requests to the local page's server | Longer explanations | Plainer ones, the same numbers | The words were Python's own |
| A wrong request for the overlay's connection with a page | 400, 405, 426 or 505 | Always 400 | It is refused in every case |
| A file of the web app that is a link to nothing | 500 | 404 | There is no such file |
| Item icons kept on the disk | PNG as OpenCV packs it | The same pixels, packed otherwise, so their versions change once | Another packer |
| The first line of the log | Names Python's version | Does not | There is no Python |
| Progression Tracker: a kept session with a number beyond 64 bits, half a letter in a text, or an unknown field nested more than 900 deep | It goes on | It is set aside as a damaged one, and the file is kept | LeafPeek never wrote one |
| Progression Tracker: an event, a value or a setting of a kind that LeafPeek never sends (a gain without an amount, an inventory of null) | An error in the log or in the panel | It is left out, without a word | It cannot happen between LeafPeek's own parts |
| Progression Tracker: the EXP's percentage is there without the EXP, while there is a rate | The panel shows an error (KeyError) | "time to level" shows "-" | It cannot happen with LeafPeek's own reader, which gives both together |
| Progression Tracker: one gain message with a shortened name that could be of two things of which more were seen in the same picture | Which one it is given to changes from run to run (the order of a Python set) | Always the first by name | Python has no one answer. The book is made with Python in that order |
