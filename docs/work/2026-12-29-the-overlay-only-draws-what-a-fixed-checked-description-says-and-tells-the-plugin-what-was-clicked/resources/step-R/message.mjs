// Makes the overlay's messages of raw-views.jsonl with less.ts of 0.4.0. Usage: node message.mjs <worktree at v0.4.0> <folder>
import { readFileSync, writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

const [tree, folder] = process.argv.slice(2);
const { viewMessage } = await import(pathToFileURL(`${tree}/web/library/src/overlay/less.ts`).href);
const lines = readFileSync(`${folder}/raw-views.jsonl`, "utf8").trim().split("\n").map((line) => {
  // The worker's page parses the view's text; so the message is made of what JSON.parse gives
  const message = viewMessage(JSON.parse(JSON.parse(line).view));
  if (message === null) throw new Error(`the page would not send this view: ${line.slice(0, 200)}`);
  return message;
});
writeFileSync(`${folder}/views.jsonl`, `${lines.join("\n")}\n`);
