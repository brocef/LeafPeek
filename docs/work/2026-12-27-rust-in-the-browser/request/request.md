# Rust in the browser

A website that uses LeafPeek's library reads the game in the visitor's browser. Today a worker of the page does that with Python compiled for the browser. The same worker gets LeafPeek's Rust program, compiled to WebAssembly, in its place.

Part of the epic: LeafPeek's core in Rust. Only what Python 0.3 does, no new feature.

## Python that it follows

`leafpeek/host/in_browser.py` and `driven.py` with LeafPeek's plugins, `web/library/src/reader/worker.ts`, and `tools/build_reader.py`, which makes the files.

## Done when

- A page that uses the library changes nothing: the same exports, props, messages and stored data. What a visitor's browser kept from 0.3 opens.
- Python's worker and Rust's stand side by side behind one option of the build, until the switch.
- One script makes the files for the browser, with checksums, and their sizes and the time to the first picture are measured.
- The page's policy allows no more than today, nothing is loaded but the library's own files, and it is known which browsers can run it.
- Both workers give the same readings, views and kept files for the made pictures and a sequence of them, in Chromium, and in Firefox where Playwright has it.
- A fresh reviewer found nothing that must change first.
- The tests of this part in Python are listed: covered by a case, written again in Rust, or not needed, with the reason.

## Origin

The owner, 27 December 2026: start the migration itself, after the trial of two readers.
