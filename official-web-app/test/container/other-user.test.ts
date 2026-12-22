// Another user in the server's container, as the plugins of players will be later, gets at nothing of the app (the spec's criterion 32).
import { afterAll, beforeAll, expect, it } from "vitest";
import type { Page } from "../session.ts";
import type { Visitor } from "../visitor.ts";
import { App, docker, ORIGIN } from "./app.ts";

let app: App;
let visitor: Visitor;
let page: Page;
beforeAll(async () => {
  app = await App.open();
  await app.up();
  visitor = await app.signedIn();
  page = await app.ask(visitor) as Page;
});
afterAll(() => app?.[Symbol.asyncDispose]());

/** Runs a program in the server's container as this user, and gives what it found. `docker exec` hands on the container's own
 * settings, the database's password among them, so they are taken away first. */
async function as(user: string, program: string): Promise<any> {
  return JSON.parse(await docker("exec", "--user", user, await app.container("server"), "env", "-i", "/usr/local/bin/node", "--input-type=module", "-e", program));
}

/** Tries to read the settings of every process of the container but this one. */
const READ = `
  import { readdirSync, readFileSync, statSync } from "node:fs";
  const found = { own: Object.keys(process.env), others: 0, read: [], refused: [] };
  for (const pid of readdirSync("/proc").filter((name) => Number(name) && Number(name) !== process.pid)) {
    const command = readFileSync("/proc/" + pid + "/cmdline", "utf8").replaceAll("\\0", " ").trim();
    try {
      const text = readFileSync("/proc/" + pid + "/environ", "utf8");
      if (text.includes("LEAFPEEK_DATABASE=")) found.read.push(command);
    } catch (error) {
      found.refused.push(error.code + " " + command);
    }
    found.others++;
  }
  console.log(JSON.stringify(found));`;

it("cannot read the settings of any of the server's processes", async () => {
  const found = await as("nobody", READ);
  expect(found.own).toEqual([]);
  expect(found.read).toEqual([]);
  for (const program of ["container/start.ts", "next", "session/main.ts"]) expect(found.refused.join("\n")).toMatch(new RegExp(`^EACCES .*${program}`, "m"));
  // The app's own user can, so the attempt itself is a good one.
  expect((await as("leafpeek-app", READ)).read.length).toBeGreaterThanOrEqual(3);
});

it("cannot use Postgres without the password", async () => {
  const found = await as("nobody", `
    import { connect } from "node:net";
    import { once } from "node:events";
    import pg from "/app/node_modules/pg/esm/index.mjs";
    // Postgres's first answer to somebody who names no password: R and 10 ask for one, R and 0 would let them in.
    const socket = connect(5432, "database");
    const text = Buffer.from("user\\0leafpeek\\0database\\0leafpeek\\0\\0");
    const start = Buffer.alloc(8);
    start.writeInt32BE(text.length + 8, 0);
    start.writeInt32BE(196608, 4);
    socket.write(Buffer.concat([start, text]));
    const [answer] = await once(socket, "data");
    socket.destroy();
    const client = new pg.Client({ host: "database", user: "leafpeek", database: "leafpeek", password: "a-guess" });
    const guess = await client.connect().then(() => "let in", (error) => error.code);
    console.log(JSON.stringify({ first: String.fromCharCode(answer[0]) + answer.readInt32BE(5), guess }));`);
  expect(found).toEqual({ first: "R10", guess: "28P01" });
});

it("ends no session by any request to the two programs", async () => {
  const statuses = await as("nobody", `
    const found = {};
    for (const port of [3000, 3001]) {
      for (const path of ["/", "/sign-out", "/sign-out/everywhere", "/session/renew", "/ws", "/health", "/stop", "/look"]) {
        for (const method of ["GET", "POST", "DELETE"]) {
          const { status } = await fetch("http://127.0.0.1:" + port + path, { method, headers: { origin: "${ORIGIN}" }, redirect: "manual" });
          found[method + " " + port + path] = status;
        }
      }
    }
    console.log(JSON.stringify(found));`);
  expect(statuses).toMatchObject({ "GET 3000/health": 200, "GET 3001/health": 200, "POST 3000/session/renew": 401 }); // so it did reach them
  expect(await app.sql("select count(*) from sign_in_sessions")).toBe("1");
  expect(await app.knows(visitor)).toBe(true);
  await page.isOpen();
});
