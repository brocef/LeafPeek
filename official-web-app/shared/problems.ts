// What a page says when something failed (the spec's section 5). A page's address names one of these; the page says only these
// sentences, so nobody can put words of their own on it.
export const PROBLEMS = {
  cancelled: "You did not finish at Discord, so you are not signed in.",
  expired: "This sign-in took too long or was used already. Press the button to begin again.",
  database: "The sign-in is not answering. Try again in a minute.",
  still_signed_in: "You are still signed in, because the sign-in is not answering. Try again in a minute.",
  // Not "are still signed in": when the button was pressed twice, the first press has signed them out.
  already_signed_out: "You were already signed out in this browser. Your other devices may still be signed in: sign in again to sign out everywhere.",
  perhaps_deleted: "You are signed out. We could not find out whether your account was deleted. Write to us with your account number, which LeafPeek showed when it got no answer, and we will look: the address is in our Privacy Policy. "
    + "What LeafPeek keeps in this browser is untouched. A button in that policy deletes it.",
  deleted_not_here: "Your account is deleted. If LeafPeek kept something in this browser, it is still here: a button in our Privacy Policy deletes it.",
  failed: "Sign-in did not work. Try again.",
  // Of the page that asks a new account to agree (app/agreement/answers.ts). Each says no more than is known: what an earlier press did, nobody can say while Supabase or our database is away.
  answer_unknown: "We do not know whether your answer was saved. Try again in a minute.",
  nothing_deleted: "This press deleted nothing. Try again in a minute.",
  not_deleted: "Your account was not deleted, because LeafPeek is not answering. Try again in a minute.",
  deletion_unknown: "We do not know whether your account is deleted. Try again in a minute.",
  signed_out_before: "You were signed out before, so this press deleted nothing.",
  no_tick_terms: "The box for the Terms of Service had no tick. To go on, tick both boxes.",
  no_tick_privacy: "The box for the Privacy Policy had no tick. To go on, tick both boxes.",
  no_tick_both: "The boxes for the Terms of Service and the Privacy Policy had no tick. To go on, tick both boxes.",
  text_changed: "The text has changed since you opened this page. Please look at it again.",
  tick_first: "Tick the box first if you want to delete your account and all that you sent.",
} as const;

export type Problem = keyof typeof PROBLEMS;

/** Whether a page's address names one of these. */
export const isOneOf = <Name extends Problem>(names: readonly Name[], problem: string | string[] | undefined): problem is Name => (names as readonly unknown[]).includes(problem);

/** What a page's address names in the same way when all went well. */
export const DELETED = { name: "deleted", text: "Your account is deleted, and so is what LeafPeek kept in this browser." } as const;

/** The sentence for what a page's address names; the last one for anything unknown, and none when it names nothing. */
export function sentenceFor(problem: string | string[] | undefined): string | undefined {
  if (problem === undefined) return undefined;
  return typeof problem === "string" && Object.hasOwn(PROBLEMS, problem) ? PROBLEMS[problem as Problem] : PROBLEMS.failed;
}
