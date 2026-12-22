// Stands in the server's place for one test: it answers each request with the headers it got and the address it came from.
import { createServer } from "node:http";

const answer = ({ url, headers, socket }, response) =>
  response.end(url === "/health" ? "ok" : JSON.stringify({ headers, from: socket.remoteAddress.replace("::ffff:", "") }));
for (const port of [3000, 3001]) createServer(answer).listen(port);
process.once("SIGTERM", () => process.exit(0));
