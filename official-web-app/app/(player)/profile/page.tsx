import { signedIn } from "../../player.ts";
import { Away, Problem } from "../../Problem.tsx";

const WAYS = { discord: "Discord", name: "A name, for local use" };

export default async function Profile({ searchParams }: { searchParams: Promise<{ problem?: string | string[] }> }) {
  const player = await signedIn();
  const problem = (await searchParams).problem === "still_signed_in" ? "still_signed_in" : undefined;
  if (player === "away") return <Away problem={problem} />;
  return (
    <>
      <header className="lp-page-head"><h1>Profile</h1></header>
      {problem && <Problem problem={problem} />}
      <section className="lp-card site-profile" aria-label="Account">
        <h2 className="lp-card-title">Account</h2>
        <dl className="lp-pairs">
          <div className="lp-pair"><dt>Name</dt><dd>{player.name}</dd></div>
          <div className="lp-pair"><dt>Signed in with</dt><dd>{WAYS[player.by]}</dd></div>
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
