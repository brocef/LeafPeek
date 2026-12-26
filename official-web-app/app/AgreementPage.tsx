import { currentOf, ENTRIES, TITLES, type Which } from "../shared/agreement.ts";
import { PROBLEMS, type Problem } from "../shared/problems.ts";
import { Contact } from "./Contact.tsx";
import { Gate } from "./Gate.tsx";
import { OverlayWaits } from "./OverlayWaits.tsx";
import { Alert } from "./Problem.tsx";

const HINT = "under-16";

/** A box with its sentence, in which the title is the link to the text. Its value is the number of that text. `required`: the browser itself says which tick is missing, and the other one stays. */
function Box({ which, hint }: { which: Which; hint?: string }) {
  const { number, box } = currentOf(ENTRIES, which);
  const title = TITLES[which];
  const at = box.indexOf(title);
  return (
    <label className="site-tick">
      <input type="checkbox" name={which} value={number} required aria-describedby={hint} />
      <span>{box.slice(0, at)}<a href={`/${which}`} target="_blank" rel="noopener">{title}</a>{box.slice(at + title.length)}</span>
    </label>
  );
}

/** In the place of the player's page, until a new account has agreed (docs/design.md, "Agreeing to the terms"). It needs no script.
 * @param sent whether the account has sent something, which deleting it takes along
 * @param problem why an answer led back here */
export function AgreementPage({ account, sent, contact, problem }: { account: string; sent: boolean; contact: string | undefined; problem: Problem | undefined }) {
  const of = <input type="hidden" name="account" value={account} />;
  return (
    <Gate>
      <h1>Before you go on</h1>
      <OverlayWaits when="to agree" />
      {problem && <Alert text={PROBLEMS[problem]} />}
      <form action="/agreement" method="post">
        {of}
        <p className="lp-card-text" id={HINT}>If you are under 16, press &quot;No, delete my account&quot;.</p>
        <Box which="terms" hint={HINT} />
        <Box which="privacy" />
        <button className="lp-button">Continue</button>
      </form>
      <form action="/agreement/decline" method="post">
        {of}
        {sent && (
          <>
            <label className="site-tick"><input type="checkbox" name="all" value="yes" /><span>Delete my account and all that I sent. This cannot be undone.</span></label>
            <p className="lp-card-text">You have sent us something. If you do not want to agree and have a question about it first, write to <Contact contact={contact} /> instead.</p>
          </>
        )}
        <button className="lp-button">No, delete my account</button>
      </form>
      <form action="/sign-out" method="post">
        {of}
        <button className="lp-button">Sign out</button>
        <p className="lp-card-text">Your account number is <span className="site-number">{account}</span>.</p>
      </form>
    </Gate>
  );
}
