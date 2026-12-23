import type { Sharing } from "./sharing.ts";
import { ABOUT_THE_LOG, SAVE_THE_LOG } from "./sharing-words.ts";

/** Hands the log to the browser as a file to save. Nothing is asked of the site for it. */
function save(sharing: Sharing): void {
  const log = sharing.log();
  if (!log) return;
  const address = URL.createObjectURL(new Blob([log.text], { type: "text/plain" }));
  Object.assign(document.createElement("a"), { href: address, download: log.name }).click();
  URL.revokeObjectURL(address);
}

export const SaveLog = ({ sharing }: { sharing: Sharing }) => (
  <div className="site-buttons">
    <button type="button" className="lp-button" onClick={() => save(sharing)}>{SAVE_THE_LOG}</button>
    <span className="lp-note">{ABOUT_THE_LOG}</span>
  </div>
);
