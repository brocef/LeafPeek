// What the two buttons of the page that asks to agree lead to (AgreementPage.tsx). Each check ends in a step of its own, in the order of the table in docs/design.md, "Agreeing to the terms".
import { currentOf, type Entries, ENTRIES, type Which } from "../../shared/agreement.ts";
import { isAsked, saveAgreement, standingOf } from "../../shared/agreement-store.ts";
import { ourDatabase } from "../../shared/database.ts";
import { log } from "../../shared/log.ts";
import { isOurOrigin } from "../../shared/origin.ts";
import type { Problem } from "../../shared/problems.ts";
import { currentPlayer, deleteAccount, type Step } from "../../shared/sign-in.ts";
import { readForm } from "../form.ts";
import { sendTo } from "../send.ts";

type Answer = (request: Headers, form: URLSearchParams) => Promise<Step>;

/** Answers a form of our own pages, and refuses any other. */
export async function answered(request: Request, answer: Answer): Promise<Response> {
  if (!isOurOrigin(request.headers.get("origin"))) return new Response(null, { status: 403 });
  const form = await readForm(request);
  return form instanceof Response ? form : sendTo(await answer(request.headers, form));
}

const player = (problem?: Problem): Step => ({ to: problem ? `/?problem=${problem}` : "/", cookies: [] });
const signIn = (problem?: Problem, cookies: string[] = []): Step => ({ to: problem ? `/sign-in?problem=${problem}` : "/sign-in", cookies });

/** "Continue". The value of a ticked box is the number of the text that the page showed. */
export async function agree(request: Headers, form: URLSearchParams, entries: Entries = ENTRIES): Promise<Step> {
  const who = await currentPlayer(request);
  if (who === "nobody") return signIn(); // also when an earlier press deleted the account
  if (who === "away") return player("answer_unknown");
  if (who.account !== form.get("account") || !isAsked(who)) return player();
  try {
    if ((await standingOf(ourDatabase(), who.account)).agreed) return player();
    const [terms, privacy] = [form.get("terms"), form.get("privacy")];
    if (terms === null || privacy === null) return player(terms !== null ? "no_tick_privacy" : privacy !== null ? "no_tick_terms" : "no_tick_both");
    const numbers = { terms: currentOf(entries, "terms").number, privacy: currentOf(entries, "privacy").number } satisfies Record<Which, number>;
    if (terms !== String(numbers.terms) || privacy !== String(numbers.privacy)) return player("text_changed");
    return (await saveAgreement(ourDatabase(), who.account, numbers)) === "gone" ? signIn() : player();
  } catch (error) {
    log("an agreement could not be saved", { error });
    return player("answer_unknown");
  }
}

/** "No, delete my account". It never deletes an account that has agreed or is not asked, and one that has sent something only with the tick for that. */
export async function decline(request: Headers, form: URLSearchParams): Promise<Step> {
  const done = await deleteAccount(request, form.get("account"), async (who): Promise<"settled" | "tick_first" | "not_deleted" | undefined> => {
    if (!isAsked(who)) return "settled";
    try {
      const { agreed, sent } = await standingOf(ourDatabase(), who.account);
      if (agreed) return "settled";
      return sent && form.get("all") !== "yes" ? "tick_first" : undefined;
    } catch (error) {
      log("whether an account may be deleted could not be seen", { error });
      return "not_deleted";
    }
  });
  switch (done.status) {
    case 204: return signIn("deleted_not_here", done.cookies);
    case 401: return signIn("signed_out_before", done.cookies);
    case 409: return player();
    case 503: return player(done.begun ? "deletion_unknown" : "nothing_deleted");
    case "kept": return player(done.reason === "settled" ? undefined : done.reason);
  }
}
