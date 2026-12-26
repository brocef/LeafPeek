import { readSettings, SITE } from "../../shared/settings.ts";
import { asText, ROBOTS, ROBOTS_OF_A_COPY } from "../programs.ts";

export const dynamic = "force-dynamic";

/** What crawlers are asked. It stops no program that does not ask. */
export const GET = (): Response => asText(readSettings(process.env).address === SITE ? ROBOTS : ROBOTS_OF_A_COPY);
