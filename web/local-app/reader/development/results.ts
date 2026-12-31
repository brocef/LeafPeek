// What the Development plugin wants saved goes to the local site, which has it saved on this computer (rust/keeper/). One request after another, so that they are done in the order in which they were asked for. Nothing
// is ever sent again by itself: whoever wants a second try presses once more. How long to wait is the plugin's own affair, so nothing here gives up on a request.
import type { More } from "../../../library/src/reader/work.js";

/** The header in which the secret of the site's run goes back to it. */
const SECRET = "X-LeafPeek-Development";
const LONGEST = 300; // letters of the site's own reason

/** What went wrong, in words for the panel. */
class Failed extends Error {}

const why = async (answer: Response): Promise<string> => (await answer.text().catch(() => "")).trim().split("\n")[0]!.slice(0, LONGEST) || `it answered with ${answer.status}`;

/** The keeper's answer to one request, as text. It fails with `Failed` alone. */
async function saved(address: string, request: ArrayBuffer): Promise<string> {
  const gone = () => new Failed("Nothing was saved: the local site does not answer.");
  // Asked for each time, which costs nothing here: the site may have been started again since
  const secret = await fetch(address, { cache: "no-store" }).catch(() => { throw gone(); });
  if (!secret.ok) throw new Failed(`Nothing was saved: the local site refused it (${await why(secret)}).`);
  const its = (await secret.text().catch(() => { throw gone(); })).trim();
  const broke = () => new Failed("The connection to the local site broke: it may still have been saved.");
  const answer = await fetch(address, { method: "POST", cache: "no-store", headers: { [SECRET]: its, "Content-Type": "application/octet-stream" }, body: request }).catch(() => { throw broke(); });
  if (!answer.ok) throw new Failed(`Nothing was saved: the local site refused it (${await why(answer)}).`);
  const text = await answer.text().catch(() => { throw broke(); });
  let told: { answers?: unknown; wrong?: unknown };
  try {
    told = JSON.parse(text);
  } catch {
    throw new Failed("The local site's answer cannot be understood: it may still have been saved.");
  }
  if (typeof told.wrong === "string") throw new Failed(`Nothing was saved: ${told.wrong}.`);
  if (!Array.isArray(told.answers)) throw new Failed("The local site's answer cannot be understood: it may still have been saved.");
  return text;
}

/** What the plugin asked for, from the head of the request (rust/keeper/src/speaks.rs). */
function askedFor(request: ArrayBuffer): Record<string, unknown> {
  const length = new DataView(request).getUint32(0, true);
  return JSON.parse(new TextDecoder().decode(new Uint8Array(request, 4, length))).ask;
}

/** The answer that the plugin gets when none came from the keeper. To its question for the tasks it is told that nothing can be saved, and why: else it would wait for the tasks for ever. */
function failed(request: ArrayBuffer, text: string): string {
  const { kind, task = "", number } = askedFor(request);
  const answer = kind === "tasks"
    ? { type: "tasks", folder: "", missing: false, pictures: "browser", collects: false, why: `${text} Turn this plugin off and on again to try once more.`, tasks: [], problems: [], leftovers: 0 }
    : { type: "collected", task, kind, status: "failed", name: "", text, ...(number !== undefined && { number }) };
  return JSON.stringify({ answers: [answer] });
}

/** Sends each request to this address, and hands back what came of it. */
export function resultsTo(address: string): More {
  let before = Promise.resolve();
  return (request, answer) => {
    before = before.then(async () => {
      const text = await saved(address, request).catch((error: unknown) => failed(request, error instanceof Failed ? error.message : `It may not have been saved: ${String(error)}.`));
      answer(text);
    }).catch((error: unknown) => console.error(error)); // the next one is sent all the same
  };
}
