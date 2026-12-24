import { ourDatabase } from "../../shared/database.ts";
import { KINDS, readDetails, readWords, type Kind } from "../../shared/feedback.ts";
import { saveFeedback } from "../../shared/feedback-store.ts";
import { forPlayer, refuse } from "./answer.ts";

/** Bytes of the largest form: 2,000 letters at 12 bytes each, and the details at three times their size, since a form writes most signs as three. */
const LONGEST = 60_000;
const ID = /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/;

const isKind = (text: string): text is Kind => (KINDS as readonly string[]).includes(text);

/** What the page sent as the details, or undefined when it is no JSON. */
function parsed(text: string | null): unknown {
  try {
    return JSON.parse(text ?? "");
  } catch {
    return undefined;
  }
}

/** Saves what a player reports or suggests. Everything is looked at before the database is asked, which would write a row that it refuses into its log. */
export const POST = (request: Request): Promise<Response> => forPlayer(request, LONGEST, async (form, account) => {
  const [id, kind, words, sent] = [form.get("id") ?? "", form.get("kind") ?? "", readWords(form.get("words") ?? ""), parsed(form.get("details"))];
  if (!ID.test(id) || !isKind(kind) || words === undefined || sent === undefined) return refuse(422);
  const { format, site, ...more } = readDetails(sent);
  const details = kind === "idea" ? { format, ...(site && { site }) } : { format, ...(site && { site }), ...more };
  const outcome = await saveFeedback(ourDatabase(), { id, account, kind, words, details });
  if (outcome === "account" || outcome === "site") return Response.json({ limit: outcome }, { status: 429 });
  return refuse({ saved: 204, "another's": 409, gone: 401 }[outcome]);
});
