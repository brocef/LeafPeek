# The switch: Python leaves main, and the documents speak of the Rust version

When the owner has tried the Rust version, the Python program leaves `main` in one step, as the epic says ("One switch for players"). This item prepares that step.

## Done when

- Every Python file of the repository has a stated fate: replaced by which Rust file, still needed until when, or gone with its reason. No tool that is still used needs Python.
- The answer books stay as tests of the Rust version, and it is written down how a case is added once there is no Python to ask.
- The documents (README, CONTRIBUTING, docs/, AGENTS.md's proposals) and the examples speak of the Rust version.
- All tests pass on both computers without Python.
- The way back is written down: the tag v0.3.0, and what a clone does that pulls.

## Origin

The epic, step 5 of its order of work.

## Added 31 December 2026

Written after the work, to complete the request's form. It asks for nothing new.

- **Product changes:** none for a player. Whoever has a clone with version 0.3 loses that version from the folder by `git pull`, and gets it back from the tag `v0.3.0`. Whoever used LeafPeek as a Python package, or wrote a plugin with its kit for Python, stays on 0.3.
- **Out of scope:** the folder `leafpeek/`, which stays for its data, and the Python scripts in `docs/work/`, which stay as records.
- **Constraints** (taken from the spec, not from the one who asked): nothing that only Python could answer may be lost without being written down.
- **References:** the epic (this item's parent), for the order of the work. Nobody noted at the time whether others were asked for.
