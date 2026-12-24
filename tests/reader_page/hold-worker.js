// Asks for one part as LeafPeek's reader does, says what comes, and hangs when it is told to.
import { Hold } from "/lib/hold.js";

onmessage = ({ data }) => {
  if (data === "hang") {
    postMessage("hangs");
    for (;;);
  }
  new Hold(data, { elsewhere: () => postMessage("elsewhere"), unanswered() {}, letGo() {} }).take().then(() => postMessage("mine"));
};
