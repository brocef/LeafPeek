# Rust trial: status bar and NPC shop

Two readers in Rust, from the pixels to the values, as a program and as WebAssembly: the status bar with the decision on the interface's size, and the NPC shop. It shows whether Rust gives the same answers as Python, how fast it is, how large it is, and how long the rest will take.

**What it must show, and what happens if it does not,** stands in the epic's spec, "Parts and order", part 0.

**Work:** the Mac builds the readers and the WebAssembly form. The Windows PC writes the answers down from Python, times both on its desktop and in its browser, and puts the program before its virus scanner.

**It waits** for the owner's yes to the Rust packages. This part needs `png`, `serde`, `serde_json` and `wasm-bindgen`, and no code in C.

## Origin

Part 0 of the epic, whose spec was reviewed on 2026-12-27. It was split off there.

## References

- `../spec/spec.md` — the epic's spec, with the trial's limits.
- `../spec/findings-reader.md` — where equality is hard, with file and line.
- `../spec/measured/` — the measurement that is repeated.
