import { answered, decline } from "../answers.ts";

/** Deletes the account of a player who does not agree. */
export const POST = (request: Request): Promise<Response> => answered(request, decline);
