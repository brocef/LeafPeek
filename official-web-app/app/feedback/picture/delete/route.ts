import { ourDatabase } from "../../../../shared/database.ts";
import { dropPicture } from "../../../../shared/picture-store.ts";
import { forPlayer, isId, refuse } from "../../answer.ts";

/** Deletes the picture of a report of this player, which takes no other from then on. The same answer whether or not there was one. */
export const POST = (request: Request): Promise<Response> => forPlayer(request, 1000, async (form, account) => {
  const report = form.get("id") ?? "";
  if (!isId(report)) return refuse(422);
  await dropPicture(ourDatabase(), report, account);
  return refuse(204);
});
