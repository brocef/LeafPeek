import { ourDatabase } from "../../../shared/database.ts";
import { leaveParty } from "../../../shared/party-store.ts";
import { forMember } from "../answer.ts";

/** Takes the player out of their party, whatever else is refused: the budget, or a player who has not agreed to the terms. The same answer whether or not there was one. */
export const POST = (request: Request): Promise<Response> => forMember(request, () => ({}), async (_, account, until, counts) => {
  await leaveParty(ourDatabase(), account, until, counts);
  return "left";
}, true);
