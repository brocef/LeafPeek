## Changed

- The browser share keeps up with LeafPeek: its page sends a new picture each time LeafPeek has taken the last one, up to 4 a
  second, instead of a fixed two a second (4 a second measured at home, with LeafPeek on another computer). When nothing reads the share, it sends about one picture a second, so the browser
  works less. To keep the old pace, open the share page as `http://127.0.0.1:8772/?most=2`.
- `leafpeek browser-check --shared` only looks at the share's pictures, so running it no longer changes how fast the page sends.
- For programs that use LeafPeek from Python: `PushInput.submit_numbered` hands a picture over as `submit` does and
  returns its number, and `PushInput.wait_used` waits until the engine has taken that picture, so a program can send no faster than LeafPeek reads.

## New

- `leafpeek run --rate N` reads N pictures a second (1 to 10; 4 when not given), for recordings at another pace.
