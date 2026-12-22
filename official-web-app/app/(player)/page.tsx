import { signedIn } from "../player.ts";
import { Away } from "../Problem.tsx";

/** A page that the library draws in the browser (Shell.tsx). The server only looks at who asks. */
export default async function LibrarysPage() {
  return await signedIn() === "away" ? <Away /> : null;
}
