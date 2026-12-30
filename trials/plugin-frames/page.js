// The site's page: makes and removes frames when the reader says so. It takes one word from a frame, "ready".
const reader = new Worker("/reader.js"), frames = {}, texts = Promise.all(["/guard.js", "/kit.js"].map(async (at) => (await fetch(at)).text()));
const now = () => performance.timeOrigin + performance.now();
const remove = (name) => { frames[name]?.remove(); delete frames[name]; };
reader.onmessage = async ({ data }) => {
  if (data.drop) { remove(data.drop); return reader.postMessage({ dropped: data.drop, at: now() }); }
  const { start: name, plugin, limits } = data, [guard, kit] = await texts;
  remove(name);
  const frame = frames[name] = document.createElement("iframe"), channel = new MessageChannel();
  frame.setAttribute("sandbox", "allow-scripts");
  frame.hidden = true;
  frame.src = "/plugin-frame.html";
  addEventListener("message", function ready(event) {
    if (event.source !== frame.contentWindow || event.data !== "ready") return;
    removeEventListener("message", ready);
    reader.postMessage({ add: name }, [channel.port1]);
    frame.contentWindow.postMessage({ guard, kit, plugin, limits }, "*", [channel.port2]);
  });
  document.body.append(frame);
};
const seen = () => reader.postMessage({ page: document.visibilityState, at: now() });
document.addEventListener("visibilitychange", seen);
for (const kind of ["freeze", "resume"]) document.addEventListener(kind, () => reader.postMessage({ page: kind, at: now() }));
seen();
setInterval(() => reader.postMessage({ beat: 1 }), 1000); // shows how far the browser slows the page itself down
