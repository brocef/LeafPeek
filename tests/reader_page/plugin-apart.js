// Two hostile plugins at the same time: one leaves something everywhere, the other looks for it (shares.js). Then the same in two ordinary workers of this page. And what the reader itself says of this browser.
import { readerForPlugins, tell, text } from "/plugins.js";

try {
  const { reader, does, next } = readerForPlugins(), shares = await text("/shares.js");
  const kit = (script) => `${shares}\npostMessage('{"type":"ready"}'); (async () => { postMessage(String(${script})); })();`;
  await step("asks the reader");
  does("apart", { name: "reader" });
  const { does: apart, description } = await next("reader", "apart"), frames = document.querySelectorAll("iframe").length;

  await step("starts two plugins");
  does("start", { name: "one", file: "", kit: kit("await leaves()") });
  await next("one", "ready");
  const address = await next("one", "said");
  does("start", { name: "other", file: "", kit: kit(`JSON.stringify(await finds(${JSON.stringify(address)}, false))`) });
  await next("other", "ready");
  const plugins = JSON.parse(await next("other", "said"));

  await step("starts two workers of the page");
  const asks = (worker, question) => new Promise((settle, fail) => { worker.onmessage = ({ data }) => settle(data); worker.onerror = ({ message }) => fail(new Error(message)); worker.postMessage(question); });
  const one = new Worker("/shares-control.js"), left = await asks(one, null), control = await asks(new Worker("/shares-control.js"), left);
  reader.end();
  await tell("/told", { apart, descriptions: [description, navigator.userAgent], frames, plugins, control });
} catch (error) {
  await tell("/failed", String(error?.stack ?? error));
}
