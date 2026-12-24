import { ourDatabase } from "../../../shared/database.ts";
import { feedbackOf } from "../../../shared/feedback-store.ts";
import { forPlayer } from "../answer.ts";

/** What the player of this page sent, with what became of it. A POST, as the news. */
export const POST = (request: Request): Promise<Response> => forPlayer(request, 1000, async (_, account) => Response.json(await feedbackOf(ourDatabase(), account)));
