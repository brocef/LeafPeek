// The plugin kit's helpers against those in Rust, on made-up questions beside those of rust/books/helpers.jsonl. `leafpeek-dev kit-helpers --answer` asks Rust.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { play } from "@leafpeek/plugin-kit/testing";
import { answer, unpacked } from "../../web/plugin-kit/test/helpers-answers.ts";
import { questions } from "../../web/plugin-kit/test/helpers-questions.ts";
import { isItem } from "../../web/plugin-kit/test/item-names.ts";

const own = join(homedir(), ".cargo", "bin", process.platform === "win32" ? "cargo.exe" : "cargo");
const CARGO = existsSync(own) ? own : "cargo";
const RUST = join(import.meta.dirname, "..", "..", "rust"); // only there cargo sees which compiler counts
const env = { ...process.env, CARGO_NET_OFFLINE: "true" }; // no test asks the internet
const skip = spawnSync(CARGO, ["--version"], { cwd: RUST, stdio: "ignore" }).status === 0 ? false : "there is no cargo on this computer, which builds the answers (CONTRIBUTING.md)";

let helpers;
play((leafpeek) => { helpers = leafpeek.helpers; }, [{ type: "hello" }]);

const bits = new DataView(new ArrayBuffer(8));
/** With each fraction by its bits, as in the books. */
function packed(value) {
  if (Array.isArray(value)) return value.map(packed);
  if (typeof value === "object" && value !== null) return Object.fromEntries(Object.entries(value).map(([name, one]) => [name, packed(one)]));
  if (typeof value !== "number" || Number.isInteger(value)) return value;
  bits.setFloat64(0, value);
  return { f64: bits.getBigUint64(0).toString(16).padStart(16, "0") };
}

test("the helpers of the kit answer what those in Rust answer", { skip, timeout: 900_000 }, () => {
  const asked = questions(Number(process.env.LEAFPEEK_HELPERS_ROUND ?? 1));
  const input = asked.map((question) => `${JSON.stringify(packed(question))}\n`).join("");
  const done = spawnSync(CARGO, ["dev", "kit-helpers", "--answer"], { cwd: RUST, env, input, encoding: "utf8", maxBuffer: 1 << 28 });
  assert.equal(done.status, 0, done.stderr);
  const answers = done.stdout.split("\n").filter(Boolean);
  assert.equal(answers.length, asked.length);
  const different = {};
  const seen = {};
  for (const [at, { function: name, arguments: given }] of asked.entries()) {
    const [rust, kit] = [unpacked(JSON.parse(answers[at])), answer(helpers, name, given, isItem)];
    (seen[name] ??= new Set()).add(answers[at]);
    try {
      assert.deepStrictEqual(kit, rust); // so 0 is not -0 either
    } catch (error) {
      (different[name] ??= []).push(`question ${at}: ${error.message}`);
    }
  }
  assert.deepEqual(Object.entries(different).map(([name, all]) => `${name}, ${all.length} differ, first ${all[0]}`), []);
  // Questions that nearly all have the same answer would compare nothing
  for (const [name, answered] of Object.entries(seen)) assert.ok(answered.size > (name === "same_name" ? 2 : 20), `${name} has only ${answered.size} different answers`);
  // The rarest that a remembered shop says: that a row is gone, and which row the mouse is on
  const steps = asked.flatMap(({ function: name }, at) => (name === "helper_remembered" ? JSON.parse(answers[at]) : []));
  for (const [field, least] of [["moved", 50], ["under", 1000]]) {
    const told = steps.filter((step) => typeof step[field] === "number").length;
    assert.ok(told >= least, `${field} was told ${told} times`);
  }
});
