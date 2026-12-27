import { ourDatabase } from "../../../shared/database.ts";
import { PICTURES } from "../../../shared/feedback.ts";
import { beforeThePicture, savePicture } from "../../../shared/picture-store.ts";
import { readPicture } from "../../../shared/png.ts";
import { readBody } from "../../form.ts";
import { fromPlayer, isId, refuse } from "../answer.ts";

/** Saves the picture that a player adds to a problem, right after the report itself (shared/picture-store.ts). The body is the PNG alone. Whose it is and of which report stand in two headers, since an address
 * would go into the logs. Everything else is looked at before the picture is unpacked, also whether the report is this player's and may have one. */
export async function POST(request: Request): Promise<Response> {
  const report = request.headers.get("leafpeek-report") ?? "";
  return fromPlayer(request, async () => {
    if (!isId(report)) return refuse(422);
    const body = await readBody(request, "image/png", PICTURES.bytes);
    return body instanceof Response ? body : { account: request.headers.get("leafpeek-account"), body };
  }, async ({ body }, account) => {
    const answers = { saved: 204, none: 409 };
    const certain = await beforeThePicture(ourDatabase(), report, account);
    if (certain) return refuse(answers[certain]);
    const picture = readPicture(body);
    if (!picture) return refuse(422);
    const outcome = await savePicture(ourDatabase(), report, account, picture);
    if (outcome === "account" || outcome === "site") return Response.json({ limit: outcome }, { status: 429 });
    return refuse(answers[outcome]);
  }, true);
}
