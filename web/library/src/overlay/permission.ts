// Whether the browser lets this page reach a program on the same computer. Chrome and Edge ask the player ("Access other apps and services on this device").

/** What the browser says: the player allowed it, refused it, or has not decided yet. */
export type Permission = "granted" | "denied" | "prompt";

/** Asks the browser, and never the player. A browser that does not know this permission gives "prompt", as Chrome's own guide advises: the connection is then tried at a press.
 * So does Chrome for a page at `http://localhost`, though it asks nobody there.
 * The name is that of https://wicg.github.io/local-network-access/ and https://developer.chrome.com/docs/modern-web-guidance/guides/security/local-network-access (read on 2026-12-24).
 * Its older name, `local-network-access`, must not be asked for: by that guide it makes older Chromes crash. */
export async function permission(): Promise<Permission> {
  try {
    return (await navigator.permissions.query({ name: "loopback-network" as PermissionName })).state;
  } catch {
    return "prompt";
  }
}
