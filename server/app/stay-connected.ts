// What an open page does while its player is signed in (the spec's section 5, "The page's script"): it renews the session, and keeps a
// WebSocket open, through which it learns that the session has ended.

/** The code with which the session program closes a WebSocket whose session has ended. */
const SESSION_ENDED = 4401;
const LONGEST = 30; // seconds between two tries
const LIMIT = 30_000; // milliseconds for the answer to a renewal; the server's own limits are shorter

/** Begins, and gives what ends it.
 * @param address where the WebSocket is, when that is not `/ws` at the page's own address: only in development
 * @param leave is called once, when nobody is signed in any more */
export function stayConnected(address: string | undefined, leave: () => void): () => void {
  let over = false;
  let wait = 1;
  let timer: ReturnType<typeof setTimeout> | undefined;
  let socket: WebSocket | undefined;

  const stop = () => {
    over = true;
    clearTimeout(timer);
    socket?.close();
  };
  const end = () => {
    stop();
    leave();
  };
  const tryLater = () => {
    timer = setTimeout(connect, wait * 1000);
    wait = Math.min(wait * 2, LONGEST);
  };

  /** Asks first whether the session is still there: a browser does not tell a page why a WebSocket was refused. */
  async function connect(): Promise<void> {
    const status = await fetch("/session/renew", { method: "POST", signal: AbortSignal.timeout(LIMIT) }).then((answer) => answer.status, () => 0);
    if (over) return;
    if (status === 401) return end();
    if (status !== 204) return tryLater();
    socket = new WebSocket(address ?? `${location.origin.replace("http", "ws")}/ws`);
    socket.onopen = () => { wait = 1; };
    socket.onclose = ({ code }) => {
      if (over) return;
      if (code === SESSION_ENDED) end();
      else tryLater();
    };
  }

  void connect();
  return stop;
}
