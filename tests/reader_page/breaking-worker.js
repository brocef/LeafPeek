// LeafPeek's reader, which the test's page can have broken: at the `at`-th thing that it asks for `inside` one of its calls, so many `times`.
import { breaks } from "./breaks.mjs";
import "./worker.js";

const channel = new BroadcastChannel("breaks");
channel.onmessage = ({ data: { inside, at, times } }) => {
  breaks((asked) => asked.inside === inside && asked.since === at, { times });
  channel.postMessage("heard");
};
