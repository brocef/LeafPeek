# Rust on Windows

Capture, windows, drawing, processes, ports and https on Windows.

Part of the epic: LeafPeek's core in Rust. Only what Python 0.3 does, no new feature.

## Python that it follows

`leafpeek/platform/base.py`, `platform/windows/`

## Done when

- Rust gives Python's answers in a book of cases of its own (`rust/books/windows.jsonl.gz`).
- The tests with real windows (`rust/windows/tests/own_window.rs` and `own_overlay.rs`, with LEAFPEEK_LIVE=1) pass when nobody needs the PC.
- The tool that plants faults in Rust (`tools/rust_faults.py`) has been run over it, and each fault not noticed has a reason.
- A fresh reviewer found nothing that must change first, for the part that captures and starts programs, for the overlay's canvas and for https.
- The tests of this part in Python are listed: covered by a case, written again in Rust, or not needed, with the reason.
- The owner has tried it with the game on Windows.

## Origin

The owner, 27 December 2026: start the migration itself, after the trial of two readers. The Windows session writes it.
