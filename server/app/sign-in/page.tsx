import { LookProvider, Parts, read, readLook } from "@leafpeek/web";
import look from "@leafpeek/web/look.json";

const panel = [{ type: "row", pieces: [{ text: "Sign in to this LeafPeek server with your Discord account." }] }];

export default function SignIn() {
  return (
    <main>
      <h1>LeafPeek</h1>
      <LookProvider look={readLook(look)}>
        <Parts plugin="server" parts={read({ panel }).panel} />
      </LookProvider>
    </main>
  );
}
