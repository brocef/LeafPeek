// Signing out while LeafPeek runs: first it saves, and then the browser is sent there. The choice and the form that is sent belong to the whole site and not to the profile, since the player can go to
// another of its pages meanwhile.

export type SignOut = "/sign-out" | "/sign-out/everywhere";

/** Gives what a press calls. "Everywhere" holds, whatever is pressed after it.
 * @param leave is settled when the page may go
 * @param send sends the browser there */
export function signingOut(leave: () => Promise<void>, send: (to: SignOut) => void): (to: SignOut) => void {
  let [chosen, waits]: [SignOut | null, boolean] = [null, false];
  return (to) => {
    if (chosen !== "/sign-out/everywhere") chosen = to;
    if (waits) return; // two forms at once: the browser would break off the first
    waits = true;
    void leave().then(() => {
      waits = false; // the player can stop the browser on its way, and press again
      send(chosen!);
    });
  };
}

/** As the profile's own forms are sent, but by one that no change of the page takes away. */
export function sendForm(to: SignOut, account: string): void {
  const form = document.createElement("form"), field = document.createElement("input");
  Object.assign(form, { method: "post", action: to, hidden: true });
  Object.assign(field, { type: "hidden", name: "account", value: account });
  form.append(field);
  document.body.append(form);
  form.submit();
}
