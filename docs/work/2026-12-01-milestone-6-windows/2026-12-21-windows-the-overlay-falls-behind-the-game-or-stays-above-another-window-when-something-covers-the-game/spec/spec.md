# Spec: on Windows the overlay lies above the game and beneath whatever covers it

Written for the owner's review: this changes `leafpeek/platform/win/`, the part of LeafPeek that talks to Windows.

## What changes for the player

- With another window over the game (Chrome, its small sharing bar, any program), the overlay lies between that window and the game. Before, it could stay above
  the other window, or vanish behind the game.
- With nothing over the game, it is as before.

## Why it went wrong

LeafPeek places the overlay beneath the first window that lies above the game. The real game has hidden windows of its own there, for typing text. Windows
refuses to place another program's window beneath those (error 5, access denied), so the overlay stayed where it was.

## The change

Hidden windows are passed over: they cover nothing. The overlay goes beneath the first **visible** window above the game that is not LeafPeek's own. The check
"are we in the right place already?" passes over them too, so that the overlay is not placed again at every drawing.

## The calls to Windows

| Call | On which windows | What for | New? |
|---|---|---|---|
| `SetWindowPos` | only LeafPeek's two overlay windows | to place them | no; the window named as the one above is now a visible one |
| `GetWindow`, `IsWindowVisible`, `GetWindowLongPtrW`, `DwmGetWindowAttribute` and the window's place | the game's window and those above it | questions only | no; of a hidden window only `IsWindowVisible` is asked now |

No call is added. Nothing is sent to the game, and its window is never moved or changed: a guard in `overlay.py` refuses its handle in every call that changes a window.

## Not in this change

A placement that Windows refuses is still logged at debug level only, and tried again at the next drawing. The cause known is gone; a warning, once a run, would
make another one visible. That is a proposal, not built.

## Acceptance criteria

1. With a hidden window directly above the game and a visible one above that, the overlay is placed beneath the visible one.
2. With a hidden window between the overlay and the window covering the game, nothing is moved.
3. With only hidden windows above the game, the overlay is topmost, as with none.
4. With the real game: Chrome over the game covers the overlay; once Chrome is away, the overlay is on top again.
