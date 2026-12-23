// What an open page does while its player is signed in: it renews the session, and asks for the news (shared/news.ts). So it learns that the session has
// ended, that another account has signed in in this browser, and that the site has a new version. It asks only when there is a reason.
import { readNews } from "../../shared/news.ts";
import { tellTabs } from "../tabs.ts";

// In milliseconds.
const SECOND = 1000;
const EVERY = 5 * 60 * SECOND; // from an answer to the next question
const LIMIT = 10 * SECOND; // for an answer
const LONGEST = 60 * SECOND; // between two questions while there is no answer
/** Without a question for this long, a page has stood still. Browsers slow a hidden page's clock, so up to 6 minutes pass between two in one that did not. */
const STOOD_STILL = 2 * EVERY;
/** Between two questions for a renewal. Whether one is due, the server decides (shared/sign-in.ts). */
const DAY = 24 * 60 * 60 * SECOND;

type Follow = {
  /** The mark of the account that the page was drawn for. */
  account: string;
  /** Is called once, when nobody is signed in any more, or another account. */
  leave: () => void;
  /** Is called with the site's version, after each good answer. */
  versionIs: (version: string) => void;
  /** Hides the page, or shows it again. */
  cover: (is: boolean) => void;
};

/** Begins, and gives what ends it. */
export function followNews({ account, leave, versionIs, cover }: Follow): () => void {
  let question: AbortController | undefined; // the one that is under way, or the last
  let next: ReturnType<typeof setTimeout> | undefined; // the next question, or the end of this one's time
  let wait = SECOND;
  let askedAt = Date.now(); // when the last question that has ended was asked, with an answer or without. The server has just drawn the page
  let renewedAt = -Infinity;
  let coveredAt = -Infinity;

  /** Asks now. A question that is under way is given up for it: its answer may be from before the computer slept. */
  async function ask(): Promise<void> {
    clearTimeout(next);
    question?.abort();
    const ours = question = new AbortController();
    next = setTimeout(() => ours.abort(), LIMIT);
    const now = Date.now();
    const renews = now - renewedAt >= DAY;
    const answer = await fetch(renews ? "/session/renew" : "/news", { method: "POST", signal: ours.signal }).catch(() => undefined);
    if (question !== ours) return;
    clearTimeout(next);
    askedAt = now; // and not the time of its end: it can have waited with the page for hours
    const news = answer && readNews(answer);
    if (news && news.account !== account) {
      stop();
      return leave(); // a page that is covered stays so
    }
    // After a sleep the network is often not there yet: a question that failed at once does not show the page.
    if (news || Date.now() - coveredAt >= LIMIT) cover(false);
    if (news) {
      if (renews) renewedAt = Date.now();
      wait = SECOND;
      next = setTimeout(ask, EVERY);
      versionIs(news.version);
    } else {
      next = setTimeout(ask, wait);
      wait = Math.min(wait * 2, LONGEST);
    }
  }

  const listening = new AbortController();
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState !== "visible") return;
    // It stood still: the browser had frozen the tab, or the computer slept. By now this browser can be another account's.
    if (Date.now() - askedAt > STOOD_STILL) {
      coveredAt = Date.now();
      cover(true);
    }
    void ask();
  }, listening);
  addEventListener("online", () => void ask(), listening);
  const leaveTabs = tellTabs(account, () => void ask());

  function stop(): void {
    listening.abort();
    leaveTabs();
    clearTimeout(next);
    question?.abort();
    question = undefined;
  }

  void ask();
  return stop;
}
