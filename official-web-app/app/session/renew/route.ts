import { renewSession } from "../../../shared/sign-in.ts";
import { answerWho } from "../../answer-who.ts";

/** Renews the session, and tells the news. */
export const POST = (request: Request): Promise<Response> => answerWho(request, renewSession);
