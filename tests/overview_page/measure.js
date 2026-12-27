// Holds LeafPeek's own page in one frame for each width, and tells tests/test_overview_in_browser.py where things stand in it. The test's server says at
// /measure/next which state the page will show, once it gives out that state's view, and takes at /measure/told what was measured.
const HIGH = 800;
const { widths, letters } = await (await fetch("/measure/how")).json();

/** Resolves once the frame's page shows this state: its number stands in the title of a card. */
function shown(frame, number) {
  const page = frame.contentDocument;
  const there = () => [...page.querySelectorAll(".lp-card-title")].some((title) => title.textContent.endsWith(` ${number}`));
  if (there()) return Promise.resolve();
  return new Promise((done) => {
    const watch = new MutationObserver(() => {
      if (!there()) return;
      watch.disconnect();
      done();
    });
    watch.observe(page, { childList: true, subtree: true, characterData: true });
  });
}

const box = (element) => {
  const { left, top, right, bottom } = element.getBoundingClientRect();
  return { left, top, right, bottom };
};

/** Where the text and the buttons in an element stand: a box for each line of each. */
function inside(element) {
  const range = element.ownerDocument.createRange();
  const walk = element.ownerDocument.createTreeWalker(element, NodeFilter.SHOW_TEXT);
  const found = [];
  while (walk.nextNode()) {
    range.selectNodeContents(walk.currentNode);
    if (walk.currentNode.textContent.trim() !== "") found.push(...[...range.getClientRects()].map(({ left, top, right, bottom }) => ({ left, top, right, bottom })));
  }
  return found;
}

/** What reaches past the edge of its own box: a figure past its tile, a word past its column. */
function spilling(card) {
  return [...card.querySelectorAll(".lp-stat, .lp-overview td, .lp-overview th")].filter((one) => {
    const edge = box(one).right + 0.1;
    return inside(one).some((line) => line.right > edge);
  }).map((one) => one.textContent);
}

function measured(frame) {
  const page = frame.contentDocument;
  const cards = [...page.querySelectorAll(".lp-grid > *")].map((card) => {
    const parts = [...card.querySelectorAll(".lp-overview > .lp-part")];
    const last = parts.at(-1);
    return {
      name: card.getAttribute("aria-label"), ...box(card), columns: [...card.querySelectorAll(".lp-overview th")].map((th) => box(th).left - box(card).left),
      cells: [...card.querySelectorAll(".lp-overview tbody tr")].map((row) => [...row.children].map((cell) => box(cell).left - box(card).left)),
      rows: [...card.querySelectorAll(".lp-overview tbody tr")].map(box), figures: [...card.querySelectorAll(".lp-overview .lp-stat")].map(box),
      spilling: spilling(card), last: last === undefined ? null : { text: last.textContent, button: last.querySelector("button") !== null, lines: inside(last) },
    };
  });
  const line = page.querySelector(".lp-unread");
  return {
    width: frame.contentWindow.innerWidth, height: frame.contentWindow.innerHeight, wide: page.documentElement.scrollWidth, cards, heading: box(page.querySelector(".lp-page-head")),
    line: line === null ? null : { text: line.textContent, lines: inside(line) },
  };
}

async function main() {
  const frames = widths.map((width) => {
    const frame = document.createElement("iframe");
    Object.assign(frame, { width, height: HIGH, src: "/" });
    frame.style.border = "0";
    document.body.append(frame);
    return frame;
  });
  await Promise.all(frames.map((frame) => new Promise((done) => frame.addEventListener("load", done, { once: true }))));
  for (const frame of frames) {
    const sheet = [...frame.contentDocument.styleSheets].at(-1);
    if (letters > 0) sheet.insertRule(`.lp-overview { letter-spacing: ${letters}em; }`, sheet.cssRules.length);
  }
  for (;;) {
    const answer = await fetch("/measure/next");
    if (answer.status === 204) return;
    const number = await answer.json();
    await Promise.all(frames.map((frame) => shown(frame, number)));
    await fetch("/measure/told", { method: "POST", body: JSON.stringify(frames.map(measured)) });
  }
}

const failed = (reason) => void fetch("/measure/failed", { method: "POST", body: String(reason?.stack ?? reason) });
addEventListener("unhandledrejection", (event) => failed(event.reason));
await main().catch(failed); // an error that ends the module itself is no unhandled rejection: a broken connection would only look like silence
