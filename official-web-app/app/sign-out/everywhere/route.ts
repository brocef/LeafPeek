import { answerSignOut } from "../answer.ts";

export const POST = (request: Request): Promise<Response> => answerSignOut(request, true);
