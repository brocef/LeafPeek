// Writes leafpeek/host/web/app/built-from.json, last in the build: the hash of the rules, and of every input and output, so
// rust/dev/tests/repository/built.rs can tell, with no Node, when the committed build is older than its sources.
import { writeFileSync } from "node:fs";
import { join } from "node:path";
import { APP, hashOf, inputs, outputs, readRules, RECORD, ROOT, RULES } from "./inputs.mjs";

const rules = readRules();
const record = {
  rules: hashOf(join(ROOT, RULES), rules),
  inputs: Object.fromEntries(inputs(ROOT, rules).map((path) => [path, hashOf(join(ROOT, path), rules)])),
  outputs: Object.fromEntries(outputs(ROOT).map((path) => [path, hashOf(join(ROOT, APP, path), rules)])),
};
writeFileSync(join(ROOT, APP, RECORD), `${JSON.stringify(record, null, 1)}\n`);
console.log(`${APP}/${RECORD}: ${Object.keys(record.inputs).length} inputs, ${Object.keys(record.outputs).length} outputs`);
