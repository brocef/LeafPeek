// An honest plugin that writes as many lines as the kit lets out, and draws 5 times a second as LeafPeek asks it to, while its guard stands still for 5 seconds, and the reader for 5 seconds that begin in the middle of those.
import { readerForPlugins, tell, text } from "/plugins.js";

const STANDS = 5000; // milliseconds
const EVERY = 200; // milliseconds from one state to the next
const LAST = 60; // the number of the last state: 12 seconds after the first
try {
  const { reader, does, next } = readerForPlugins();
  const guard = `${await text("/reader/1-0/plugin-guard.js")}\nsetTimeout(() => { const end = performance.now() + ${STANDS}; while (performance.now() < end); }, 1000);`;
  does("start", { name: "chatty", guard, file: `export default (leafpeek) => { leafpeek.draw((state) => [{ type: "notice", text: String(state.time) }]); setInterval(() => { for (let n = 0; n < 10; n += 1) leafpeek.log("a line"); }, 20); };` });
  await next("chatty", "ready");
  let sent = 0, longest = 0, before = performance.now();
  const sends = setInterval(() => {
    sent += 1;
    if (sent === 3000 / EVERY) does("stand", { name: "reader", milliseconds: STANDS });
    does("send", { name: "chatty", text: JSON.stringify({ type: "state", time: sent, values: {}, unread: [], areas: {} }) });
    if (sent === LAST) clearInterval(sends);
  }, EVERY);
  let lines = 0, drawings = 0;
  for (let last = 0; last < LAST;) {
    const said = JSON.parse(await next("chatty", "said")), now = performance.now(); // fails when it is ended
    [longest, before] = [Math.max(longest, now - before), now];
    if (said.type === "log") lines += 1;
    else [drawings, last] = [drawings + 1, Number(said.panel[0].text)];
  }
  reader.end();
  await tell("/told", { lines, drawings, longest });
} catch (error) {
  await tell("/failed", String(error?.stack ?? error));
}
