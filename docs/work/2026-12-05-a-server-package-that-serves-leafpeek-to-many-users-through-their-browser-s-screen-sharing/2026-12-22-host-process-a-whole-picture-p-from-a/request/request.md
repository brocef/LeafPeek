On a server, message `P` carries a PNG written by a stranger's browser, and goes to the decoder with few checks. Found in the reviews of part 6a (2026-12-22), whose message `H` gets checks of its own in `leafpeek/frames/parts.py`:

- Hidden data: 7 MB of compressed text around a small picture held the decoder for 5.6 seconds.
- A stream padded with empty compressed blocks took 12 seconds at the largest size (on a loaded Mac, through `H`'s checks; `P` has no such check either).
- Each damaged PNG makes the decoder's library write a line to standard error, which could fill a server's log.

Use the checks of part 6a for `P` too, where the pictures come from a server's users. Pictures that LeafPeek's own page and the capture agent send must go on being taken.

**Needed before** a server is opened to the internet.
