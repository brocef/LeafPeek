// For the tests of plugins that run shut in: the files of a page that starts them, without LeafPeek itself, so that these tests need no cargo.
import { pluginFiles } from "../../tools/plugin-files.mjs";
import { BUILT, filesOf, pageWith, script, scripts } from "./page.mjs";

/** The folder of the reader's files. */
export const READER = "reader/1-0/";

const under = (folder, files) => Object.fromEntries(Object.entries(files).map(([name, data]) => [folder + name, data]));

/** @param name the page's script, of tests/reader_page/ */
export const filesWith = (name) => ({
  "index.html": pageWith(`/${name}`, '<body><script src="/tells.js"></script>'), ...scripts(name, "plugins.js"), ...filesOf("lib/", BUILT),
  ...under(READER, { ...pluginFiles(), ...filesOf("lib/", BUILT), "worker.js": script("plugins-worker.js") }), // a worker may load only what lies beside it
});
