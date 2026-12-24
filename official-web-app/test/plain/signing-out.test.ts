import { expect, it, vi } from "vitest";
import { leaving, type Way } from "../../app/(player)/signing-out.ts";

const EVERYWHERE = "/sign-out/everywhere";

function made() {
  let saved: () => void = () => undefined;
  const leave = vi.fn(() => new Promise<void>((done) => { saved = done; }));
  const send = vi.fn<(to: Way) => void>();
  return { leave, send, press: leaving(leave, send), save: async () => { saved(); await Promise.resolve(); await Promise.resolve(); } };
}

it.each<[Way[], Way]>([
  [["/sign-out"], "/sign-out"],
  [["/sign-out", "/sign-out"], "/sign-out"],
  [["/sign-out", EVERYWHERE], EVERYWHERE],
  [[EVERYWHERE, "/sign-out"], EVERYWHERE],
  [["/sign-in"], "/sign-in"],
  [[EVERYWHERE, "/sign-in"], EVERYWHERE], // another tab has signed out meanwhile
  [["/sign-in", "/sign-out"], "/sign-out"],
  [["/sign-out", "/sign-in?problem=deleted"], "/sign-in?problem=deleted"],
  [["/sign-in?problem=deleted", EVERYWHERE, "/sign-in"], "/sign-in?problem=deleted"],
])("%j during the save: the browser is sent once, when it is over, to %s", async (presses, to) => {
  const { leave, send, press, save } = made();
  for (const one of presses) press(one);
  await Promise.resolve();
  expect([leave.mock.calls.length, send.mock.calls.length]).toEqual([1, 0]);
  await save();
  expect(send.mock.calls).toEqual([[to]]);
});

it("a press after the browser was stopped on its way sends it again, everywhere if that was chosen once", async () => {
  const { send, press, save } = made();
  press(EVERYWHERE);
  await save();
  press("/sign-out");
  await save();
  expect(send.mock.calls).toEqual([[EVERYWHERE], [EVERYWHERE]]);
});
