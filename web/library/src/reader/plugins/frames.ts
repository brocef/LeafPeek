// The page's side of the plugins that run shut in: it makes a hidden frame for each and removes it when the reader says so (docs/browser-reader.md, "How a plugin is shut in").
//
// What shuts a plugin in is the browser, by two things that stand here and in the frame's file. `sandbox` without `allow-same-origin` gives the frame an origin that equals no other, so it has none of the site's sign-in,
// storage or files. The policy of plugin-frame.html lets it load nothing and connect to nothing. The frame's workers have both from it. Everything else, such as the names that the kit takes away, is only a precaution.
import { type Handed, bytesOf } from "./handed.js";

/** What the page has to do with a frame's document. */
export type Around = Pick<Window, "addEventListener" | "removeEventListener"> & { document: Document };

export class Frames {
  readonly #address: string;
  readonly #page: Around;
  readonly #frames = new Map<number, { frame: HTMLIFrameElement; forget: () => void }>();

  /** @param address that of plugin-frame.html */
  constructor(address: string, page: Around = window) {
    [this.#address, this.#page] = [address, page];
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
      // "*", since such an origin has no name. Nobody else gets it: the site's policy lets this frame show no other address
      source.postMessage(handed, { targetOrigin: "*", transfer: [port, ...bytesOf(handed.plugin)] });
    };
    const forget = (): void => this.#page.removeEventListener("message", hear);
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
