import { ourDatabase } from "../../../shared/database.ts";
import { makeParty } from "../../../shared/party-store.ts";
import { entryIn, forMember } from "../answer.ts";

/** Makes a party with this player in it. The answer alone holds its code. */
export const POST = (request: Request): Promise<Response> => forMember(request, entryIn, (entry, account, until) => makeParty(ourDatabase(), account, entry, until));
