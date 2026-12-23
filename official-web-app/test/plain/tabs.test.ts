// What the tabs of one browser tell each other, over a real BroadcastChannel, which Node has too.
import { afterEach, expect, it, vi } from "vitest";
import { tellTabs } from "../../app/tabs.ts";

const open: (() => void)[] = [];
afterEach(() => { for (const close of open.splice(0)) close(); });

/** Opens a page that the server has drawn for this account, and gives what it calls when it hears of another. */
function tab(account: string | null) {
  const differs = vi.fn();
  open.push(tellTabs(account, differs));
  return differs;
}
/** Says once more what a tab knows already, which calls nothing, and waits until that has reached a listener that came after all tabs. By then they have heard
 * all that was said before. */
async function heard(account: string | null): Promise<void> {
  const [listener, speaker] = [new BroadcastChannel("leafpeek-account"), new BroadcastChannel("leafpeek-account")];
  const { promise, resolve } = Promise.withResolvers<void>();
  listener.onmessage = () => resolve();
  speaker.postMessage(account);
  await promise.finally(() => { listener.close(); speaker.close(); });
}

it.each([["a sign-in", null, "ann"], ["a sign-out", "ann", null], ["a sign-in to another account", "ann", "bob"]])("a tab hears of %s from one that opens later, and once", async (_, before, after) => {
  const first = tab(before);
  const second = tab(after);
  await vi.waitFor(() => expect(first).toHaveBeenCalledTimes(1));
  await heard(before);
  expect(first).toHaveBeenCalledTimes(1);
  expect(second).toHaveBeenCalledTimes(1); // of what was just said, and not of itself
});

it.each([["the same account", "ann"], ["nobody, as before", null]])("a tab that opens for %s changes nothing", async (_, account) => {
  const [first, second] = [tab(account), tab(account)];
  await heard(account);
  for (const differs of [first, second]) expect(differs).not.toHaveBeenCalled();
});

it("a tab that is closed hears nothing more", async () => {
  const [first, other] = [tab("ann"), tab("ann")];
  open.shift()!();
  tab(null);
  await vi.waitFor(() => expect(other).toHaveBeenCalledTimes(1));
  await heard("ann");
  expect(first).not.toHaveBeenCalled();
});
