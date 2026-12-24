// What a page says when something failed (the spec's section 5). A page's address names one of these; the page says only these
// sentences, so nobody can put words of their own on it.
export const PROBLEMS = {
  cancelled: "You did not finish at Discord, so you are not signed in.",
  expired: "This sign-in took too long or was used already. Press the button to begin again.",
  database: "The sign-in is not answering. Try again in a minute.",
  still_signed_in: "You are still signed in, because the sign-in is not answering. Try again in a minute.",
  // Not "are still signed in": when the button was pressed twice, the first press has signed them out.
  already_signed_out: "You were already signed out in this browser. Your other devices may still be signed in: sign in again to sign out everywhere.",
  perhaps_deleted: "You are signed out. We could not find out whether your account was deleted. Write to us with your account number, which LeafPeek showed when it got no answer, and we will look: the address is in our privacy notice. "
    + "What LeafPeek keeps in this browser is untouched. A button in the notice deletes it.",
  deleted_not_here: "Your account is deleted. What LeafPeek kept in this browser is still here: a button in our privacy notice deletes it.",
  failed: "Sign-in did not work. Try again.",
} as const;

export type Problem = keyof typeof PROBLEMS;

/** What a page's address names in the same way when all went well. */
export const DELETED = { name: "deleted", text: "Your account is deleted, and so is what LeafPeek kept in this browser." } as const;

/** The sentence for what a page's address names; the last one for anything unknown, and none when it names nothing. */
export function sentenceFor(problem: string | string[] | undefined): string | undefined {
  if (problem === undefined) return undefined;
  return typeof problem === "string" && Object.hasOwn(PROBLEMS, problem) ? PROBLEMS[problem as Problem] : PROBLEMS.failed;
}
