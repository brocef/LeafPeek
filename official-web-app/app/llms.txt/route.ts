import { readSettings, SITE } from "../../shared/settings.ts";
import { asText, LLMS } from "../programs.ts";

export const dynamic = "force-dynamic";

/** Where AI agents look for a word to them. A copy says nothing, since its rules are not ours to set. */
export const GET = (): Response => (readSettings(process.env).address === SITE ? asText(LLMS) : new Response(null, { status: 404 }));
