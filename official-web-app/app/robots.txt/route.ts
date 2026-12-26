import { readSettings, SITE } from "../../shared/settings.ts";
import { asText, ROBOTS } from "../programs.ts";

export const dynamic = "force-dynamic";

/** What crawlers are asked. It stops no program that does not ask. A copy says nothing, since its rules are not ours to set. */
export const GET = (): Response => (readSettings(process.env).address === SITE ? asText(ROBOTS) : new Response(null, { status: 404 }));
