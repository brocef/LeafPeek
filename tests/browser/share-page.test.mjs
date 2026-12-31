// The page of `leafpeek browser-share` in a real browser, with a made picture in place of the game's window: after a quick stop and start only the new share sends.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createServer } from "node:http";
import { join } from "node:path";
import { test } from "node:test";
import { program, start } from "../../tools/browser.mjs";
import { TREE } from "../../tools/program-parts.mjs";
import { listening } from "../../tools/reader-page.mjs";
import { Told, afterwards, answered, bodyOf, closed, folderFor, killed, noBrowser } from "./page.mjs";

const skip = noBrowser();
const LIMIT = 30; // seconds for one picture; the first waits for the browser to start
const PAGE = readFileSync(join(TREE, "leafpeek", "tools", "browser_share.html"), "utf8");
// Each share is a canvas that changes all the time. Its number stands where the browser says what kind of share it is, which the page sends with each picture.
const SCRIPT = `<script>
let shares = 0;
navigator.mediaDevices.getDisplayMedia = async () => {
  const canvas = document.createElement("canvas"), pen = canvas.getContext("2d");
  let n = 0;
  setInterval(() => { pen.fillStyle = \`rgb(\${n++ % 256},0,0)\`; pen.fillRect(0, 0, 300, 150); }, 50);
  const stream = canvas.captureStream(), number = String(++shares);
  stream.getVideoTracks()[0].getSettings = () => ({displaySurface: number});
  return stream;
};
addEventListener("load", async () => {
  for (let press; (press = await (await fetch("/press")).text()); ) for (const one of press.split(" ")) document.getElementById(one).click();
});
</script>`;
const WAYS = { "from a worker": "", "from the page": "<script>window.Worker = undefined;</script>", "from the page, through a video": "<script>window.MediaStreamTrackProcessor = undefined;</script>" };

/** Whether the browser has given up this request, or does so within these seconds. */
function givenUp(answer, seconds) {
  if (answer.closed) return true;
  return new Promise((settle) => {
    const over = (how) => () => {
      clearTimeout(timer);
      answer.off("close", gone);
      settle(how);
    };
    const gone = over(true), timer = setTimeout(over(false), seconds * 1000);
    answer.on("close", gone);
  });
}

/** The page in a browser. `press` presses its buttons; `picture` gives the next picture: the number of its share, and of which shares a picture was still under way.
 * @param held how many of the first pictures get no answer until the page gives them up */
async function sharePage(t, way, held = 0) {
  const presses = new Told(), pictures = new Told(), open = new Map();
  let ended = false;
  const server = createServer(async (asked, answer) => {
    if (asked.method === "GET") {
      if (asked.url === "/press") {
        const press = await presses.next(3600).catch(() => "");
        return ended ? undefined : answered(answer, 200, press);
      }
      return answered(answer, 200, asked.url === "/" ? PAGE.replace("<script>", () => `${WAYS[way]}${SCRIPT}<script>`) : "", { "Content-Type": "text/html; charset=utf-8" });
    }
    if (await bodyOf(asked) === null) return;
    const share = JSON.parse(asked.headers["x-about"]).surface, waits = held-- > 0, before = [...open];
    open.set(answer, share);
    answer.on("close", () => open.delete(answer));
    const over = await Promise.all(before.map(([other]) => givenUp(other, 1))); // a moment, for its end to come here
    pictures.put([share, before.filter((_, n) => !over[n]).map(([, its]) => its)]);
    if (waits) await givenUp(answer, LIMIT);
    open.delete(answer);
    if (!answer.closed) answered(answer, 204);
  });
  const port = await listening(server), browser = start(program(), join(folderFor(t), "profile"), `http://127.0.0.1:${port}/`);
  afterwards(t, () => closed(server)); // after the browser's end, also when that does not come
  afterwards(t, async () => {
    ended = true;
    presses.put("");
    await killed(browser);
  });
  return { press: (...buttons) => presses.put(buttons.join(" ")), picture: () => pictures.next(LIMIT) };
}

for (const way of Object.keys(WAYS)) {
  for (const [held, when] of ["between two pictures", "while a picture waits for its answer"].entries()) {
    test(`after a quick stop and start only the new share sends and goes on: ${way}, ${when}`, { skip }, async (t) => {
      const page = await sharePage(t, way, held);
      page.press("share");
      assert.deepEqual(await page.picture(), ["1", []]);
      page.press("stop", "share");
      const sent = [];
      while (sent.length < 15) sent.push(await page.picture());
      const old = sent.filter(([share]) => share === "1").length; // those that came before the page was told to stop
      assert.ok(old < 10);
      assert.deepEqual(sent.slice(old), Array(15 - old).fill(["2", []]));
    });
  }
}

test("a window chosen twice is shared once", { skip }, async (t) => {
  // The button can be pressed again while the browser's chooser is still open
  const page = await sharePage(t, "from a worker");
  page.press("share", "share");
  for (let n = 0; n < 5; n += 1) assert.deepEqual(await page.picture(), ["1", []]);
});
