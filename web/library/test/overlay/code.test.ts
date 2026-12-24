import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { takeCodes } from "../../src/overlay/index.js";

const CODE = "uN6UtOM7xAQwyfMKwBteSYPoM6j6rC-YNGfc4DJjz_k", OTHER = "tUIQryBKpVUPtXsTCjfourRSH3qzRTyio9ra_gpH658";
let stop = () => undefined as void;

/** As when the player pastes an address into a tab in which the page is open. */
async function pasted(hash: string): Promise<void> {
  const told = new Promise((done) => addEventListener("hashchange", done, { once: true }));
  location.hash = hash;
  await told;
}

beforeEach(() => history.replaceState({ of: "the page" }, "", "/some/page?a=b"));
afterEach(() => stop());

it("takes the code out of the address before it gives it on, and leaves the rest", () => {
  history.replaceState({ of: "the page" }, "", `/some/page?a=b#/overlay/${CODE}`);
  const length = history.length, take = vi.fn(() => expect(location.href).not.toContain(CODE));
  stop = takeCodes(take);
  expect(take.mock.calls).toEqual([[CODE]]);
  expect([location.pathname, location.search, location.hash, history.state, history.length]).toEqual(["/some/page", "?a=b", "#/overlay", { of: "the page" }, length]);
});

it("takes one that is pasted into the open page, before anybody else who hears of a new address can look at it (criterion 20)", async () => {
  const seen: string[] = [], take = vi.fn();
  stop = takeCodes(take);
  const others = () => void seen.push(location.hash);
  for (const event of ["popstate", "hashchange"]) addEventListener(event, others);
  await pasted(`#/overlay/${CODE}`);
  await pasted(`#/overlay/${OTHER}`);
  for (const event of ["popstate", "hashchange"]) removeEventListener(event, others);
  expect(take.mock.calls).toEqual([[CODE], [OTHER]]);
  expect(seen.length).toBeGreaterThan(1);
  expect(new Set(seen)).toEqual(new Set(["#/overlay"]));
});

it("hears of a new address by either of the browser's two events", () => {
  const take = vi.fn();
  stop = takeCodes(take);
  for (const event of ["popstate", "hashchange"]) {
    history.replaceState(null, "", `#/overlay/${CODE}`);
    dispatchEvent(new Event(event));
    expect(location.hash).toBe("#/overlay");
  }
  expect(take).toHaveBeenCalledTimes(2);
});

it("takes out what is no code too, and drops it", async () => {
  const take = vi.fn();
  stop = takeCodes(take);
  for (const wrong of [CODE.slice(1), `${CODE}=`, `${CODE}/x`, ""]) {
    await pasted(`#/overlay/${wrong}`);
    expect(location.hash).toBe("#/overlay");
  }
  expect(take).not.toHaveBeenCalled();
});

it("leaves other addresses alone, and stops", async () => {
  const take = vi.fn();
  stop = takeCodes(take);
  for (const other of ["#/overlay", "#/settings", `#/plugins/overlay/${CODE}`]) {
    await pasted(other);
    expect(location.hash).toBe(other);
  }
  stop();
  await pasted(`#/overlay/${CODE}`);
  expect([take.mock.calls.length, location.hash]).toEqual([0, `#/overlay/${CODE}`]);
});
