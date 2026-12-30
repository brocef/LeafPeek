// Gives the page of a test the permissions that a player could have given the site, so that a test sees whether a plugin has them too. They are written into the browser's new and empty profile before it starts, as the browser
// itself would keep them: no question is ever shown. WebKit takes them only by the protocol of a driver such as Playwright's, so there the site has none.
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { DatabaseSync } from "node:sqlite";

const CHROMIUM = ["notifications", "clipboard", "geolocation", "idle_detection", "local_fonts", "wake_lock_screen", "storage_access", "durable_storage", "background_sync", "local_network_access", "loopback_network", "local_network"];
const FIREFOX = ["desktop-notification", "geo", "persistent-storage", "screen-wake-lock"];

const GIVES = {
  Chromium(profile, origin) {
    const exceptions = Object.fromEntries(CHROMIUM.map((name) => [name, { [`${origin},*`]: { setting: 1 } }]));
    mkdirSync(join(profile, "Default"), { recursive: true });
    writeFileSync(join(profile, "Default", "Preferences"), JSON.stringify({ profile: { content_settings: { exceptions } } }));
  },
  Firefox(profile, origin) {
    mkdirSync(profile, { recursive: true });
    const kept = new DatabaseSync(join(profile, "permissions.sqlite"));
    kept.exec("PRAGMA user_version = 12; CREATE TABLE moz_perms (id INTEGER PRIMARY KEY, origin TEXT, type TEXT, permission INTEGER, expireType INTEGER, expireTime INTEGER, modificationTime INTEGER)");
    for (const name of FIREFOX) kept.prepare("INSERT INTO moz_perms (origin, type, permission, expireType, expireTime, modificationTime) VALUES (?, ?, 1, 0, 0, 0)").run(origin, name);
    kept.close();
  },
};

/** The same start, for a site that has them all. */
export const permitted = (name, start) => (profile, address, how) => {
  GIVES[name]?.(profile, new URL(address).origin);
  return start(profile, address, how);
};
