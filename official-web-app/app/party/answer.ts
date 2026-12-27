import { mustAgree } from "../../shared/agreement-store.ts";
import { ourDatabase } from "../../shared/database.ts";
import { inTime } from "../../shared/in-time.ts";
import { log } from "../../shared/log.ts";
import { isOurOrigin } from "../../shared/origin.ts";
import { PARTY, readCounts, readName, type Count, type PartyAnswer } from "../../shared/party.ts";
import { countRequest, type Entry, type Refused } from "../../shared/party-store.ts";
import { currentPlayer, UNTIL } from "../../shared/sign-in.ts";
import { readForm } from "../form.ts";

const refuse = (status: number) => new Response(null, { status });

/** Bytes of the longest form: a name of 20 signs at 12 bytes each, and three numbers with what belongs to them. */
const LONGEST = 2000;

/** What the store said, as the page hears it. */
function answered(outcome: PartyAnswer | Refused): Response {
  if (outcome === "gone") return refuse(401);
  if (outcome === "account" || outcome === "site") return Response.json({ limit: outcome }, { status: 429 });
  return Response.json(outcome);
}

/** Answers a page of the player whose cookie comes along, within 1.5 seconds: while a run waits its memory counts, and a database that is slow would else use up what the site has for everybody
 * (docs/design.md, "Parties"). A request of a signed-in account counts, also when it is refused for what stands in it (422) or since nobody can join (200). Not counted is what is refused before it is looked
 * at: of another site or of an account that has still to agree (403), of another account's page (409), too long (413), or no form (415).
 * @param read gives what the form says, or undefined when it is not as our pages send it
 * @param work gets last whether the request may be counted
 * @param leaves whether it is "leave", for which nobody must have agreed to the terms. Of an account that has not, nothing is counted, since no row of it may stay */
export async function forMember<T>(request: Request, read: (form: URLSearchParams) => T | undefined, work: (sent: T, account: string, until: number, counts: boolean) => Promise<PartyAnswer | Refused | "left">, leaves = false): Promise<Response> {
  const until = Math.min(Date.now() + PARTY.time, Number(request.headers.get(UNTIL)) || Infinity); // proxy.ts has begun it
  if (!isOurOrigin(request.headers.get("origin"))) return refuse(403);
  const form = await readForm(request, LONGEST);
  if (form instanceof Response) return form;
  const headers = new Headers(request.headers);
  headers.set(UNTIL, String(until));
  const player = await currentPlayer(headers);
  if (player === "away") return refuse(503);
  if (player === "nobody") return refuse(401);
  if (player.account !== form.get("account")) return refuse(409);
  try {
    const hasToAgree = await inTime(until, mustAgree(player));
    if (hasToAgree && !leaves) return refuse(403);
    const sent = read(form);
    if (sent === undefined) {
      const counted = await countRequest(ourDatabase(), player.account, until);
      return counted === "counted" ? refuse(422) : answered(counted);
    }
    const outcome = await work(sent, player.account, until, !hasToAgree);
    return outcome === "left" ? refuse(204) : answered(outcome);
  } catch (error) {
    log("a party's request could not be answered", { error });
    return refuse(503);
  }
}

/** The numbers that a page sends as JSON; undefined for anything else. */
export function countsIn(form: URLSearchParams): Count[] | undefined {
  try {
    return readCounts(JSON.parse(form.get("counts") ?? ""));
  } catch {
    return undefined;
  }
}

/** The name and the numbers with which somebody makes or joins a party. */
export function entryIn(form: URLSearchParams): Entry | undefined {
  const [name, counts] = [readName(form.get("name") ?? ""), countsIn(form)];
  return name !== undefined && counts ? { name, counts } : undefined;
}
