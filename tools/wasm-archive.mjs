#!/usr/bin/env node
// Packs object files into an archive, in place of `ar`, while SQLite is built for the browser on a Mac. Follows tools/wasm_archive.py, and gives the same bytes.
//
// Why it is needed: Apple's own `ar` leaves out every object file of WebAssembly and says nothing. The program is then linked without SQLite and fails with hundreds of missing names.
// `llvm-ar` would do it, but neither Apple's tools nor Rust's usual ones bring it.
//
// `rust/.cargo/config.toml` names this file for the target wasm32-unknown-unknown alone, so nothing else is packed by it. Cargo's package `cc` calls it as `ar`: first
// `cq <archive> <object>...`, perhaps several times, then `sD <archive>` for a list of the names inside. rustc makes that list itself, so the second call only checks that the archive holds
// objects of WebAssembly and nothing else. A build stops on any failure here.
import { existsSync, readFileSync, writeFileSync } from "node:fs";

const START = Buffer.from("!<arch>\n"), WASM = Buffer.from("\0asm");
const HEAD = 60; // bytes before each member

const begins = (data, with_) => data.subarray(0, with_.length).equals(with_);

/** What an archive holds, file by file. */
function members(data) {
  if (!begins(data, START)) throw new Error("it is no archive");
  const found = [];
  for (let at = START.length; at < data.length;) {
    const head = data.subarray(at, at + HEAD).toString("latin1"), size = Number(head.slice(48, 58));
    if (head.length < HEAD || !head.endsWith("`\n") || !/^\d+ *$/.test(head.slice(48, 58))) throw new Error("it is cut off, or damaged");
    found.push(data.subarray(at + HEAD, at + HEAD + size));
    at += HEAD + size + (size % 2);
  }
  return found;
}

/** One file with its head: a name of its own, no date and no owner, so that the same objects always give the same archive. */
function member(number, data) {
  const fields = [[`${number}.o/`, 16], [0, 12], [0, 6], [0, 6], [100644, 8], [data.length, 10]];
  return Buffer.concat([Buffer.from(`${fields.map(([field, width]) => String(field).padEnd(width)).join("")}\`\n`), data, Buffer.from("\n".repeat(data.length % 2))]);
}

function add(archive, objects) {
  const data = existsSync(archive) ? readFileSync(archive) : START, before = members(data);
  const its = objects.map((path) => readFileSync(path));
  its.forEach((one, n) => {
    if (!begins(one, WASM)) throw new Error(`${objects[n]} is no object file of WebAssembly`);
  });
  writeFileSync(archive, Buffer.concat([data, ...its.map((one, n) => member(before.length + n, one))]));
  const wanted = [...before, ...its], found = members(readFileSync(archive));
  if (found.length !== wanted.length || !found.every((one, n) => one.equals(wanted[n]))) throw new Error(`${archive} does not hold what was put in`);
}

function check(archive) {
  const found = members(readFileSync(archive));
  if (!found.length || !found.every((one) => begins(one, WASM))) throw new Error(`${archive} does not hold object files of WebAssembly alone`);
}

const [how = "", archive, ...objects] = process.argv.slice(2);
try {
  if (how.startsWith("cq") && objects.length) add(archive, objects);
  else if ((how === "s" || how === "sD") && archive && !objects.length) check(archive);
  else throw new Error(`called in a way that it does not know: ${how} ${archive ?? ""}`);
} catch (error) {
  process.stderr.write(`tools/wasm-archive.mjs: ${error.message}\n`);
  process.exitCode = 1;
}
