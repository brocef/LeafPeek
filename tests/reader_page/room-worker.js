// The worker of shut-in-worker.js, whose files the test can also change as LeafPeek does (`page_tried` of the program), and which says how long LeafPeek stood still for a save at most.
import { Keeping } from "./lib/reader/keeping.js";
import "./shut-in-worker.js";

// The program's functions, which rust.js keeps to itself.
let offered, longest = 0;
const Instance = WebAssembly.Instance;
WebAssembly.Instance = class extends Instance {
  constructor(...given) {
    super(...given);
    offered = this.exports;
  }
};
const { look } = Keeping.prototype;
Keeping.prototype.look = function () {
  const from = performance.now();
  try {
    return look.call(this);
  } finally {
    longest = Math.max(longest, performance.now() - from);
  }
};

/** Writes a file of so many bytes, or removes it. */
function change(path, size) {
  const name = new TextEncoder().encode(path), at = offered.page_room(name.length + (size ?? 0)) >>> 0, room = new Uint8Array(offered.memory.buffer, at, name.length + (size ?? 0));
  room.fill(65);
  room.set(name);
  const answer = offered.page_tried(size === null ? 3 : 0, name.length);
  if (!offered.page_went_well()) throw new Error(new TextDecoder().decode(new Uint8Array(offered.memory.buffer, offered.page_answer() >>> 0, answer)));
}
const channel = new BroadcastChannel("room");
channel.onmessage = ({ data }) => {
  if (data.write) for (const [path, size] of data.write) change(path, size);
  if (data.anew) longest = 0;
  channel.postMessage({ longest });
};
