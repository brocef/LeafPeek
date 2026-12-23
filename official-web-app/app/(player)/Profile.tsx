import { Problem } from "../Problem.tsx";

/** What the profile shows of an account. */
export type Account = {
  name: string;
  /** How the player signs in to it, in words. They come from the server, so that no file of a site's script mentions signing in with a name alone. */
  signedInWith: string;
};

/** @param failed whether a sign-out has just failed */
export function Profile({ name, signedInWith, failed }: Account & { failed: boolean }) {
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
        <form action="/sign-out" method="post">
          <button className="lp-button">Sign out</button>
          <p className="lp-card-text">This ends your sign-in in this browser.</p>
        </form>
        <form action="/sign-out/everywhere" method="post">
          <button className="lp-button">Sign out everywhere</button>
          <p className="lp-card-text">This ends every sign-in of this account that is open now.</p>
        </form>
      </section>
    </>
  );
}
