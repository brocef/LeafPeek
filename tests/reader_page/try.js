// Plays the player on the small page of the reader, for tests/test_reader_page_in_browser.py: a canvas stands in for the game's window, so nothing of a screen is
// taken. It waits for what the page shows, and tells the test's server what it saw. After LIMIT without it, it tells what the page shows in its place.
const tell = (address, what) => fetch(address, { method: "POST", body: JSON.stringify(what) });

const LIMIT = 60_000; // milliseconds, in which the browser loads Python too
/** Settles once `found` gives something, looked at after each change of the page. */
const shown = (found) => new Promise((done, fail) => {
  const look = () => {
    const what = found();
    if (!what) return false;
    clearTimeout(late);
    watching.disconnect();
    done(what);
    return true;
  };
  const watching = new MutationObserver(look);
  const late = setTimeout(() => fail(new Error(`${found} waited in vain. The page shows: ${text()}`)), LIMIT);
  if (!look()) watching.observe(document, { subtree: true, childList: true, attributes: true, characterData: true });
});
const text = () => document.body.textContent;

async function canvasOf(address) {
  const picture = new Image();
  picture.src = address;
  await picture.decode();
  const canvas = Object.assign(document.createElement("canvas"), { width: picture.width, height: picture.height });
  const pen = canvas.getContext("2d", { colorSpace: "srgb" });
  const draw = () => pen.drawImage(picture, 0, 0);
  draw();
  setInterval(draw, 100); // drawn anew each time, so the stream gives a picture although nothing changed
  return canvas;
}

try {
  const canvas = await canvasOf("/picture.png");
  let shares = 0;
  // The picture holds a Mac's letters, and the reader takes those of the system that the browser names.
  Object.defineProperty(navigator, "platform", { get: () => "MacIntel" });
  navigator.mediaDevices.getDisplayMedia = async () => (shares += 1, canvas.captureStream());
  // A canvas is no window, so its stream does not say that it is one. The page shows the kind of share nowhere: it is taken from the views as they come.
  const { getSettings } = MediaStreamTrack.prototype, { parse } = JSON;
  MediaStreamTrack.prototype.getSettings = function () { return { ...getSettings.call(this), displaySurface: "window" }; };
  let share;
  JSON.parse = (...given) => {
    const found = parse(...given);
    if (found?.plugins) share = found.share;
    return found;
  };
  (await shown(() => document.querySelector("#share:enabled"))).click();
  await shown(() => /\d pictures a second/.test(text()));
  const overview = await shown(() => text().includes("244,913") && text());
  const troubles = [...document.querySelectorAll(".trouble")].map((one) => one.textContent);
  // What is read of each panel, by the panel's name, before and after the Tracker is turned off
  const read = () => Object.fromEntries([...document.querySelectorAll(".lp-read-line")].map((line) => [line.querySelector(".lp-read-name").textContent, line.querySelector(".lp-read-state").textContent]));
  const needed = read(), home = location.hash;
  location.hash = document.querySelector('a[href*="progression_tracker"]').getAttribute("href");
  (await shown(() => document.querySelector("h1")?.textContent === "Progression Tracker" && document.querySelector('[role=switch][aria-checked="true"]:enabled'))).click();
  await shown(() => document.querySelector('[role=switch][aria-checked="false"]:enabled'));
  location.hash = home || "#/";
  const unneeded = await shown(() => text().includes("no plugin that is on needs it") && read());
  location.hash = document.querySelector('a[href*="debugger"]').getAttribute("href");
  const onItsPage = () => document.querySelector("h1")?.textContent === "Debugger"; // the Overview names the shop's items too, and has a switch for each plugin
  (await shown(() => onItsPage() && document.querySelector('[role=switch][aria-checked="false"]:enabled'))).click(); // Run: the Debugger is off at first
  const debuggerPage = await shown(() => onItsPage() && text().includes("Moon Rock") && text());
  const numbers = document.querySelector("#numbers").textContent;
  const shareRead = share; // noted while it runs: the reader made anew below can send a view, of no share yet, before the page tells
  document.querySelector("#stop:enabled").click();
  await shown(() => text().includes("The share has ended."));
  const after = document.querySelector("[role=status]").textContent;
  document.querySelector("#share:enabled").click();
  await shown(() => document.querySelector("#stop:enabled") && document.querySelector("#numbers"));
  document.querySelector("#anew").click();
  await shown(() => /^(Loading|Ready)/.test(document.querySelector("[role=status]").textContent) && !document.querySelector("#numbers"));
  const links = {};
  for (const link of document.querySelectorAll('.strip a[href*="/reader/"]')) links[link.textContent] = [link.href.split("/").at(-1), await fetch(link.href).then((answer) => answer.text())];
  await tell("/told", { links, needed, unneeded, overview, troubles, debuggerPage, numbers, after, shares, share: shareRead });
} catch (error) {
  await tell("/failed", String(error?.stack ?? error));
}
