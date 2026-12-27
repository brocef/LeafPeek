import { ourDatabase } from "../../shared/database.ts";
import { askParty } from "../../shared/party-store.ts";
import { countsIn, forMember } from "./answer.ts";

/** Brings the player's numbers and gives the party's. Without `counts` it asks alone, as a page does that was just loaded. A POST, as the news. */
export const POST = (request: Request): Promise<Response> => forMember(request, (form) => {
  if (!form.has("counts")) return { counts: undefined };
  const counts = countsIn(form);
  return counts && { counts };
}, ({ counts }, account, until) => askParty(ourDatabase(), account, counts, until));
