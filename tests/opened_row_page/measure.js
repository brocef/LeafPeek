// Holds LeafPeek's own page in one frame for each width, opens the first row that unfolds in each, and tells tests/test_opened_row_in_browser.py where
// what it shows stands: in the page as it is, and with the table's parent only as wide as its content.
const { widths, route } = await (await fetch("/measure/how")).json();

/** What `find` gives in the frame's page, once it gives something. */
function once(page, find) {
  const found = find();
  if (found) return Promise.resolve(found);
  return new Promise((done) => {
    const watch = new MutationObserver(() => {
      const now = find();
      if (!now) return;
      watch.disconnect();
      done(now);
    });
    watch.observe(page, { childList: true, subtree: true, attributes: true });
  });
}

/** How far each part under the row stands from the left and the right edge of what is in view of the table, with the table scrolled to one end. */
function room(table, detail, scrolled) {
  table.scrollLeft = scrolled;
  const left = table.getBoundingClientRect().left;
  return [...detail.querySelectorAll(":scope > td > .lp-part")].map((part) => {
    const at = part.getBoundingClientRect();
    return [at.left - left, left + table.clientWidth - at.right];
  });
}

async function measured(frame) {
  const page = frame.contentDocument;
  const row = await once(page, () => page.querySelector('tr.lp-table-row[aria-expanded="false"]'));
  const table = row.closest(".lp-table");
  const open = async () => {
    row.click();
    return once(page, () => row.getAttribute("aria-expanded") === "true" && row.nextElementSibling);
  };
  const shut = async () => {
    row.click();
    await once(page, () => row.getAttribute("aria-expanded") === "false");
  };
  const detail = await open();
  const found = { width: frame.contentWindow.innerWidth, view: table.clientWidth, whole: table.scrollWidth, ends: [room(table, detail, 0), room(table, detail, table.scrollWidth)] };
  await shut();
  table.parentElement.style.width = "fit-content"; // nothing else in it gives it a width
  found.alone = { shut: table.clientWidth };
  const again = await open();
  Object.assign(found.alone, { open: table.clientWidth, ends: [room(table, again, 0), room(table, again, table.scrollWidth)] });
  return found;
}

async function main() {
  const frames = widths.map((width) => {
    const frame = document.createElement("iframe");
    Object.assign(frame, { width, height: 800, src: `/${route}` });
    frame.style.border = "0";
    document.body.append(frame);
    return frame;
  });
  await Promise.all(frames.map((frame) => new Promise((done) => frame.addEventListener("load", done, { once: true }))));
  await fetch("/measure/told", { method: "POST", body: JSON.stringify(await Promise.all(frames.map(measured))) });
}

addEventListener("unhandledrejection", (event) => void fetch("/measure/failed", { method: "POST", body: String(event.reason?.stack ?? event.reason) }));
await main();
