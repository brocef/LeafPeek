import { NAME_RULE } from "../../shared/names.ts";

/** The form for signing in with a name alone. Only the page of local development draws it.
 * @param wrong whether the name that was typed last is none */
export function ByName({ wrong }: { wrong: boolean }) {
  return (
    <form action="/sign-in/name" method="post">
      <p>Only for local use, on your own computer. There is no password: whoever can open this page can sign in with any name.</p>
      {wrong && <p role="alert">{NAME_RULE}</p>}
      <label>Name <input name="name" required autoComplete="off" autoCapitalize="none" spellCheck={false} /></label>
      <button className="lp-button">Sign in with this name</button>
      <p>The same name is the same account each time. A new name makes a new one.</p>
    </form>
  );
}
