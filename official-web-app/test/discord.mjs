// The made-up Discord that the sign-in program asks in a test. It runs in a container of its own that has the name discord.com there, with a certificate that only the
// sign-in program trusts (supabase.ts). The code that a player brings holds the player and what was allowed (discord.ts), and is the access token too, so nothing is kept here.
import { readFileSync } from "node:fs";
import { createServer } from "node:https";
import { text } from "node:stream/consumers";

createServer({ key: readFileSync("/certificate/key.pem"), cert: readFileSync("/certificate/cert.pem") }, async (request, response) => {
  const answer = (status, body) => response.writeHead(status, { "content-type": "application/json" }).end(JSON.stringify(body));
  const sent = await text(request);
  const read = (code) => JSON.parse(Buffer.from(code, "base64url"));
  if (request.url === "/api/oauth2/token") {
    const code = new URLSearchParams(sent).get("code");
    if (read(code).silent) return console.log("it does not answer");
    return answer(200, { access_token: code, refresh_token: `again-${code}`, token_type: "Bearer", expires_in: 604800 });
  }
  if (request.url !== "/api/users/@me") return answer(404, {});
  const { player: { email, verified, ...player }, scope } = read(request.headers.authorization.slice("Bearer ".length));
  answer(200, scope.split(" ").includes("email") ? { ...player, email, verified } : player);
}).listen(443);
process.once("SIGTERM", () => process.exit(0));
