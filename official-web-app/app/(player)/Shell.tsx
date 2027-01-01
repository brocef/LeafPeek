"use client";
// LeafPeek's interface, as the library draws it, with the player's name at the side bar's foot. Every page is here from the start, and
// going to one changes only the part of the address behind #, so it needs no server.
import { App, hashFromRoute, readLook } from "@leafpeek/web";
import look from "@leafpeek/web/look.json";
import { OverlayLink } from "@leafpeek/web/overlay";
import { BrowserReader, heldElsewhere, keptParts, onTaken, whenFree } from "@leafpeek/web/reader";
import { chooseWindow, missing } from "@leafpeek/web/share";
import { useEffect, useState, useSyncExternalStore } from "react";
import { PLUGIN } from "../../shared/party.ts";
import { codes } from "../overlay-code.ts";
import { tellTabs } from "../tabs.ts";
import { deletePart } from "./delete-part.ts";
import { Deleting, isUnderWay } from "./deleting.ts";
import { FeedbackPage } from "./Feedback.tsx";
import { TO_IT } from "./feedback-words.ts";
import { followNews } from "./follow-news.ts";
import { markIsThere, setMark } from "./mark-of-data.ts";
import { Overlay } from "./overlay.ts";
import { forgetKey, keepKey, keptKey, onKeyChanged } from "./overlay-key.ts";
import { stripSays, TO_THE_OVERLAY } from "./overlay-words.ts";
import { OverlayPage } from "./OverlayPage.tsx";
import { FEEDBACK, OVERLAY, pageAt, PROFILE } from "./pages.ts";
import { hasParty, PartyCard, PartyStrip } from "./Party.tsx";
import { PartySharing } from "./party.ts";
import { tellTaken } from "./picture-sound.ts";
import { Profile, type Account } from "./Profile.tsx";
import { ReportPicture } from "./report-picture.ts";
import { LeaveCard, ShareCard } from "./ShareCard.tsx";
import { Feedback } from "./send-feedback.ts";
import { ShareStrip } from "./ShareStrip.tsx";
import { sideBarSays } from "./sharing-words.ts";
import { mustBeSeen, Sharing } from "./sharing.ts";
import { leaving as leavingFor, sendTo } from "./signing-out.ts";
import { Doing } from "./YourData.tsx";

const LOOK = readLook(look);
const NEW_VERSION = [{ text: "A new version of LeafPeek is ready. Reload when it suits you.", tone: "info" }] as const;

function onHashChange(changed: () => void): () => void {
  addEventListener("hashchange", changed);
  return () => removeEventListener("hashchange", changed);
}

/** The one plugin whose page is of use without a game, by the name that LeafPeek gives it. */
const PRICES = hashFromRoute({ page: "plugin", name: "market_analyzer" });

/** Straight on the page and not through React, which could draw a moment too late. */
const cover = (is: boolean) => { document.body.style.visibility = is ? "hidden" : ""; };

type ShellProps = Account & {
  /** The player's part of the browser's storage (shared/part.ts). */
  part: string;
  /** Whether the browser was sent here because a sign-out failed. */
  signOutFailed: boolean;
  /** Whether this is the official site, and no copy. */
  official: boolean;
  /** The app's version that this page is of (shared/version.ts). */
  version: string;
  /** The version of the reader's files that the site gives out, or null when it has none. */
  reader: string | null;
  /** LeafPeek's version in it, for the logo. */
  leafpeek: string | null;
  /** In how many seconds the player's party is over; null for none, or when the database did not say. */
  partyEndsIn: number | null;
};

