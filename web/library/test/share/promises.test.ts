// @vitest-environment node
// What the share kit promises at the top of share.ts, held by reading its source: a first warning, no proof.
import { execFileSync } from "node:child_process";
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

const WEB = join(import.meta.dirname, "..", "..", "..");
const KIT = "library/src/share/";
const SENDS_OR_KEEPS = ["fetch", "XMLHttpRequest", "WebSocket", "WebTransport", "EventSource", "sendBeacon", "RTCPeerConnection", "BroadcastChannel", "postMessage", "localStorage",
  "sessionStorage", "indexedDB", "caches", "cookie", "MediaRecorder"];
const TAKES_PICTURES = ["getDisplayMedia", "getUserMedia", "MediaStreamTrackProcessor"];
// Beside the kit, only its plain page (whose canvas stands in for the chooser) and the tests may write these names.
const MAY_NAME_THEM = [KIT, "library/try/", "library/test/share/"];

const words = (source: string, names: string[]) => names.filter((name) => new RegExp(`\\b${name}\\b`).test(source));
/** Imports that leave the kit's folder. */
const outside = (source: string) => [...source.matchAll(/(?:\bfrom|\bimport)\s*\(?\s*["']([^"']+)["']/g)].map((found) => found[1]).filter((path) => !/^\.\/[^/]+$/.test(path));

const kit = readdirSync(join(WEB, KIT)).map((name) => [name, readFileSync(join(WEB, KIT, name), "utf-8")] as const);
const others = execFileSync("git", ["-C", WEB, "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", "."]).toString("utf-8").split("\0")
  .filter((path) => /\.([cm]?[jt]sx?|html)$/.test(path) && !MAY_NAME_THEM.some((start) => path.startsWith(start)));

describe("the share kit", () => {
  it("is found", () => {
    expect(kit.map(([name]) => name).sort()).toEqual(["index.ts", "newest.ts", "share.ts"]);
    expect(others.length).toBeGreaterThan(50);
  });

  it.each(kit)("%s sends and keeps nothing, and uses nothing else of the library", (_, source) => {
    expect(words(source, SENDS_OR_KEEPS.filter((name) => name !== "postMessage"))).toEqual([]);
    expect(source.replaceAll(/^\s*(\/\/|\/?\*).*$/gm, "")).not.toMatch(/\bpostMessage\b/); // a comment says how a page hands the pictures on
    expect(outside(source)).toEqual([]);
  });

  it("is the only code of the library that takes pictures", () => {
    const found = others.map((path) => [path, words(readFileSync(join(WEB, path), "utf-8"), TAKES_PICTURES)] as const).filter(([, names]) => names.length > 0);
    expect(found).toEqual([]);
  });

  it("would be caught", () => {
    expect(words("void navigator.sendBeacon(address);", SENDS_OR_KEEPS)).toEqual(["sendBeacon"]);
    expect(words("await navigator.mediaDevices.getDisplayMedia({})", TAKES_PICTURES)).toEqual(["getDisplayMedia"]);
    expect(outside('import { a } from "./newest.js";\nimport { b } from "../read/read.js";\nawait import("react");')).toEqual(["../read/read.js", "react"]);
  });
});
