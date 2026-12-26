import type { FormEvent } from "react";
import { Problem } from "../Problem.tsx";
import { DATA_STAY, SIGNING_OUT_ENDS_IT } from "./sharing-words.ts";
import type { SignOut } from "./signing-out.ts";
import { YourData } from "./YourData.tsx";
import { WhatYouSent } from "./Feedback.tsx";
import { isUnderWay, type Deleting, type DeletingState } from "./deleting.ts";

/** What the profile shows of an account. */
export type Account = {
  name: string;
  /** How the player signs in to it, in words. They come from the server, so that no file of a site's script mentions signing in with a name alone. */
  signedInWith: string;
  /** Its id at Supabase, which opens nothing. */
  account: string;
};

/** Signs out only when the browser's cookie is still of the account that this page shows. */
const AccountField = ({ account }: Pick<Account, "account">) => <input type="hidden" name="account" value={account} />;

/** @param failed whether a sign-out has just failed
 * @param endsReading whether LeafPeek runs on this page, or is saving for the last time: then a second press waits for the same save as the first
 * @param signOut ends it, and signs out once all is saved
 * @param leaves whether the page is about to be left already */
export function Profile({ name, signedInWith, account, failed, endsReading, signOut, deleting, deletingState, leaves }: Account & {
  failed: boolean; endsReading: boolean; signOut: (to: SignOut) => void; deleting: Deleting; deletingState: DeletingState; leaves: boolean;
}) {
  const deletes = isUnderWay(deletingState);
  /** With LeafPeek the site is left only once it has saved. Without LeafPeek, or without a script, the form is sent as any other. */
  const afterSaving = (to: SignOut) => (event: FormEvent) => {
    if (!endsReading) return;
    event.preventDefault();
    signOut(to);
  };
  return (
    <>
      <header className="lp-page-head"><h1>Profile</h1></header>
      {failed && <Problem problem="still_signed_in" />}
      <section className="lp-card site-profile" aria-label="Account">
        <h2 className="lp-card-title">Account</h2>
        <dl className="lp-pairs">
          <div className="lp-pair"><dt>Name</dt><dd>{name}</dd></div>
          <div className="lp-pair"><dt>Signed in with</dt><dd>{signedInWith}</dd></div>
          <div className="lp-pair"><dt>Account number</dt><dd>{account}</dd></div>
        </dl>
        <p className="lp-card-text"><a href="/privacy" target="_blank" rel="noopener">What we keep about you</a></p>
        <p className="lp-card-text"><a href="/terms" target="_blank" rel="noopener">Terms of use</a></p>
        <p className="lp-card-text"><a href="/licences" target="_blank" rel="noopener">Licences</a></p>
      </section>
      <section className="lp-card site-profile" aria-label="Signing out">
        <h2 className="lp-card-title">Signing out</h2>
        <p className="site-promise">{endsReading && `${SIGNING_OUT_ENDS_IT} `}{DATA_STAY}</p>
        <form action="/sign-out" method="post" onSubmit={afterSaving("/sign-out")}>
          <AccountField account={account} />
          <button className="lp-button" disabled={deletes}>Sign out</button>
          <p className="lp-card-text">This ends your sign-in in this browser.</p>
        </form>
        <form action="/sign-out/everywhere" method="post" onSubmit={afterSaving("/sign-out/everywhere")}>
          <AccountField account={account} />
          <button className="lp-button" disabled={deletes}>Sign out everywhere</button>
          <p className="lp-card-text">This ends every sign-in of this account that is open now.</p>
        </form>
      </section>
      <WhatYouSent account={account} />
      <YourData deleting={deleting} state={deletingState} account={account} leaves={leaves} />
    </>
  );
}
