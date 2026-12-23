// Which page the part of the address behind # names. A browser never sends that part, so the server does not learn what is looked at.
import { routeFromHash, type Route } from "@leafpeek/web";

/** The address of the one page that is ours. All others are the library's, as in the local app. */
export const PROFILE = "#/profile";

/** The page to show; for anything unknown the Overview. */
export const pageAt = (hash: string): Route | "profile" => (hash === PROFILE ? "profile" : routeFromHash(hash));
