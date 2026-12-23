// Stand-ins for what the browser gives a share. No test opens the real chooser: on a Mac the system would ask the owner a question each time.
import { vi } from "vitest";

export class FakeTrack extends EventTarget {
  readyState: "live" | "ended" = "live";
  settings: Record<string, unknown> = { displaySurface: "window" };
  readonly stop = vi.fn(() => {
    this.readyState = "ended"; // and no event, as in a browser
  });

  getSettings() {
    return this.settings;
  }

  /** The browser ends the share: "Stop sharing", or the window was closed. */
  endedByBrowser() {
    this.readyState = "ended";
    this.dispatchEvent(new Event("ended"));
  }
}

/** A browser that can share. `chooser` answers with `track`; change what is returned for another answer. */
export function fakeBrowser() {
  const track = new FakeTrack();
  const other = new FakeTrack(); // a second track, to see that every one is stopped
  const stream = { getVideoTracks: () => [track], getTracks: () => [track, other] };
  const order: string[] = [];
  const chooser = vi.fn(async (_wishes: Record<string, unknown>): Promise<unknown> => stream);
  const pictures = new ReadableStream();
  const processor = vi.fn(function (init: { track: FakeTrack }) {
    if (init.track.readyState === "ended") throw new TypeError("Input track cannot be ended"); // Chrome's own words
    return { readable: pictures };
  });
  class CaptureController {
    behaviour = "";
    setFocusBehavior(behaviour: string) {
      this.behaviour = behaviour;
      order.push("focus");
    }
  }
  vi.stubGlobal("navigator", {
    mediaDevices: { getDisplayMedia: (wishes: Record<string, unknown>) => (order.push("chooser"), chooser(wishes)) },
    platform: "Win32",
    userAgent: "Mozilla/5.0 (a browser)",
    userAgentData: { brands: [{ brand: "Not?A_Brand", version: "24" }, { brand: "Chromium", version: "159" }, { brand: "Google Chrome", version: "159" }] },
  });
  vi.stubGlobal("MediaStreamTrackProcessor", processor);
  vi.stubGlobal("CaptureController", CaptureController);
  return { track, other, stream, chooser, pictures, processor, order };
}
