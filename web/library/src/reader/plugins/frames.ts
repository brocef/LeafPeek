// The page's side of the plugins that run shut in: it makes a hidden frame for each and removes it when the reader says so (docs/browser-reader.md, "How a plugin is shut in").
//
// What shuts a plugin in is the browser, by two things that stand here and in the frame's file. `sandbox` without `allow-same-origin` gives the frame an origin that equals no other, so it has none of the site's sign-in,
// storage or files. The policy of plugin-frame.html lets it load nothing and connect to nothing. The frame's workers have both from it. Everything else, such as the names that the kit takes away, is only a precaution.
import { type Handed, bytesOf } from "./handed.js";

/** What the page has to do with a frame's document. */
export type Around = Pick<Window, "addEventListener" | "removeEventListener"> & { document: Document };

/** What the page can say of a frame. `loaded`: the browser is done with it, which it also says of one that it refuses. `ready`: its script runs. */
export type OfFrame = "loaded" | "ready";

export class Frames {
  readonly #address: string;
  readonly #tells: (id: number, is: OfFrame) => void;
  readonly #page: Around;
  readonly #frames = new Map<number, { frame: HTMLIFrameElement; forget: () => void }>();

  /** @param address that of plugin-frame.html
   * @param tells is told each of the two once for a frame, and nothing after `ready` */
  constructor(address: string, tells: (id: number, is: OfFrame) => void = () => undefined, page: Around = window) {
    [this.#address, this.#tells, this.#page] = [address, tells, page];
  }

  /** Makes a frame, and hands it all once it has said "ready". That is the one word that the page takes from it, once, and only from this frame's own window: another frame can say it too. */
  start(id: number, handed: Handed, port: MessagePort): void {
    this.end(id);
    const frame = this.#page.document.createElement("iframe");
    frame.setAttribute("sandbox", "allow-scripts"); // before the address: it counts for what is loaded after it
    frame.hidden = true;
    frame.src = this.#address;
    const hear = ({ source, data }: MessageEvent): void => {
      if (source === null || source !== frame.contentWindow || data !== "ready") return;
      forget();
      this.#tells(id, "ready");
      // "*", since such an origin has no name. Nobody else gets it: the site's policy lets this frame show no other address
      source.postMessage(handed, { targetOrigin: "*", transfer: [port, ...bytesOf(handed.plugin)] });
    };
    // Whether it runs or was refused: `load` says no more than that the browser is done with it. Firefox says `error` in its place when the page's policy refuses it. It says neither, as WebKit does, when the connection breaks
    const loaded = (): void => { leaves(); this.#tells(id, "loaded"); };
    const leaves = (): void => { for (const kind of ["load", "error"]) frame.removeEventListener(kind, loaded); };
    for (const kind of ["load", "error"]) frame.addEventListener(kind, loaded);
    const forget = (): void => { leaves(); this.#page.removeEventListener("message", hear); };
    this.#page.addEventListener("message", hear);
    this.#frames.set(id, { frame, forget });
    this.#page.document.body.append(frame);
  }

  /** Removes a frame, with the workers in it. */
  end(id: number): void {
    const its = this.#frames.get(id);
    this.#frames.delete(id);
    its?.forget();
    its?.frame.remove();
  }

  endAll(): void {
    for (const id of [...this.#frames.keys()]) this.end(id);
  }
}
