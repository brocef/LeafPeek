# Development plugin panel: wrap long text, and scroll the panel

Requested by the project owner on 2026-12-16 in chat, while playing in development mode: "if you look at the overlay now
you'll see that the development UI elides text rather than wrapping it. Let's turn text wrap on and make the UI
scrollable." Written by the orchestrator; points the owner did not state are marked **(assumed)**.

## What and why

The Development plugin's panel on the game cuts long text short with "…". The owner can't read a collection task's
instructions or a report's message in full, which defeats the panel's purpose.

- **Wrap** every line of the panel's text across as many lines as it needs, instead of cutting it.
- **Scroll** the panel when the wrapped text is taller than the room the overlay gives it, so nothing is lost.

## Product changes

- The Development panel shows all of its text, wrapped at spaces.
- When the panel is taller than its room on screen, the player can scroll it (with the mouse wheel **(assumed)**).
- The panel's buttons (Report, Capture, Start Recording, Discard, Back, Cancel …) keep working, including after a scroll.

## Out of scope

- Other plugins' cards. **(assumed)** The owner named only the development UI. The spec may say whether the change is
  better made for every card, but must not change how other cards look without saying so.
- The web pages (`leafpeek run --page`).
- The settings window.

## Constraints

- The overlay never sends input to the game (CLAUDE.md, the rules that cannot be broken). Scrolling must take the wheel only
  over the panel itself, and anywhere else the game must work as it does today.
- The overlay redesign (`2026-12-15-redesign-the-overlay-drawn-on-top-of-the-game-from-scratch`) is mid-way. Several of its
  layout items are at qa. Build on the layout as it is now, and say what it changes.
- Must work on the Mac and on Windows.
- The look comes only from `leafpeek/look/look.json` (CLAUDE.md).

## References

- `leafpeek/host/overlay_layout.py` lines 108-135: the functions that cut text with "…" to fit a width or a number of
  lines.
- `leafpeek/devtools/development/tasks.py` line 125 (`wrap`, which caps instructions at 15 lines) and `menu.py`: what the
  panel draws.
- `docs/plugins.md`: the plugin protocol the panel draws through.
- Asked for more material: none provided beyond the chat.
