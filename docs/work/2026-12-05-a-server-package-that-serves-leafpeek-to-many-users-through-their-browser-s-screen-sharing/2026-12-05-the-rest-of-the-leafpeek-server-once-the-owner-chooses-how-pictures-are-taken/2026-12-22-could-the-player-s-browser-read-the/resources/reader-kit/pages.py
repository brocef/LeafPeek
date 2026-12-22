"""The three small pages: the reader's, the made-up game's, and an empty one that is put in front."""
READER = """<!doctype html><title>reader kit: the reader</title><p>LeafPeek's reader kit. This closes by itself.<script>
const w = new Worker("/worker.js", { type: "module" }), waiting = [];
w.onmessage = (e) => waiting.shift()?.(e.data); w.onerror = (e) => waiting.shift()?.({ error: "worker: " + e.message });
const ask = (m, move = []) => new Promise((r) => { waiting.push(r); w.postMessage(m, move); });
const share = async (surface, computer, count) => {
  const stream = await Promise.race([navigator.mediaDevices.getDisplayMedia({ video: { displaySurface: surface, frameRate: 10 }, audio: false }),
    new Promise((_, no) => setTimeout(no, 30000, new Error("nothing was shared within 30 seconds")))]);
  const track = (globalThis.track = stream.getVideoTracks()[0]); track.contentHint = "detail";
  const readable = new MediaStreamTrackProcessor({ track, maxBufferSize: 1 }).readable, s = track.getSettings();
  await ask({ ask: "live", readable, computer, count }, [readable]); return { surface: s.displaySurface, width: s.width, height: s.height };
};
</script>"""
GAME = """<!doctype html><title>reader kit: made game</title><style>body{margin:0;overflow:hidden}canvas{display:block}</style><canvas></canvas><script>
const c = document.querySelector("canvas"), x = c.getContext("2d"); let n = 0, k = 0, image;
const next = async () => { const i = new Image(); i.src = "/picture/" + (n++ % COUNT); await i.decode(); if (c.width !== i.width) { c.width = i.width; c.height = i.height; } image = i; };
next(); setInterval(next, 2000);
setInterval(() => { if (!image) return; x.drawImage(image, 0, 0); x.fillStyle = `hsl(${(k++ * 7) % 360} 80% 50%)`; x.fillRect(20, 200, 40, 40); }, 50);
</script>"""
FRONT = "<!doctype html><title>reader kit: in front</title><p>This tab is in front of the reader's on purpose. It closes by itself."
