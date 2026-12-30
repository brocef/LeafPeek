When LeafPeek itself is ended without a word (`kill -9`, a crash) while a plugin's program is in a loop without an end, that program goes on for ever on a Mac, and takes a whole processor. Nobody ends it: LeafPeek, which would, is gone, and the program hears only at its next reading that its input has ended.

- **Which plugins:** any that is a folder with a `plugin.yaml`, in whatever language, LeafPeek's own among them. `rust/plugin` reads its input between two messages only.
- **Not on Windows:** there the system ends every plugin's program with LeafPeek (a job object).
- **Not for a plugin that is one JavaScript file:** the kit's program for Node has a thread that ends it (`web/plugin-kit/src/node.ts`, `WATCH`). LeafPeek cannot put such a thread into a program in another language.

Found on 30 December 2026 while mending step 1b of the plugin kit, by reading `rust/mac-dev/src/processes.rs` and `rust/plugin`; not tried with a folder plugin.

Ways to look at: a small program between LeafPeek and the plugin, or beside it, that ends the plugin's process group once LeafPeek is gone; a thread in `rust/plugin` for LeafPeek's own; or a line in docs/plugins.md that tells whoever writes a plugin.
