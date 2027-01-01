// The strip on top of the small page: the button to share, what the reader does, its numbers, and in words what is wrong.
import type { BrowserReader, ReaderState } from "@leafpeek/web/reader";
import { otherCopyWords, SLOW } from "@leafpeek/web/reader";
import { chooseWindow, missing } from "@leafpeek/web/share";
import { useCallback, useEffect, useState, useSyncExternalStore } from "react";

const SILENT = 20_000; // milliseconds without a word from the reader, after which the page says so

/** What the strip says of the game, from the view. */
export function aboutTheGame(view: unknown): string | null {
  const { scale, status_bar: bar } = (view ?? {}) as { scale?: unknown; status_bar?: unknown };
  if (typeof bar !== "number") return "LeafPeek sees no status bar of the game. Share the game's window, and keep its bottom edge in sight.";
  if (scale === 1) {
    return "The game's interface has its normal size. From a browser only the status bar can be read then. For the map, inventory and shops it must be drawn at double size: " +
      "with UI Size Ideal at 2560 × 1440, or in any window on a Mac's Retina screen.";
  }
  return null;
}

/** What the player has to know of the files that LeafPeek keeps in this browser, or null when all is well. */
export function aboutKeeping({ keeping }: ReaderState): string | null {
  if (keeping === null) return null;
  const { state, why, lost } = keeping;
  if (state === "elsewhere" || state === "asking" || state === "unanswered") return "LeafPeek is open in another tab of this browser. Close that tab, and this one goes on by itself.";
  if (state === "newer") return "What this browser has kept is from a newer LeafPeek. Load this page anew. If you go on without it, it stays as it is, and nothing new is kept.";
  if (state === "damaged") return `This browser cannot read ${lost.length === 1 ? "1 file" : `${lost.length} files`} that LeafPeek had kept.`;
  if (state === "failing") return `What is new could not be saved: ${why} It is tried again.`;
  if (state === "full") return `There is too much to keep: ${why}`;
  return state === "off" ? `Nothing new is kept in this browser: ${why}` : null;
}

/** What is wrong now, in sentences. */
export function troubles(state: ReaderState, view: unknown, silent: number): string[] {
  const found: string[] = [];
  if (state.stage === "failed") found.push(`The reader has failed: ${state.why} Start a new one.`);
  if (silent >= SILENT) found.push(`The reader has said nothing for ${Math.round(silent / 1000)} seconds. Wait, or start a new one.`);
  const kept = state.stage === "failed" || state.stage === "ended" ? null : aboutKeeping(state);
  if (kept) found.push(kept);
  if (!state.sharing || !state.look) return found;
  if (state.look.problem) found.push(`The last picture was not read: ${state.look.problem}`);
  else {
    const game = aboutTheGame(view);
    if (game) found.push(game);
  }
  if (state.look.slow) found.push(SLOW[state.look.slow]);
  return found;
}

/** What each plugin writes on the game where there is an overlay, such as the Debugger's name of the map: the pages below show it nowhere. */
export function written(view: unknown): [plugin: string, texts: string[]][] {
  const { plugins } = (view ?? {}) as { plugins?: { title: string; shapes?: { shape: string; text?: string }[] }[] };
  return (plugins ?? []).map(({ title, shapes }): [string, string[]] => [title, (shapes ?? []).flatMap(({ text }) => (text ? [text] : []))]).filter(([, texts]) => texts.length > 0);
}

/** What the player chooses while files cannot be read, or are of a newer LeafPeek. Where something is known of the other copy, each button has beside it what it does. */
function Question({ reader, keeping, anew }: { reader: BrowserReader; keeping: NonNullable<ReaderState["keeping"]>; anew(): void }) {
  const words = keeping.state === "damaged" ? otherCopyWords(keeping) : null;
  const without = <button className="lp-button" onClick={() => reader.goOn("without the lost files")}>Go on without these files</button>;
  const nothing = <button className="lp-button" onClick={() => reader.goOn("keep nothing")}>Go on and keep nothing</button>;
  if (!words) return <p>{keeping.state === "damaged" && without}{nothing}</p>;
  return (
    <>
      {words.about.map((text) => <p key={text}>{text}</p>)}
      <p><button className="lp-button" onClick={anew}>Try again</button> {words.tryAgain}</p>
      {words.useOlder !== null && <p><button className="lp-button" onClick={() => reader.goOn("the older copy")}>Use the older copy</button> {words.useOlder}</p>}
      <p>{without} {words.goOn}</p>
      <p>{nothing} Both copies stay as they are, and nothing new is kept.</p>
    </>
  );
}

/** @param address where the reader's worker lies; the list of its parts and the texts of their licences are beside it */
export function Strip({ reader, address, anew }: { reader: BrowserReader; address: string; anew(): void }) {
  const state = useSyncExternalStore(reader.subscribe, useCallback(() => reader.current(), [reader]));
  const { view } = useSyncExternalStore(reader.connection.subscribe, useCallback(() => reader.connection.current(), [reader]));
  const [stop, setStop] = useState<(() => void) | null>(null);
  const [choosing, setChoosing] = useState(false);
  const [said, setSaid] = useState<string | null>(null);
  const [silent, setSilent] = useState(0);
  useEffect(() => {
    const timer = setInterval(() => setSilent(reader.silent()), 1000);
    return () => clearInterval(timer);
  }, [reader]);
  const lacking = missing();

  const share = async () => {
    setChoosing(true);
    setSaid(null);
    try {
      const chosen = await chooseWindow();
      setStop(() => chosen.stop);
      const error = await reader.read(chosen);
      setSaid(error === null ? "The share has ended." : `The share has ended: ${error}`);
    } catch (error) {
      setSaid(`Nothing is shared (${(error as Error).message}).`);
    }
    setStop(null);
    setChoosing(false);
  };

  const { look } = state;
  const now = state.stage === "loading" ? "Loading LeafPeek…" : state.stage === "failed" ? "Failed." : state.sharing ? "Reading." : "Ready.";
  return (
    <header className="strip">
      <p>
        <button className="lp-button" id="share" disabled={choosing || state.sharing || state.stage === "failed" || lacking.length > 0} onClick={() => void share()}>Share the game's window</button>
        <button className="lp-button" id="stop" disabled={stop === null || !state.sharing} onClick={() => stop?.()}>Stop sharing</button>
        <button className="lp-button" id="anew" onClick={anew}>End the reader and start a new one</button>
        <strong role="status">{now}</strong> {said}
      </p>
      {look && (
        <p id="numbers">
          {look.perSecond.toFixed(1)} pictures a second · {Math.round(look.took)} ms for the last · {look.width} × {look.height}{look.again && " · the window stands still"}
        </p>
      )}
      {lacking.length > 0 && <p className="trouble">LeafPeek reads the game in Chrome or Edge on a computer. This browser has no {lacking.join(" and no ")}.</p>}
      {troubles(state, view, silent).map((text) => <p className="trouble" key={text}>{text}</p>)}
      {state.stage === "loading" && (state.keeping?.state === "newer" || state.keeping?.state === "damaged") && <Question reader={reader} keeping={state.keeping} anew={anew} />}
      {state.look && (
        <details open>
          <summary>What an overlay would write on the game</summary>
          {written(view).map(([plugin, texts]) => <p key={plugin}>{plugin}: {texts.join(" · ")}</p>)}
        </details>
      )}
      <p>Made with programs and data by others: <a href={new URL("packages.json", address).href}>the list</a>, and <a href={new URL("licences.txt", address).href}>the texts of their licences</a>.</p>
    </header>
  );
}
