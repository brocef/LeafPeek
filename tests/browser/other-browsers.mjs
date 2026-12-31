// Starts a Chromium, and the Firefox and the WebKit that Playwright keeps on this computer, without a window and with a new and empty profile. The person's own Firefox and Safari are never started, and nothing is fetched.
import { globSync, mkdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import * as browsers from "../../tools/browser.mjs";
import { playwrightFolder, tied } from "../../tools/browser.mjs";

const found = (pattern) => globSync(pattern, { cwd: playwrightFolder() }).sort().map((path) => join(playwrightFolder(), path)).at(-1);

/** It reaches this computer alone. */
const SETTINGS = { "network.proxy.type": 1, "network.proxy.http": "127.0.0.1", "network.proxy.http_port": 9, "network.proxy.ssl": "127.0.0.1", "network.proxy.ssl_port": 9, "network.proxy.no_proxies_on": "127.0.0.1",
  "app.update.enabled": false, "browser.shell.checkDefaultBrowser": false, "datareporting.policy.dataSubmissionEnabled": false, "toolkit.telemetry.enabled": false,
  "media.peerconnection.ice.loopback": true }; // else its WebRTC asks no server of this computer, and a control would show nothing

/** Each `start` is for `Page.visit`: how it is started for a server with this certificate, or without one. `https` says why it cannot be tried there. */
export const OTHERS = [
  {
    name: "Firefox", program: found("firefox-*/firefox/{Nightly.app/Contents/MacOS/firefox,firefox,firefox.exe}"),
    start: (program, secure, ports = []) => (profile, address, { log }) => {
      mkdirSync(profile, { recursive: true });
      writeFileSync(join(profile, "user.js"), Object.entries(SETTINGS).map(([name, value]) => `user_pref(${JSON.stringify(name)}, ${JSON.stringify(value)});\n`).join(""));
      const print = secure?.print.toString("hex").toUpperCase().match(/../g).join(":");
      if (secure) writeFileSync(join(profile, "cert_override.txt"), [new URL(address).port, ...ports].map((port) => `127.0.0.1:${port}:\tOID.2.16.840.1.101.3.4.2.1\t${print}\t\n`).join("")); // as after "Accept the risk"
      return tied(program, ["--headless", "--no-remote", "--profile", profile, address], log);
    },
  },
  {
    name: "WebKit", program: process.platform === "darwin" ? found("webkit-*/Playwright.app/Contents/MacOS/Playwright") : undefined,
    https: "WebKit's program has no word by which it takes a certificate of the test's own",
    start: (program) => (profile, address, { log }) => {
      const folder = join(dirname(program), "..", "..", "..");
      return tied("/usr/bin/env", [`DYLD_FRAMEWORK_PATH=${folder}`, `DYLD_LIBRARY_PATH=${folder}`, program, "--headless", `--user-data-dir=${profile}`, address], log);
    },
  },
];

const chromium = (name, whole) => ({
  name, program: browsers.program(process.env, whole) ?? undefined,
  start: (program, secure) => (profile, address, how) => browsers.start(program, profile, address, { ...how, more: secure ? [`--ignore-certificate-errors-spki-list=${secure.spki}`] : [] }),
});
export const [CHROMIUM, WHOLE_CHROMIUM] = [chromium("Chromium", false), chromium("Chromium", true)];

/** Why a test in one of these is skipped, or false. On Windows a Chromium is always there: Edge.
 * @param secure whether its page is at https */
export function without({ name, program, https }, secure = false) {
  if (program) return secure && https;
  const why = name === "Chromium" ? "there is no whole Chromium, Chrome or Edge on this computer. LEAFPEEK_CHROMIUM can name one." : `Playwright keeps no ${name} on this computer`;
  if (name === "Chromium" && process.platform === "win32") throw new Error(why);
  return why;
}
