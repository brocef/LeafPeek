// What a page says when something failed (the spec's section 5). A page's address names one of these; the page says only these
// sentences, so nobody can put words of their own on it.
export const PROBLEMS = {
  cancelled: "You did not finish at Discord, so you are not signed in.",
  expired: "This sign-in took too long or was used already. Press the button to begin again.",
  refused: "Discord did not accept this sign-in. Press the button to begin again.",
  setup: "Sign-in is not set up correctly on this server. Please tell the person who runs it.",
  discord: "Discord is not answering. Try again in a few minutes.",
  deleting: "This account is being deleted. Try again later.",
  database: "The server cannot reach its database. Try again in a minute.",
  still_signed_in: "You are still signed in, because the server cannot reach its database. Try again in a minute.",
  // Not "are still signed in": when the button was pressed twice, the first press has signed them out.
  already_signed_out: "You were already signed out in this browser. Your other devices may still be signed in: sign in again to sign out everywhere.",
  failed: "Sign-in did not work. Try again.",
} as const;

export type Problem = keyof typeof PROBLEMS;

/** The sentence for what a page's address names; the last one for anything unknown, and none when it names nothing. */
export function sentenceFor(problem: string | string[] | undefined): string | undefined {
  if (problem === undefined) return undefined;
  return typeof problem === "string" && Object.hasOwn(PROBLEMS, problem) ? PROBLEMS[problem as Problem] : PROBLEMS.failed;
}
