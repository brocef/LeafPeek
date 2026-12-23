// A worker given out beside the reader's own, and so under its policy: tries every way out, and tells the page which were open.
const tried = async (way) => {
  try {
    await way();
    return "open";
  } catch (error) {
    return error.name;
  }
};
const socket = (address) => () => new Promise((done, fail) => {
  const one = new WebSocket(address);
  one.onopen = done;
  one.onerror = () => fail(new TypeError("refused"));
});

onmessage = async ({ data: { ways, beside } }) => {
  const found = { beside: await tried(() => fetch(beside)) };
  for (const address of ways) found[address] = await tried(address.startsWith("ws:") ? socket(address) : () => fetch(address, { mode: "no-cors" }));
  found.script = await tried(() => import(ways[0]));
  postMessage(found);
};
