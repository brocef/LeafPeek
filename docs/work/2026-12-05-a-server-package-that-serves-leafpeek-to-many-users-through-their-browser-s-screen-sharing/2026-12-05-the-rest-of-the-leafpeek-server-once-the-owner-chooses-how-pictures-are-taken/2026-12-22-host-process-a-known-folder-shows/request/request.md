`leafpeek/host/hide.py` promises that a folder LeafPeek knows never shows in a player's logs or views. In these forms it still does:

- in the encoded part of a web address: `?folder=%2Fdata%2Faccounts%2F17&v=1`, `%22%2Fdata…`, `file%3A%2F%2F%2Fdata…`, in LeafPeek's own lines too;
- after a sign that JSON wrote out, such as `\u300c/data/…` or `\ufffd/data/…`, in a plugin's lines.

**Seen only in made-up texts.** Nothing LeafPeek writes today is known to do it: the host process makes no web requests. A plugin that does could put such an address in its log.

**Take care:** the patterns there are long already. Prefer a simpler rule over one more form, such as looking at a decoded copy of the text.

**Also to look at:** a plugin's panel can show an error's text with a path in it, when its drawing fails (the plugin library writes `TypeError: …`). On a server the player sees that.

Origin: the second review of server part 1, and its worker's report.
