// LeafPeek's reader, which the test's page can have broken: at the `at`-th thing that it asks for `inside` one of its calls, or at 0 as such a call begins, so many `times`. With `atItsEnd` only once the page
// has it finish.
import { breaks } from "./breaks.mjs";
import "./worker.js";

const channel = new BroadcastChannel("breaks"), hears = self.onmessage;
let last = () => undefined;
self.onmessage = (event) => {
  if (event.data.type === "finish") last();
  hears(event);
};
channel.onmessage = ({ data: { inside, at, times, how, atItsEnd } }) => {
  const begin = () => breaks((asked) => asked.inside === inside && asked.since === at, { times, how });
  if (atItsEnd) last = begin;
  else begin();
  channel.postMessage("heard");
};
