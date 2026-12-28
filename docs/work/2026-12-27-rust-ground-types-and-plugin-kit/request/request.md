# Rust ground: types and plugin kit

The values, drawings, settings and messages that all parts share, and what a plugin builds on.

Part of the epic: LeafPeek's core in Rust. Only what Python 0.3 does, no new feature.

## Python that it follows

`leafpeek/extend.py`, `plugin.py`, `ui_parts.py`, `overlay.py`'s descriptions, `host/showable.py`, `host/ui_parts.py`

## Done when

- Rust gives Python's answers in a book of cases of its own, on the desktop and, for what runs there, in a browser.
- The tool that plants faults in Rust (`tools/rust_faults.py`) has been run over it, and each fault not noticed has a reason.
- A fresh reviewer found nothing that must change first.
- The tests of this part in Python are listed: covered by a case, written again in Rust, or not needed, with the reason.

## Origin

The owner, 27 December 2026: start the migration itself, after the trial of two readers.
