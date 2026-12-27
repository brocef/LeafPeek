import { ourDatabase } from "../../../shared/database.ts";
import { closeParty } from "../../../shared/party-store.ts";
import { forMember } from "../answer.ts";

/** Closes joining, for whoever made the party. */
export const POST = (request: Request): Promise<Response> => forMember(request, () => ({}), (_, account, until) => closeParty(ourDatabase(), account, until));
