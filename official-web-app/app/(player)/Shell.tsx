"use client";
// LeafPeek's interface, as the library draws it, with the player's name at the side bar's foot. Every page is here from the start, and
// going to one changes only the part of the address behind #, so it needs no server.
import { App, hashFromRoute, readLook } from "@leafpeek/web";
import look from "@leafpeek/web/look.json";
import { BrowserReader, heldElsewhere, onTaken, whenFree } from "@leafpeek/web/reader";
import { chooseWindow, missing } from "@leafpeek/web/share";
import { useEffect, useState, useSyncExternalStore } from "react";
import { followNews } from "./follow-news.ts";
import { markIsThere, setMark } from "./mark-of-data.ts";
import { pageAt, PROFILE } from "./pages.ts";
import { Profile, type Account } from "./Profile.tsx";
import { LeaveCard, ShareCard } from "./ShareCard.tsx";
import { ShareStrip } from "./ShareStrip.tsx";
import { sideBarSays } from "./sharing-words.ts";
import { Sharing } from "./sharing.ts";
import { sendForm, signingOut } from "./signing-out.ts";

const LOOK = readLook(look);
const NEW_VERSION = [{ text: "A new version of LeafPeek is ready. Reload when it suits you.", tone: "info" }] as const;

function onHashChange(changed: () => void): () => void {
  addEventListener("hashchange", changed);
  return () => removeEventListener("hashchange", changed);
}

/** Straight on the page and not through React, which could draw a moment too late. */
const cover = (is: boolean) => { document.body.style.visibility = is ? "hidden" : ""; };

type ShellProps = Account & {
  /** The player's part of the browser's storage (shared/part.ts). */
  part: string;
  /** Whether the browser was sent here because a sign-out failed. */
  signOutFailed: boolean;
  /** The app's version that this page is of (shared/version.ts). */
  version: string;
  /** The version of the reader's files that the site gives out, or null when it has none. */
  reader: string | null;
};

export function Shell({ name, signedInWith, account, part, signOutFailed, version, reader }: ShellProps) {
  const hash = useSyncExternalStore(onHashChange, () => location.hash, () => null); // null on the server, which never learns it
  const page = hash === null ? null : pageAt(hash);
  const [sites, setSites] = useState(version); // the site's version, as the last news named it
  const [failed, setFailed] = useState(signOutFailed);
  const [sharing] = useState(() => new Sharing({
    version: reader, part, mark: { isThere: markIsThere, set: setMark }, tabs: { heldElsewhere, whenFree, onTaken }, make: (address, options) => new BrowserReader(address, options), choose: chooseWindow, missing,
  }));
  const [signOut] = useState(() => signingOut(() => sharing.leave(), (to) => sendForm(to, account)));
  const state = useSyncExternalStore(sharing.subscribe, sharing.current, sharing.current);
  const { stage, leaving } = state;

  useEffect(() => sharing.watch(), [sharing]);
  // The sign-in page leads on to `/` when somebody is signed in, so the page of another account is reached that way too.
  useEffect(() => followNews({ account, leave: () => void sharing.leave().then(() => location.replace("/sign-in")), versionIs: setSites, cover }), [account, sharing]);
  // The page can be covered, as another account's. It draws nothing of the game any more, and what it asks must be seen.
  const asks = leaving?.asks ?? false;
  useEffect(() => { if (asks) cover(false); }, [asks]);
  // The sentence about a sign-out that failed is said once: not again after a reload, nor after another page was shown.
  useEffect(() => { if (location.search) history.replaceState(null, "", location.pathname + location.hash); }, []);
  const elsewhere = page !== null && page !== "profile";
  useEffect(() => { if (elsewhere) setFailed(false); }, [elsewhere]);

  const foot = (
    <>
      <div>Signed in as</div>
      <a href={PROFILE} className="site-player" aria-current={page === "profile" ? "page" : undefined}>{name}</a>
    </>
  );
  return (
    <App connection={sharing.connection} look={LOOK} route={page === "profile" ? null : page} go={(route) => { location.hash = hashFromRoute(route); }} foot={foot}
      notices={sites === version ? undefined : NEW_VERSION} says={sideBarSays(state)} howToShare={<ShareCard sharing={sharing} state={state} />}
      top={leaving ? <LeaveCard sharing={sharing} leaving={leaving} /> : stage === "reading" || stage === "ended" ? <ShareStrip sharing={sharing} state={state} /> : undefined}>
      {page === "profile" && <Profile name={name} signedInWith={signedInWith} account={account} failed={failed} endsReading={leaving !== null || (stage !== "before" && stage !== "loading")} signOut={signOut} />}
    </App>
  );
}
