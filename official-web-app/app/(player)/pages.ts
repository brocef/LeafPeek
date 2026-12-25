// Which page the part of the address behind # names. A browser never sends that part, so the server does not learn what is looked at.
import { routeFromHash, type Route } from "@leafpeek/web";

/** The addresses of the three pages that are ours. All others are the library's, as in the local app. */
export const PROFILE = "#/profile";
export const FEEDBACK = "#/feedback";
/** The library leaves this in the address where it has taken a code out of it (app/overlay-code.ts). */
export const OVERLAY = "#/overlay";

type Ours = "profile" | "feedback" | "overlay";
const OURS: Readonly<Record<string, Ours>> = { [PROFILE]: "profile", [FEEDBACK]: "feedback", [OVERLAY]: "overlay" };

/** The page to show; for anything unknown the Overview. */
export const pageAt = (hash: string): Route | Ours => (Object.hasOwn(OURS, hash) ? OURS[hash]! : routeFromHash(hash));
