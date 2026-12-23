// For tests: pictures from a folder, drawn on a canvas that is followed like a shared window. No permission is asked for.
// `trialShow(n)` draws picture n and holds it; without it, the pictures change every 2 seconds.
export async function drawn(count) {
  const canvas = document.createElement("canvas"), context = canvas.getContext("2d", { colorSpace: "srgb" });
  const held = new Map();
  const picture = async (n) => {
    if (!held.has(n)) {
      const image = new Image();
      image.src = `/test-picture/${n}.png`;
      await image.decode();
      if (held.size >= 12) held.delete(held.keys().next().value);
      held.set(n, image);
    }
    return held.get(n);
  };
  let now = await picture(0), chosen = false, ticks = 0;
  const draw = () => {
    if (canvas.width !== now.width || canvas.height !== now.height) Object.assign(canvas, { width: now.width, height: now.height });
    context.drawImage(now, 0, 0); // drawn anew each time, so the stream gives a picture although nothing changed
  };
  draw();
  window.trialShow = async (n) => {
    chosen = true;
    now = await picture(n);
    draw();
  };
  window.trialStill = false; // true: nothing is drawn, as when the game's window does not change
  // A worker keeps the time, since a hidden page's own timers slow down.
  const clock = new Worker("/trial/test-clock.js");
  clock.onmessage = async () => {
    if (window.trialStill) return;
    ticks += 1;
    if (!chosen && ticks % 20 === 0) now = await picture((ticks / 20) % count);
    draw();
  };
  const stream = canvas.captureStream(), [track] = stream.getVideoTracks(), stop = track.stop.bind(track);
  track.stop = () => {
    clock.terminate();
    stop();
  };
  return stream;
}
