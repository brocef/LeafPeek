"use client";

/** Loads the page anew, without what follows the `?`. The part behind # stays, which a plain link would lose: it names the page that was
 * asked for. Without a script the link still leads to the server. */
export function Again() {
  return (
    <a href="?" onClick={(event) => {
      event.preventDefault();
      history.replaceState(null, "", location.pathname + location.hash);
      location.reload();
    }}>Try again</a>
  );
}
