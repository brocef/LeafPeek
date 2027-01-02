// Stands before the kit in the worker of a plugin with a database, for tests/browser/plugin-database.test.mjs. It hands the plugin `setTimeout.around`, with which a test sees and changes what goes between the kit and LeafPeek.
{
  const post = postMessage.bind(self), listen = addEventListener.bind(self), now = performance.now.bind(performance);
  const own = [];
  let kits, lost = 0, lostBytes = false, isPiece = false;
  const around = setTimeout.around = {
    now,
    /** The next hand-overs of a database do not reach LeafPeek. */
    breaks(times) { lost = times; },
    /** Called with each piece of a hand-over, before its bytes go. */
    piece: () => undefined,
    stuck: false,
    /** SQLite's program breaks the next time that it is asked for anything. */
    breaksProgram: false,
    /** Asks LeafPeek by a message that the plugin makes itself, with these bytes behind it, and gives the answer. Only while the kit waits for none. */
    asks: (message, bytes) => new Promise((settle) => {
      own.push(settle);
      post(JSON.stringify({ type: "file", ...message, ...(bytes && { bytes: bytes.length }) }));
      if (bytes) post(bytes.slice().buffer);
    }),
  };
  /** SQLite's look through a whole file never comes to its end while `around.stuck`. */
  const { Instance } = WebAssembly;
  WebAssembly.Instance = class {
    constructor(...given) {
      const { memory, store } = new Instance(...given).exports;
      this.exports = { memory, store(what, bytes) {
        if (what === 6 && around.stuck) for (;;);
        if (around.breaksProgram) {
          around.breaksProgram = false;
          throw new WebAssembly.RuntimeError("unreachable");
        }
        return store(what, bytes);
      } };
    }
  };
  self.postMessage = (message, moves) => {
    if (typeof message === "string" && message.startsWith('{"type":"file"')) {
      const asked = JSON.parse(message);
      isPiece = asked.does === "change";
      if (isPiece && lost > 0) {
        lost -= 1;
        lostBytes = true;
        return;
      }
      if (isPiece) around.piece(asked);
    } else if (lostBytes) {
      lostBytes = false;
      return void Promise.resolve().then(() => kits({ data: { file: '{"refused":"failed"}' } }));
    }
    return post(message, moves);
  };
  Object.defineProperty(self, "onmessage", { configurable: true, get: () => kits, set(hears) { kits = hears; } });
  listen("message", (event) => { if (own.length > 0 && event.data?.file !== undefined) own.shift()({ ...JSON.parse(event.data.file), read: event.data.bytes }); else kits(event); });
}
