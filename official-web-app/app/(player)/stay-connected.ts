// What an open page does while its player is signed in: it renews the session, and keeps a WebSocket open. Through both it learns that the
// session has ended, that another account has signed in in this browser, and that the site has a new version. Nothing else asks the server.
import { readMessage } from "../../shared/messages.ts";

/** The code with which the session program closes a WebSocket whose session has ended. */
const SESSION_ENDED = 4401;
const LONGEST = 30; // seconds between two tries
const LIMIT = 30_000; // milliseconds for the answer to a renewal; the server's own limits are shorter
/** Milliseconds between two renewals while connected. A session ends 7 days after the last one, and the server renews it once a day. */
const DAY = 24 * 60 * 60 * 1000;

type Stay = {
  /** Where the WebSocket is, when that is not `/ws` at the page's own address: only in development. */
  address: string | undefined;
  /** The mark of the account that the page was drawn for. */
  account: string;
  /** Is called once, when nobody is signed in any more, or another account. */
  leave: () => void;
  /** Is called with the site's version, each time the page has connected. */
  versionIs: (version: string) => void;
};

/** Begins, and gives what ends it. */
export function stayConnected({ address, account, leave, versionIs }: Stay): () => void {
  let over = false;
  let wait = 1;
  let next: ReturnType<typeof setTimeout> | undefined; // the next try to connect, or while connected the next renewal
  let socket: WebSocket | undefined;

  const stop = () => {
    over = true;
    clearTimeout(next);
    socket?.close();
  };
  const end = () => {
    stop();
    leave();
  };
  const tryLater = () => {
    next = setTimeout(connect, wait * 1000);
    wait = Math.min(wait * 2, LONGEST);
  };

  /** Renews the session, and leaves when it is not this page's account that is signed in. Gives whether it is; not so while nobody can say. */
  async function renew(): Promise<boolean> {
    const answer = await fetch("/session/renew", { method: "POST", signal: AbortSignal.timeout(LIMIT) }).catch(() => undefined);
    if (over) return false;
    const isOurs = answer?.status === 204 && answer.headers.get("leafpeek-account") === account;
    if (!isOurs && (answer?.status === 204 || answer?.status === 401)) end();
    return isOurs;
  }

  /** Renews the session a day from now, and so on, while this WebSocket is the one that is open. */
  function renewDaily(open: WebSocket): void {
    next = setTimeout(async () => {
      await renew();
      if (!over && socket === open) renewDaily(open);
    }, DAY);
  }

  /** Asks first whether the session is still there: a browser does not tell a page why a WebSocket was refused. */
  async function connect(): Promise<void> {
    const isOurs = await renew();
    if (over) return;
    if (!isOurs) return tryLater();
    const opened = socket = new WebSocket(address ?? `${location.origin.replace("http", "ws")}/ws`);
    opened.onopen = () => {
      wait = 1;
      renewDaily(opened);
    };
    opened.onmessage = ({ data }) => {
      const message = readMessage(data);
      if (over || !message) return;
      // The cookie can have changed between the renewal and the opening.
      if (message.account !== account) end();
      else versionIs(message.version);
    };
    opened.onclose = ({ code }) => {
      if (over) return;
      clearTimeout(next);
      socket = undefined;
      if (code === SESSION_ENDED) end();
      else tryLater();
    };
  }

  void connect();
  return stop;
}
