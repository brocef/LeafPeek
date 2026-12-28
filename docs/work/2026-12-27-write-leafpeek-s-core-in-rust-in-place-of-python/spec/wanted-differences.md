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
| Progression Tracker: a sum of EXP or mesos that passes 2^63 because an edited kept session begins just below it | It goes on | It stays at 2^63 - 1 | It cannot be played |
| Progression Tracker: an event, a value or a setting of a kind that LeafPeek never sends (a gain without an amount, an inventory of null) | An error in the log or in the panel | It is left out, without a word | It cannot happen between LeafPeek's own parts |
| A settings file or `plugin.yaml` with a tag other than `!!str`, `!!int`, `!!float`, `!!bool` and `!!null`: `!!set`, `!!binary`, `!!timestamp`, or a single `!` | It is read | It is a broken file, and the player is told the line | No file of LeafPeek has one, and nobody writes one into a setting. Tool `answers_host_plugins.py`, class `NotRead` |
| The same with the name `<<` without quotes (one mapping taken into another) | It is read | It is a broken file, and the player is told the line | As above |
| The same with a line that begins with `%TAG` | It is read | It is a broken file, and the player is told the line | As above. `%YAML 1.1` is read |
| `!!int` before digits of another script, or before sixtieths with a sign or of ten digits (`"1:-5"`) | It is read | It is a broken file | Only Python's own `int` takes them for a number |
| A settings file with a value that PyYAML itself stumbles over: `!!bool maybe`, `!!int ""`, or a fraction written in more than about 170 sixtieths (`1:59:59…:59.5`) | LeafPeek stops with an error of Python's own | It is a broken file | A fault in Python. Book `host-plugins` |
| Half an emoji in a settings file (`"\ud83d"` without its other half) | It is kept, and written back in the same way | It becomes U+FFFD | No text in Rust holds half a letter. A whole pair becomes its emoji |
| Half an emoji in a text setting that a display sets | It is written to the file and passed on to the plugin | The setting stays as it is, and an error is in the log | As above. No keyboard gives half an emoji |
| Lists nested 481 to about 490 deep in a settings file | They are read | It is a broken file | Python's own limit hangs on how deep it stands in its work |
| Fetching item icons on a Mac | Python's own https: a proxy named in the environment is used, one try | macOS's own https: the proxy of the system's settings, an empty `Accept-Language`, and a second try when a connection closes without an answer | Rust has no https of its own, and no package is added for it |
| A picture of the game in a pixel format that is not known | An error of the program | "The picture failed", as for other failures | A fault in Python; it has not been seen |
| Ending a program, with all that it started, on a Mac | One signal to its group. macOS can miss a program that is being started at that moment, which then goes on running | The signal is repeated until the group is empty, for about a second at most | A fault in Python: in 5 of 40 tries something stayed. Test `ending_a_program_that_starts_others_again_and_again_leaves_none` in `rust/mac/tests/processes.rs` |
| A price of 2 to the power of 70 in a player's shop | The visit cannot be stored, and is tried again until it is given up | The row counts as one that does not read, and the visit is stored without it | No reader gives such a number; the game's own limit is far below. Book `market`, one evening left out |
| The local page's server when its port fails for good | It tries again at once, without end, and keeps a processor busy | It waits 0.05 seconds before each new try | Nothing is lost by it. No test holds it |
| Closing the overlay's connection with a page while a thread of it hangs | It waits without end | It waits 4 seconds at most; nothing is told after it either way | A program must be able to end. Test `after_closing_nothing_is_told_any_more` in `rust/server/tests/link.rs` holds that nothing is told |
| Progression Tracker: the EXP's percentage is there without the EXP, while there is a rate | The panel shows an error (KeyError) | "time to level" shows "-" | It cannot happen with LeafPeek's own reader, which gives both together |
| Progression Tracker: one gain message with a shortened name that could be of two things of which more were seen in the same picture | Which one it is given to changes from run to run (the order of a Python set) | Always the first by name | Python has no one answer. The book is made with Python in that order |
| A picture of the game on Windows that cannot be copied, as after the graphics card was reset | The capture goes on as it is, and each next picture can fail in the same way | The capture is started anew at the next picture | Starting it costs little. Test `a_session_in_trouble_is_given_up_and_the_next_grab_starts_another` in `rust/windows/tests/grab.rs` |
| The exit code of a program on Windows that Windows itself ended (0xC000013A) | 3221225786 | -1073741510, the same 32 bits with a sign | So Rust gives them; LeafPeek only prints them |
| A program on Windows that LeafPeek started and whose handle is let go | It goes on until LeafPeek ends | It ends, with all that it started | Nothing that LeafPeek started may be left over. Test `a_program_that_nobody_holds_ends` in `rust/windows/tests/here.rs` |
| A program on Windows that is to outlive LeafPeek, where Windows does not let it leave LeafPeek's job | It is started all the same, with a line in the log | It is started all the same, without the line | The package that starts programs keeps no log |
| Why a web site's certificate is not accepted, on Windows | OpenSSL's words | LeafPeek's own: "nobody whom Windows trusts vouches for it", "it is for another name", ... | Windows checks it, and gives a number |
| A pipe or device in the LeafPeek folder under the name of a file | It is no file: it is passed over | It counts as a file in lists and sums of sizes; icons are read from regular files only | Nobody has one there. `Files::is_file` in `rust/files/src/lib.rs` |
