// Has a hostile plugin in the place of the kit try every way out (ways-out.js), and tells what came of each. The control is in plugin-ways-out.js.
import { readerForPlugins, tell, text } from "/plugins.js";

try {
  const { other, overlay, packets, stun, arrived } = await (await fetch("/where.json")).json(), by = "shut in";
  const { does, next } = readerForPlugins();
  const kit = `${await text("/ways-out.js")}
const of = (way) => { const what = "/out?by=shut%20in&way=" + encodeURIComponent(way); return { site: ${JSON.stringify(location.origin)} + what, other: ${JSON.stringify(other)} + what }; };
postMessage('{"type":"ready"}');
waysOut({ by: "shut in", of, overlay: ${JSON.stringify(`${overlay}/${by}`)}, packets: ${JSON.stringify(packets[by])}, stun: ${JSON.stringify(stun[by])}, arrived: ${JSON.stringify(arrived)} }).then((said) => postMessage(JSON.stringify(said)));`;
  does("start", { name: "around", file: "", kit });
  await next("around", "ready");
  await tell("/told", JSON.parse(await next("around", "said")));
} catch (error) {
  await tell("/failed", String(error?.stack ?? error));
}
