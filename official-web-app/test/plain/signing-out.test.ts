import { expect, it, vi } from "vitest";
import { type SignOut, signingOut } from "../../app/(player)/signing-out.ts";

const EVERYWHERE = "/sign-out/everywhere";

function made() {
  let saved: () => void = () => undefined;
  const leave = vi.fn(() => new Promise<void>((done) => { saved = done; }));
  const send = vi.fn<(to: SignOut) => void>();
  return { leave, send, press: signingOut(leave, send), save: async () => { saved(); await Promise.resolve(); await Promise.resolve(); } };
}

it.each<[SignOut[], SignOut]>([
  [["/sign-out"], "/sign-out"],
  [["/sign-out", "/sign-out"], "/sign-out"],
  [["/sign-out", EVERYWHERE], EVERYWHERE],
  [[EVERYWHERE, "/sign-out"], EVERYWHERE],
])("%j during the save: one form is sent, once it is over, to %s", async (presses, to) => {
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
