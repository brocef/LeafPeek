"use client";
// LeafPeek's interface, as the library draws it, with the player's name at the side bar's foot. Every page is here from the start, and
// going to one changes only the part of the address behind #, so it needs no server.
import { App, hashFromRoute, readLook } from "@leafpeek/web";
import look from "@leafpeek/web/look.json";
import { useEffect, useState, useSyncExternalStore } from "react";
import { notShared } from "./not-shared.ts";
import { pageAt, PROFILE } from "./pages.ts";
import { Profile, type Account } from "./Profile.tsx";
import { stayConnected } from "./stay-connected.ts";

const LOOK = readLook(look);

function onHashChange(changed: () => void): () => void {
  addEventListener("hashchange", changed);
  return () => removeEventListener("hashchange", changed);
}

type ShellProps = Account & {
  /** Whether the browser was sent here because a sign-out failed. */
  signOutFailed: boolean;
  /** Where the WebSocket is, when that is not `/ws` at the page's own address: only in development. */
  address: string | undefined;
};

export function Shell({ name, signedInWith, signOutFailed, address }: ShellProps) {
  const hash = useSyncExternalStore(onHashChange, () => location.hash, () => null); // null on the server, which never learns it
  const page = hash === null ? null : pageAt(hash);
  const [failed, setFailed] = useState(signOutFailed);

  useEffect(() => stayConnected(address, () => location.replace("/sign-in")), [address]);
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
    <App connection={notShared} look={LOOK} route={page === "profile" ? null : page} go={(route) => { location.hash = hashFromRoute(route); }} foot={foot}
      howToShare={<p className="lp-card-text">Sharing your game here is not possible yet.</p>}>
      {page === "profile" && <Profile name={name} signedInWith={signedInWith} failed={failed} />}
    </App>
  );
}
