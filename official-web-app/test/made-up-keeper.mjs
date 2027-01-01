// Stands for leafpeek-keeper (rust/keeper/) in the tests of the site: `node made-up-keeper.mjs PORT`. It answers each request with what it got and with its process number. A request that begins with "hold" is answered once
// the test, which listens at that port, has said something; with "end" it ends without an answer, and with "deaf" it ends without having read all.
import { once } from "node:events";
import { connect } from "node:net";

process.stdout.write('{"task_files": "made up", "data": "made up"}\n');
let read = Buffer.alloc(0);
const input = process.stdin[Symbol.asyncIterator]();
/** Reads on until this much is there. False at the end of the input. */
async function has(enough) {
  while (!enough()) {
    const { done, value } = await input.next();
    if (done) return false;
    read = Buffer.concat([read, value]);
  }
  return true;
}
while (await has(() => read.includes(10))) {
  const end = read.indexOf(10), { length, free } = JSON.parse(read.subarray(0, end).toString());
  read = read.subarray(end + 1);
  await has(() => read.length >= Math.min(4, length));
  if (read.subarray(0, 4).toString() === "deaf") process.exit(1);
  if (!await has(() => read.length >= length)) break;
  const text = read.subarray(0, 100).toString("latin1").slice(0, length);
  read = read.subarray(length);
  if (text.startsWith("end")) process.exit(1);
  if (text.startsWith("hold")) {
    const held = connect(Number(process.argv[2]), "127.0.0.1");
    await once(held, "data");
    held.destroy();
  }
  process.stdout.write(`${JSON.stringify({ answers: [{ type: "collected", status: "saved", text, length, free, pid: process.pid }] })}\n`);
}
process.exit(0);
