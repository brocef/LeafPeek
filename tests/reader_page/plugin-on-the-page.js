// Plays the player on the small page of the reader, where the example of a plugin runs shut in, for tests/browser/plugin-draws.test.mjs. A canvas stands in for the game's window, so nothing of a screen is taken.
const tell = (address, what) => fetch(address, { method: "POST", body: JSON.stringify(what) });

const LIMIT = 60_000; // milliseconds, in which the browser loads LeafPeek too
/** Settles once `found` gives something, looked at after each change of the page. */
const shown = (found) => new Promise((done, fail) => {
  const look = () => {
    const what = found();
    if (!what) return;
    clearTimeout(late);
    watching.disconnect();
    done(what);
  };
  const watching = new MutationObserver(look), late = setTimeout(() => fail(new Error(`${found} waited in vain. The page shows: ${document.body.textContent}`)), LIMIT);
  watching.observe(document, { subtree: true, childList: true, attributes: true, characterData: true });
  look();
});

try {
  const picture = new Image();
  picture.src = "/picture.png";
  await picture.decode();
  const canvas = Object.assign(document.createElement("canvas"), { width: picture.width, height: picture.height }), pen = canvas.getContext("2d");
  const draw = () => pen.drawImage(picture, 0, 0);
  draw();
  setInterval(draw, 100);
  navigator.mediaDevices.getDisplayMedia = async () => canvas.captureStream();
  (await shown(() => document.querySelector("#share:enabled"))).click();
  location.hash = (await shown(() => document.querySelector('a[href*="kill_counter"]'))).getAttribute("href");
  const title = await shown(() => { const its = document.querySelector("h1")?.textContent; return its?.endsWith("Kill Counter") && its; });
  await shown(() => /Kills\s*0/.test(document.body.textContent));
  await tell("/told", { title });
} catch (error) {
  await tell("/failed", String(error?.stack ?? error));
}
