// LeafPeek's own plugins that are written with the plugin kit (plugins/ of the repository). Their built files lie beside worker.js, and each runs shut in like a stranger's. The others are still in leafpeek.wasm.

/** Their names. tests/node/plugin-files.test.mjs holds them to what is built. */
export const OWN = ["debugger", "party_quester"] as const;

export const fileOf = (name: string): string => `own-${name}.js`;
