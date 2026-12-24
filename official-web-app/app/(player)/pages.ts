// Which page the part of the address behind # names. A browser never sends that part, so the server does not learn what is looked at.
import { routeFromHash, type Route } from "@leafpeek/web";

/** The addresses of the two pages that are ours. All others are the library's, as in the local app. */
export const PROFILE = "#/profile";
export const FEEDBACK = "#/feedback";

/** The page to show; for anything unknown the Overview. */
export const pageAt = (hash: string): Route | "profile" | "feedback" => (hash === PROFILE ? "profile" : hash === FEEDBACK ? "feedback" : routeFromHash(hash));
