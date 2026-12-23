// What the tabs of one browser tell each other, over a real BroadcastChannel, which Node has too.
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { tellTabs } from "../../app/tabs.ts";

const END = "the end of a test"; // no account: each tab that hears it calls its function once more

/** A channel that tells when it has heard the end. Each channel gets its messages by itself, in their order, so what one has heard says nothing of another. */
class Channel extends BroadcastChannel {
  static open = new Set<Channel>();
  readonly ended = Promise.withResolvers<void>();
  constructor(name: string) {
    super(name);
    Channel.open.add(this);
  }
  override set onmessage(hears: (event: MessageEvent) => void) {
    super.onmessage = (event: MessageEvent) => {
      hears(event);
      if (event.data === END) this.ended.resolve();
    };
  }
  override close(): void {
    Channel.open.delete(this);
    super.close();
  }
}
beforeEach(() => void vi.stubGlobal("BroadcastChannel", Channel));
afterEach(() => {
  vi.unstubAllGlobals();
  for (const channel of Channel.open) channel.close();
});

/** Opens a page that the server has drawn for this account. Gives what it calls when it hears of another, and what closes it. */
function tab(account: string | null) {
  const differs = vi.fn();
  return { differs, close: tellTabs(account, differs) };
}
/** Waits until every open tab has heard all that was said, and gives how often each of these was called for it. */
async function calls(...tabs: ReturnType<typeof tab>[]): Promise<number[]> {
  const ends = [...Channel.open].map(({ ended }) => ended.promise);
  const speaker = new Channel("leafpeek-account");
  speaker.postMessage(END);
  await Promise.all(ends);
  speaker.close();
  return tabs.map(({ differs }) => differs.mock.calls.length - 1); // without the end
}

it.each([["a sign-in", null, "ann"], ["a sign-out", "ann", null], ["a sign-in to another account", "ann", "bob"]])("a tab hears of %s from one that opens later, and once", async (_, before, after) => {
  const [first, second] = [tab(before), tab(after)];
  expect(await calls(first, second)).toEqual([1, 0]);
});

it.each([["the same account", "ann"], ["nobody, as before", null]])("a tab that opens for %s changes nothing", async (_, account) => {
  expect(await calls(tab(account), tab(account))).toEqual([0, 0]);
});

it("a tab that is closed hears nothing more", async () => {
  const [first, other] = [tab("ann"), tab("ann")];
  first.close();
  tab(null);
  expect(await calls(other)).toEqual([1]);
  expect(first.differs).not.toHaveBeenCalled();
});
