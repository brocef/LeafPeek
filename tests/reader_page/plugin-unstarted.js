// The page's policy refuses the frame of a plugin. Once the reader has said that it does not seem to start, the same frame is led to an address that the policy allows. For tests/browser/plugin-unstarted.test.mjs.
import { readerForPlugins, tell } from "/plugins.js";

const PLUGIN = `/* leafpeek-plugin\nname: made_up\ntitle: Made up\nversion: 1.0.0\nkit: 1\nreads: []\n*/\nexport default () => {};`;

try {
  const { next, does } = readerForPlugins(), from = performance.now(), said = [];
  let refused = false;
  document.addEventListener("securitypolicyviolation", ({ effectiveDirective }) => { refused ||= effectiveDirective === "frame-src"; });
  does("start", { name: "one", file: PLUGIN, watched: true });
  const first = await next("one", "unstarted"), seconds = (performance.now() - from) / 1000;
  said.push(first.is);
  document.querySelector("iframe").src = "/reader/allowed/plugin-frame.html"; // the first is the plugin's own. The others are those of new guards
  said.push((await next("one", "unstarted")).is);
  await next("one", "ready");
  await tell("/told", { seconds, looks: first.looks, said, refused, runs: true });
} catch (error) {
  await tell("/failed", String(error?.stack ?? error));
}
