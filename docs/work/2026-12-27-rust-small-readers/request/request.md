# Rust small readers

The readers of gain messages, the minimap, the channel and the screens before play. On the Windows PC.

Part of the epic: LeafPeek's core in Rust. Only what Python 0.3 does, no new feature.

## Python that it follows

`leafpeek/builtin/gain_messages.py`, `minimap.py`, `change_channel.py`, `world_channel.py`, `before_play.py`

## Done when

- Rust gives Python's answers in a book of cases of its own, on the desktop and, for what runs there, in a browser.
- The tool that plants faults in Rust (`tools/rust_faults.py`) has been run over it, and each fault not noticed has a reason.
- A fresh reviewer found nothing that must change first.
- The tests of this part in Python are listed: covered by a case, written again in Rust, or not needed, with the reason.

## Origin

The owner, 27 December 2026: start the migration itself, after the trial of two readers.