export function Shell({ name, signedInWith, account, part, signOutFailed, official, version, reader, leafpeek, partyEndsIn }: ShellProps) {
  const hash = useSyncExternalStore(onHashChange, () => location.hash, () => null); // null on the server, which never learns it
  const page = hash === null ? null : pageAt(hash);
  const [sites, setSites] = useState(version); // the site's version, as the last news named it
  const [failed, setFailed] = useState(signOutFailed);
  const [sharing] = useState(() => new Sharing({
    version: reader, part, mark: { isThere: markIsThere, set: setMark }, tabs: { heldElsewhere, whenFree, onTaken }, make: (address, options) => new BrowserReader(address, options), choose: chooseWindow, missing,
  }));
  const [overlay] = useState(() => new Overlay({ sharing, codes, key: { kept: keptKey, keep: keepKey, forget: forgetKey, onChanged: onKeyChanged }, make: (options) => new OverlayLink(options) }));
  const overlayNow = useSyncExternalStore(overlay.subscribe, overlay.current, overlay.current);
  const [party] = useState(() => new PartySharing({ sharing, account, endsIn: partyEndsIn }));
  const partyNow = useSyncExternalStore(party.subscribe, party.current, party.current);
  const [feedback] = useState(() => new Feedback(account, new ReportPicture({ sharing: sharing.isShared, takePicture: sharing.picture, tellTaken })));
  const feedbackState = useSyncExternalStore(feedback.subscribe, feedback.current, feedback.current);
  const [goTo] = useState(() => leavingFor(() => sharing.leave(), (to) => sendTo(to, account)));
  const [deleting] = useState(() => new Deleting({
    ask: async (signal) => (await fetch("/delete-account", { method: "POST", body: new URLSearchParams({ account }), signal })).status,
    tellTabs: () => tellTabs(null, () => undefined)(), hearTabs: (differs) => tellTabs(account, differs),
    drop: () => sharing.drop(), deleteHere: (waits) => deletePart(part, waits), bytesHere: async () => (await keptParts()).find((kept) => kept.part === part)?.bytes ?? null, goTo,
  }));
  const deletingState = useSyncExternalStore(deleting.subscribe, deleting.current, deleting.current);
  const deletes = isUnderWay(deletingState);
  const state = useSyncExternalStore(sharing.subscribe, sharing.current, sharing.current);
  const { stage, leaving } = state;

  useEffect(() => sharing.watch(), [sharing]);
  useEffect(() => overlay.watch(), [overlay]);
  useEffect(() => party.watch(), [party]);
  // The sign-in page leads on to `/` when somebody is signed in, so the page of another account is reached that way too.
  // While an account is being deleted nobody follows them: the news that nobody is signed in would send the page away in the middle.
  useEffect(() => (deletes ? undefined : followNews({ account, leave: () => deleting.leave(), versionIs: setSites, cover: (is) => { if (is) feedback.drop(); cover(is); }, asks: () => mustBeSeen(sharing.current()) })), [account, deleting, deletes, feedback, sharing]);
  // The page can be covered, as another account's.
  const asks = mustBeSeen(state);
  useEffect(() => { if (asks) cover(false); }, [asks]);
  // The sentence about a sign-out that failed is said once: not again after a reload, nor after another page was shown.
  useEffect(() => { if (location.search) history.replaceState(null, "", location.pathname + location.hash); }, []);
  const writes = page === "feedback";
  useEffect(() => {
    const source = () => ({ official, site: version, reader, browser: navigator.userAgent, ...sharing.forFeedback() });
    if (writes) feedback.open(source(), source);
  }, [writes, feedback, sharing, official, version, reader]);
  // A picture that was not sent does not outlive the page on which it was taken.
  const leaves = !writes || deletes || (leaving !== null && !state.handsOver);
  useEffect(() => { if (leaves) feedback.drop(); }, [leaves, feedback]);
  const elsewhere = page !== null && page !== "profile";
  useEffect(() => {
    if (!elsewhere) return;
    setFailed(false);
    if (!deletes) deleting.keep(); // a question that is left without an answer
  }, [elsewhere, deleting, deletes]);

  const foot = (
    <>
      <div>Signed in as</div>
      <a href={PROFILE} className="site-player" aria-current={page === "profile" ? "page" : undefined}>{name}</a>
      <a href={FEEDBACK} className="site-foot-link" aria-current={writes ? "page" : undefined}>{TO_IT}</a>
      <a href={OVERLAY} className="site-foot-link" aria-current={page === "overlay" ? "page" : undefined}>{TO_THE_OVERLAY}</a>
    </>
  );
  const reads = stage === "reading" || stage === "ended";
  const stop = () => { void party.leave(); sharing.stop(); }; // each "Stop sharing" of ours leaves the party. The browser's own button only ends the share
  const lookUp = () => { sharing.lookUp(); location.hash = PRICES; };
  const top = deletes && elsewhere ? <section className="site-strip" aria-label="Deleting"><Doing deleting={deleting} state={deletingState} account={account} /></section>
    : leaving ? <LeaveCard sharing={sharing} leaving={leaving} handsOver={state.handsOver} startsShare={state.startsShare} /> : reads || (!deletes && hasParty(partyNow)) ? (
      <div className="site-strips">
        {reads && <ShareStrip sharing={sharing} state={state} overlay={page === "overlay" || stage !== "reading" ? null : stripSays(overlayNow)} stop={stop} />}
        {!deletes && hasParty(partyNow) && <PartyStrip sharing={party} state={partyNow} />}
        {stage === "reading" && page !== null && typeof page === "object" && page.page === "plugin" && page.name === PLUGIN && <PartyCard sharing={party} state={partyNow} />}
      </div>
    ) : undefined;
  return (
    <App connection={sharing.connection} look={LOOK} route={typeof page === "string" ? null : page} go={(route) => { location.hash = hashFromRoute(route); }} foot={foot} version={leafpeek}
      notices={sites === version ? undefined : NEW_VERSION} says={sideBarSays(state)} howToShare={deletes ? undefined : <ShareCard sharing={sharing} state={state} stop={stop} lookUp={lookUp} />}
      top={top} overlayTooOldForFiles={overlayNow.link?.leavesOutFiles}>
      {writes && <FeedbackPage feedback={feedback} state={feedbackState} part={part} />}
      {page === "overlay" && <OverlayPage overlay={overlay} now={overlayNow} sharing={state} official={official} />}
      {page === "profile" && <Profile name={name} signedInWith={signedInWith} account={account} failed={failed} endsReading={state.looks === null && (leaving !== null || (stage !== "before" && stage !== "loading"))} signOut={(to) => deleting.signOut(to)}
        deleting={deleting} deletingState={deletingState} leaves={leaving !== null} />}
    </App>
  );
}
