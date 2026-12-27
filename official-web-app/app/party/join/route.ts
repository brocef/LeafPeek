import { ourDatabase } from "../../../shared/database.ts";
import { readCode } from "../../../shared/party.ts";
import { joinParty } from "../../../shared/party-store.ts";
import { entryIn, forMember } from "../answer.ts";

/** Joins the party whose code the player typed. The code stands in the form, since an address would go into the logs. */
export const POST = (request: Request): Promise<Response> => forMember(request, (form) => {
  const [code, entry] = [readCode(form.get("code") ?? ""), entryIn(form)];
  return code !== undefined && entry ? { code, entry } : undefined;
}, ({ code, entry }, account, until) => joinParty(ourDatabase(), account, code, entry, until));
