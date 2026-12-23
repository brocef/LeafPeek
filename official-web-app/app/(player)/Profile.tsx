import { Problem } from "../Problem.tsx";
import { SIGNING_OUT_ENDS_IT } from "./sharing-words.ts";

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
 * @param losesReading whether the page holds something of the game, which goes with it */
export function Profile({ name, signedInWith, account, failed, losesReading }: Account & { failed: boolean; losesReading: boolean }) {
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
        {losesReading && <p className="site-promise">{SIGNING_OUT_ENDS_IT}</p>}
        <form action="/sign-out" method="post">
          <AccountField account={account} />
          <button className="lp-button">Sign out</button>
          <p className="lp-card-text">This ends your sign-in in this browser.</p>
        </form>
        <form action="/sign-out/everywhere" method="post">
          <AccountField account={account} />
          <button className="lp-button">Sign out everywhere</button>
          <p className="lp-card-text">This ends every sign-in of this account that is open now.</p>
        </form>
      </section>
    </>
  );
}
