// The page's half of the share kit, with stand-ins for the browser's functions.
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { chooseWindow, missing } from "../../src/share/share.js";
import { fakeBrowser } from "./stand-ins.js";

let browser: ReturnType<typeof fakeBrowser>;
beforeEach(() => {
  browser = fakeBrowser();
});
afterEach(() => {
  vi.unstubAllGlobals();
});

describe("choosing a window", () => {
  it("asks for a window, no sound, at most 8192 x 8192 and 10 pictures a second, with the page in front", async () => {
    const choosing = chooseWindow();
    expect(browser.order).toEqual(["focus", "chooser"]); // before it returns, or the player's press would no longer count
    const share = await choosing;
    expect(browser.chooser).toHaveBeenCalledTimes(1);
    expect(browser.chooser.mock.calls[0][0]).toEqual({
      video: { displaySurface: "window", frameRate: 10, width: { max: 8192 }, height: { max: 8192 } },
      audio: false,
      controller: expect.objectContaining({ behaviour: "no-focus-change" }),
    });
    expect(browser.processor.mock.calls).toEqual([[{ track: browser.track }]]);
    expect(share.pictures).toBe(browser.pictures);
  });

  it("shares without the wish about the front where the browser does not know it", async () => {
    vi.stubGlobal("CaptureController", undefined);
    await chooseWindow();
    vi.stubGlobal("CaptureController", class {
      setFocusBehavior() {
        throw new TypeError("no such word");
      }
    });
    await chooseWindow();
    expect(browser.chooser.mock.calls.map(([wishes]) => Object.keys(wishes))).toEqual([["video", "audio"], ["video", "audio"]]);
  });

  it("passes on the browser's refusal as it is", async () => {
    const refusal = new DOMException("Permission denied", "NotAllowedError");
    browser.chooser.mockRejectedValue(refusal);
    await expect(chooseWindow()).rejects.toBe(refusal);
  });

  it("ends the share when its pictures cannot be had", async () => {
    browser.processor.mockImplementation(() => {
      throw new TypeError("no pictures");
    });
    await expect(chooseWindow()).rejects.toThrow("no pictures");
    expect(browser.track.stop).toHaveBeenCalled();
    expect(browser.other.stop).toHaveBeenCalled();
  });
});

describe("what the browser lacks", () => {
  it("is nothing in a browser that can share, and asks the player nothing", () => {
    expect(missing()).toEqual([]);
    expect(browser.chooser).not.toHaveBeenCalled();
  });

  it.each([
    ["no getDisplayMedia", () => vi.stubGlobal("navigator", { mediaDevices: {} }), ["getDisplayMedia"]],
    ["no mediaDevices, as over plain http", () => vi.stubGlobal("navigator", {}), ["getDisplayMedia"]],
    ["no MediaStreamTrackProcessor", () => vi.stubGlobal("MediaStreamTrackProcessor", undefined), ["MediaStreamTrackProcessor"]],
    ["neither", () => {
      vi.stubGlobal("navigator", {});
      vi.stubGlobal("MediaStreamTrackProcessor", undefined);
    }, ["getDisplayMedia", "MediaStreamTrackProcessor"]],
  ])("is named: %s", async (_, take, names) => {
    take();
    expect(missing()).toEqual(names);
    await expect(chooseWindow()).rejects.toThrow(names.join(" and no "));
    expect(browser.chooser).not.toHaveBeenCalled();
  });
});

describe("the end of a share", () => {
  const stopped = () => browser.track.stop.mock.calls.length > 0 && browser.other.stop.mock.calls.length > 0;

  it("is the page's after stop(), which the browser does not tell", async () => {
    const share = await chooseWindow();
    expect(stopped()).toBe(false);
    share.stop();
    share.stop();
    browser.track.endedByBrowser();
    await expect(share.ended).resolves.toBe("page");
    expect(stopped()).toBe(true);
  });

  it("is the browser's after its event, also for who asks later", async () => {
    const share = await chooseWindow();
    browser.track.endedByBrowser();
    share.stop();
    await expect(share.ended).resolves.toBe("browser");
    await expect(share.ended).resolves.toBe("browser");
    expect(stopped()).toBe(true);
  });

  it("is told for a share that had ended before it was given", async () => {
    browser.track.readyState = "ended";
    const share = await chooseWindow();
    await expect(share.ended).resolves.toBe("browser");
    expect(stopped()).toBe(true);
  });

  it("is not told while the share goes on", async () => {
    const share = await chooseWindow();
    await expect(Promise.race([share.ended, Promise.resolve("goes on")])).resolves.toBe("goes on");
  });
});

describe("what the browser says of a share", () => {
  it.each([
    ["window", "window"], ["monitor", "monitor"], ["browser", "browser"], [undefined, "unknown"], ["application", "unknown"],
  ])("the surface %s is %s", async (said, surface) => {
    browser.track.settings = { displaySurface: said };
    expect((await chooseWindow()).source()).toEqual({ surface, scale: null });
  });

  it("the scale is asked for anew each time, since the window can go to another screen", async () => {
    browser.track.settings = { displaySurface: "window", screenPixelRatio: 1 };
    const share = await chooseWindow();
    expect(share.source().scale).toBe(1);
    browser.track.settings = { displaySurface: "window", screenPixelRatio: 2 };
    expect(share.source().scale).toBe(2);
    browser.track.settings = { displaySurface: "window", screenPixelRatio: 0 };
    expect(share.source().scale).toBeNull();
    expect(browser.chooser).toHaveBeenCalledTimes(1);
  });

  it("names the browser and its system as leafpeek/engine/inputs.py reads them", async () => {
    expect((await chooseWindow()).browser).toBe("Google Chrome 159 on Win32");
    vi.stubGlobal("navigator", { ...navigator, platform: "MacIntel", userAgentData: undefined });
    expect((await chooseWindow()).browser).toBe("Mozilla/5.0 (a browser) on MacIntel");
  });
});
