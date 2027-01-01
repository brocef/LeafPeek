// What the Development plugin wants saved goes to the local site, which has it saved on this computer (rust/keeper/). One request after another, so that they are done in the order in which they were asked for. Nothing
// is ever sent again by itself: whoever wants a second try presses once more. The panel gives up first, after a minute at most; only a request that never ends is given up here, so that it does not hold up the others.
import type { More } from "../../../library/src/reader/work.js";

/** The header in which the secret of the site's run goes back to it. */
const SECRET = "X-LeafPeek-Development";
const LONGEST = 300; // letters of the site's own reason
const LIMIT = 90_000; // milliseconds for one question and its answer
/** Requests that may be there at once, the one under way among them. Each can hold a whole picture. */
const MOST = 4;

/** What went wrong, in words for the panel. */
class Failed extends Error {}

const why = async (answer: Response): Promise<string> => (await answer.text().catch(() => "")).trim().split("\n")[0]!.slice(0, LONGEST) || `it answered with ${answer.status}`;

type Ask = { kind?: unknown; task?: unknown; number?: unknown };

/** What the plugin asked for, from the head of the request (rust/keeper/src/speaks.rs). */
function askedFor(request: ArrayBuffer): Ask {
  const length = new DataView(request).getUint32(0, true);
  return JSON.parse(new TextDecoder().decode(new Uint8Array(request, 4, length))).ask;
}

/** The question for the tasks, as the page's program would write it. */
function forTheTasks(): ArrayBuffer {
  const head = new TextEncoder().encode(JSON.stringify({ ask: { type: "collect", kind: "tasks" } })), bytes = new Uint8Array(4 + head.length);
  new DataView(bytes.buffer).setUint32(0, head.length, true);
  bytes.set(head, 4);
  return bytes.buffer;
}

/** Whether the one that was asked for is among the answers. */
const isAnswered = ({ kind, number }: Ask, answers: unknown[]) =>
  (answers as { type?: unknown; number?: unknown }[]).some((one) => (kind === "tasks" ? one?.type === "tasks" : one?.type === "collected" && one.number === number));

/** Asks the site, and has `does` read the answer, both within the limit. It is never led to another address. */
async function asks<Got>(address: string, how: RequestInit, does: (answer: Response) => Promise<Got>): Promise<Got> {
  const limit = new AbortController(), late = setTimeout(() => limit.abort(), LIMIT);
  try {
    return await does(await fetch(address, { ...how, cache: "no-store", redirect: "error", signal: limit.signal }));
  } finally {
    clearTimeout(late);
  }
}

/** The keeper's answer to one request, as text. It fails with `Failed` alone. */
async function saved(address: string, request: ArrayBuffer): Promise<string> {
  const as = (sentence: string) => (error: unknown) => { throw error instanceof Failed ? error : new Failed(sentence); };
  // Asked for each time, which costs nothing here: the site may have been started again since
  const secret = await asks(address, {}, async (answer) => {
    if (!answer.ok) throw new Failed(`Nothing was saved: the local site refused it (${await why(answer)}).`);
    return (await answer.text()).trim();
  }).catch(as("Nothing was saved: the local site does not answer."));
  return asks(address, { method: "POST", headers: { [SECRET]: secret, "Content-Type": "application/octet-stream" }, body: request }, async (answer) => {
    if (answer.status >= 500) throw new Failed(`The local site failed (${await why(answer)}): it may still have been saved.`);
    if (!answer.ok) throw new Failed(`Nothing was saved: the local site refused it (${await why(answer)}).`);
    const text = await answer.text(), unclear = "The local site's answer cannot be understood: it may still have been saved.";
    const told = await Promise.resolve(text).then((its) => JSON.parse(its) as { answers?: unknown; wrong?: unknown } | null).catch(as(unclear));
    if (typeof told?.wrong === "string") throw new Failed(`Nothing was saved: ${told.wrong}.`);
    if (!Array.isArray(told?.answers) || !isAnswered(askedFor(request), told.answers)) throw new Failed(unclear);
    return text;
  }).catch(as("The connection to the local site broke: it may still have been saved."));
}

/** The answer that the plugin gets when none came from the keeper. To its question for the tasks it is told that nothing can be saved, and why: else it would wait for them for ever. Without a list the panel keeps the one it has. */
function failed(request: ArrayBuffer, text: string): string {
  const { kind, task = "", number } = askedFor(request);
  const answer = kind === "tasks" ? { type: "tasks", collects: false, why: `${text} Turn this plugin off and on again to try once more.` }
    : { type: "collected", task, kind, status: "failed", name: "", text, ...(number !== undefined && { number }) };
  return JSON.stringify({ answers: [answer] });
}

/** Sends each request to this address, and hands back what came of it. */
export function resultsTo(address: string): More {
  let before = Promise.resolve(), there = 0;
  return (request, answer) => {
    if (there >= MOST) return answer(failed(request, "Nothing was saved: earlier requests still wait."));
    there += 1;
    before = before.then(async () => {
      try {
        answer(await saved(address, request));
      } catch (error) {
        answer(failed(request, error instanceof Failed ? error.message : `It may not have been saved: ${String(error)}.`));
        // The panel waits for the tasks after each answer, since the count may have changed. None come with this one
        if (askedFor(request).kind !== "tasks") await saved(address, forTheTasks()).then(answer, () => undefined);
      }
    }).catch((error: unknown) => console.error(error)).finally(() => { there -= 1; }); // the next one is sent all the same
  };
}
