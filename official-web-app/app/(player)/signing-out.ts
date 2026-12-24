// Leaving the page while LeafPeek runs: first it saves, and then the browser is sent away. The choice and the form that is sent belong to the whole site and not to the profile, since the player can go to
// another of its pages meanwhile. Every way off the page goes through here: of two at once the browser would follow only the last.

export type SignOut = "/sign-out" | "/sign-out/everywhere";
/** The sign-in page after the player asked for the deletion of the account, with what became of it (shared/problems.ts). */
export type AfterDeleting = `/sign-in?problem=${"deleted" | "deleted_not_here" | "perhaps_deleted"}`;
/** The sign-in page alone, when nobody is signed in any more, or another account. */
export type Way = "/sign-in" | SignOut | AfterDeleting;

const WEIGHT: Record<Way, number> = { "/sign-in": 0, "/sign-out": 1, "/sign-out/everywhere": 2, "/sign-in?problem=perhaps_deleted": 3, "/sign-in?problem=deleted_not_here": 3, "/sign-in?problem=deleted": 3 };

/** Gives what is called with a way off the page. The one that ends the most holds, whatever comes after it.
 * @param leave is settled when the page may go
 * @param send sends the browser there */
export function leaving(leave: () => Promise<void>, send: (to: Way) => void): (to: Way) => void {
  let [chosen, waits]: [Way, boolean] = ["/sign-in", false];
  return (to) => {
    if (WEIGHT[to] > WEIGHT[chosen]) chosen = to;
    if (waits) return;
    waits = true;
    void leave().then(() => {
      waits = false; // the player can stop the browser on its way, and press again
      send(chosen);
    });
  };
}

export function sendTo(to: Way, account: string): void {
  if (to === "/sign-out" || to === "/sign-out/everywhere") sendForm(to, account);
  else location.replace(to);
}

/** As the profile's own forms are sent, but by one that no change of the page takes away. */
function sendForm(to: SignOut, account: string): void {
  const form = document.createElement("form"), field = document.createElement("input");
  Object.assign(form, { method: "post", action: to, hidden: true });
  Object.assign(field, { type: "hidden", name: "account", value: account });
  form.append(field);
  document.body.append(form);
  form.submit();
}
