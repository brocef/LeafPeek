import { agree, answered } from "./answers.ts";

/** Notes that the player agrees to the terms and has read the Privacy Policy. */
export const POST = (request: Request): Promise<Response> => answered(request, agree);
