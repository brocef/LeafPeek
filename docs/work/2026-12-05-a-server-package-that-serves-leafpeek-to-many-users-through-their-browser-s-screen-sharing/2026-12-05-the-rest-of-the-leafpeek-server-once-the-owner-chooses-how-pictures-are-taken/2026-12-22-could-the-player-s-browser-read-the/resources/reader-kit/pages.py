"""The three small pages: the reader's, the made-up game's, and an empty one that is put in front."""
READER = """<!doctype html><title>reader kit: the reader</title><p>LeafPeek's reader kit. This closes by itself.</p><script>
const w = new Worker("/worker.js", { type: "module" }), waiting = [];
w.onmessage = (e) => waiting.shift()?.(e.data); w.onerror = (e) => waiting.shift()?.({ error: "worker: " + e.message });
const ask = (m, move = []) => new Promise((r) => { waiting.push(r); w.postMessage(m, move); });
// `source` gives the pictures: the canvas of this page, or the window that the person chooses.
const follow = async (stream, computer, count) => {
  const track = (globalThis.track = stream.getVideoTracks()[0]); track.contentHint = "detail";
  const readable = new MediaStreamTrackProcessor({ track, maxBufferSize: 1 }).readable, s = track.getSettings();
  await ask({ ask: "live", readable, computer, count }, [readable]); return { shared: s.displaySurface ?? "canvas", width: s.width, height: s.height };
};
// Draws the kept pictures on a canvas, ten times a second. A worker keeps the time, since a hidden page's own timers slow down. No permission is needed.
const canvas = async (computer, count) => {
  const c = document.body.appendChild(document.createElement("canvas")), x = c.getContext("2d"), images = [];
  for (let i = 0; i < count; i++) { const one = new Image(); one.src = "/picture/" + i; await one.decode(); images.push(one); }
  c.width = images[0].width; c.height = images[0].height; let n = 0;
  const draw = () => { x.drawImage(images[Math.floor(n / 20) % count], 0, 0); x.fillStyle = `hsl(${(n++ * 7) % 360} 80% 50%)`; x.fillRect(20, 200, 40, 40); };
  draw(); const clock = new Worker(URL.createObjectURL(new Blob(["setInterval(() => postMessage(0), 100)"]))); clock.onmessage = draw;
  return follow(c.captureStream(), computer, count);
};
// Asks once. The person clicks, chooses the window in the browser's own question and presses Share; nothing here chooses for them or asks again.
const share = (computer, count) => new Promise((done) => {
  const button = document.body.appendChild(document.createElement("button")); button.textContent = "Choose the window to share"; button.style.font = "24px sans-serif";
  button.addEventListener("click", async () => { button.remove();
    const controller = new CaptureController(); controller.setFocusBehavior("no-focus-change"); // the browser would otherwise bring the chosen window to the front
    try { done(await follow(await navigator.mediaDevices.getDisplayMedia({ controller, video: { displaySurface: "window", frameRate: 10 }, audio: false }), computer, count)); }
    catch (e) { done({ error: `nothing was shared: ${e.name}` }); } }, { once: true });
});
</script>"""
GAME = """<!doctype html><title>reader kit: made game</title><style>body{margin:0;overflow:hidden}canvas{display:block}</style><canvas></canvas><script>
const c = document.querySelector("canvas"), x = c.getContext("2d"); let n = 0, k = 0, image;
const next = async () => { const i = new Image(); i.src = "/picture/" + (n++ % COUNT); await i.decode(); if (c.width !== i.width) { c.width = i.width; c.height = i.height; } image = i; };
next(); setInterval(next, 2000);
setInterval(() => { if (!image) return; x.drawImage(image, 0, 0); x.fillStyle = `hsl(${(k++ * 7) % 360} 80% 50%)`; x.fillRect(20, 200, 40, 40); }, 50);
</script>"""
FRONT = "<!doctype html><title>reader kit: in front</title><p>This tab is in front of the reader's on purpose. It closes by itself."
