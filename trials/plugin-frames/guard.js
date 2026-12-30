// The guard: a worker of LeafPeek's inside the plugin's frame. It starts the plugin in a worker of its own and passes on what the channel may take (spec, section 7).
onmessage = ({ data: { kit, plugin, limits }, ports: [reader] }) => {
  const channel = new MessageChannel(), own = channel.port1, worker = plugin === null ? null : new Worker(URL.createObjectURL(new Blob([kit]))); // null: only to see whether a new guard answers
  let over = false, ready = false, announced = null, second = 0, messages = 0, letters = 0, away = false;
  const waiting = [], counted = []; // files not passed on yet; when each file was counted, and as how much
  const end = (why) => {
    if (over) return;
    over = true;
    worker.terminate();
    own.close();
    waiting.length = 0;
    reader.postMessage({ ended: why });
  };
  const count = (bytes) => {
    const now = performance.now();
    while (counted.length && now - counted[0].at > 10000) counted.shift();
    counted.push({ at: now, bytes: Math.max(bytes, 65536) });
    if (counted.reduce((all, one) => all + one.bytes, 0) > (limits.times ?? 3) * limits.room) end("budget of files");
  };
  const pass = () => {
    if (away || !waiting.length || over) return;
    const file = waiting.shift();
    away = true;
    reader.postMessage(file, [file.bytes]);
  };
  own.onmessage = ({ data, ports }) => {
    if (over) return;
    const now = performance.now();
    if (now - second > 1000) { second = now; messages = letters = 0; }
    const ofFile = limits.apart && (data instanceof ArrayBuffer || (typeof data === "string" && data.startsWith("file ")));
    if (!ofFile && ++messages > 200) return end("too many messages");
    if (ports.length) return end("a channel");
    if (data instanceof ArrayBuffer) {
      if (!announced || announced.length !== data.byteLength) return end("bytes not announced");
      if (data.byteLength > limits.room) return end("larger than its room"); // the spec refuses such a file; no case here sends one
      waiting.push({ file: announced.name, length: announced.length, bytes: data });
      announced = null;
      if (limits.countAt !== "taken") count(data.byteLength);
      return pass();
    }
    if (typeof data !== "string") return end("not text");
    if (data.length > 1e6) return end("too long");
    if ((letters += data.length) > 4e6) return end("too much text");
    if (!ready) return data === "ready" ? void (ready = true, reader.postMessage({ text: data })) : end("before it was ready");
    const file = /^file (\d+) (\w[\w.]*)$/.exec(data);
    if (file) return void (announced = { length: +file[1], name: file[2] });
    reader.postMessage({ text: data });
  };
  reader.onmessage = ({ data }) => {
    if ("ask" in data) return reader.postMessage({ answer: data.ask });
    if (over) return;
    if ("taken" in data) {
      away = false;
      if (limits.countAt === "taken") count(data.taken);
      if (!over) { own.postMessage("taken"); pass(); }
    } else own.postMessage(data.text);
  };
  worker?.postMessage({ plugin }, [channel.port2]);
};
