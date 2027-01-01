// LeafPeek's reader for development, a worker as the players' is (web/library/src/reader/worker.ts), whose program has the Development plugin too. It is no part of the library, and stands in no npm package.
// Built into web/library/reader-development/worker.js.
import { rust } from "../../../library/src/reader/rust.js";
import { work } from "../../../library/src/reader/work.js";
import { resultsTo } from "./results.js";

work(rust, resultsTo(new URL("development-results", location.href).href));
