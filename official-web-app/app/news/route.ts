import { currentPlayer } from "../../shared/sign-in.ts";
import { answerWho } from "../answer-who.ts";

/** Tells an open page the news, and changes nothing. A POST, so that a browser names the page that asks and no cache keeps the answer. */
export const POST = (request: Request): Promise<Response> => answerWho(request, currentPlayer);
