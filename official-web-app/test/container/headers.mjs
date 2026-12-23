// Stands in the server's place for one test: it answers each request with the headers it got and the address it came from.
import { createServer } from "node:http";

createServer(({ url, headers, socket }, response) =>
  response.end(url === "/health" ? "ok" : JSON.stringify({ headers, from: socket.remoteAddress.replace("::ffff:", "") }))).listen(3000);
process.once("SIGTERM", () => process.exit(0));
