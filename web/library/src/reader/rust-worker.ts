// LeafPeek's reader for a page, in Rust: built into web/library/reader-rust/worker.js. For a page it is the same as worker.ts.
import { rust } from "./rust.js";
import { work } from "./work.js";

work(rust);
