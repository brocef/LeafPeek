import { type FormEvent, useRef } from "react";
import { Problem } from "../Problem.tsx";
import { DATA_STAY, SIGNING_OUT_ENDS_IT } from "./sharing-words.ts";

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
 * @param leave ends it, and is settled when all is saved */
export function Profile({ name, signedInWith, account, failed, endsReading, leave }: Account & { failed: boolean; endsReading: boolean; leave: () => Promise<void> }) {
  const form = useRef<HTMLFormElement>(null);
  /** The form is sent once LeafPeek has saved. Without LeafPeek, or without a script, it is sent as any other. */
  const afterSaving = (event: FormEvent<HTMLFormElement>) => {
    if (!endsReading) return;
    event.preventDefault();
    // One form is sent, however often a button was pressed: the browser would break off the first of two. "Everywhere" holds, whatever is pressed after it.
    const waits = form.current !== null;
    if (!form.current?.action.endsWith("/everywhere")) form.current = event.currentTarget;
    if (waits) return;
    void leave().then(() => {
      form.current!.submit();
      form.current = null; // the player can stop the browser on its way, and press again
    });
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
        </dl>
      </section>
      <section className="lp-card site-profile" aria-label="Signing out">
        <h2 className="lp-card-title">Signing out</h2>
        <p className="site-promise">{endsReading && `${SIGNING_OUT_ENDS_IT} `}{DATA_STAY}</p>
        <form action="/sign-out" method="post" onSubmit={afterSaving}>
          <AccountField account={account} />
          <button className="lp-button">Sign out</button>
          <p className="lp-card-text">This ends your sign-in in this browser.</p>
        </form>
        <form action="/sign-out/everywhere" method="post" onSubmit={afterSaving}>
          <AccountField account={account} />
          <button className="lp-button">Sign out everywhere</button>
          <p className="lp-card-text">This ends every sign-in of this account that is open now.</p>
        </form>
      </section>
    </>
  );
}
