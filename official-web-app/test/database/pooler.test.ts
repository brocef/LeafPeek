// The app's connection to Supabase's pooler, with a small server in its place that has a certificate and answers every question with nothing.
// These need openssl, so they do not stand in test/plain/.
import { X509Certificate } from "node:crypto";
import { once } from "node:events";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { createServer, Socket, type AddressInfo, type Server } from "node:net";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { TLSSocket } from "node:tls";
import pg from "pg";
import { afterAll, beforeAll, beforeEach, expect, it, vi } from "vitest";
import { optionsFor } from "../../shared/database.ts";
import { makeCertificate } from "../certificate.ts";

const NAME = "x.pooler.supabase.com";
const ADDRESS = `postgres://leafpeek_app.ref:secret@${NAME}:6543/postgres`;

const folder = mkdtempSync(join(tmpdir(), "leafpeek-test-"));
const certificate = (name: string) => readFileSync(join(folder, name, "cert.pem"), "utf8");
let shown: string; // the name whose certificate the server shows
let hellos: string[]; // what each connection said first, once it was encrypted
let server: Server;

/** One message of Postgres's: its letter, its length and what it holds. */
function message(letter: string, holds: Buffer): Buffer {
  const length = Buffer.alloc(4);
  length.writeInt32BE(4 + holds.length);
  return Buffer.concat([Buffer.from(letter), length, holds]);
}
const READY = message("Z", Buffer.from("I"));

beforeAll(async () => {
  for (const name of [NAME, "elsewhere.example"]) makeCertificate(name, join(folder, name));
  server = createServer((socket) => {
    socket.on("error", () => undefined).once("data", () => { // the question whether it can encrypt
      const encrypted = new TLSSocket(socket, { isServer: true, key: readFileSync(join(folder, shown, "key.pem")), cert: certificate(shown) });
      encrypted.on("error", () => undefined).once("data", (hello) => {
        hellos.push(hello.toString("latin1"));
        encrypted.write(Buffer.concat([message("R", Buffer.alloc(4)), READY])); // no password is asked for
        encrypted.on("data", (asked) => { if (asked.toString("latin1", 0, 1) === "Q") encrypted.write(Buffer.concat([message("C", Buffer.from("SELECT 0\0")), READY])); });
      });
      socket.write("S");
    });
  }).listen(0, "127.0.0.1");
  await once(server, "listening");
});
afterAll(() => {
  server?.close();
  rmSync(folder, { recursive: true, force: true });
});
beforeEach(() => {
  shown = NAME;
  hellos = [];
});

/** Asks twice, as the app would, but every name leads to the server above.
 * @param root the certificate to trust in place of Supabase's own */
async function askTwice(root?: string): Promise<void> {
  const options = optionsFor(ADDRESS, 5000);
  if (root) options.ssl = { ...options.ssl as object, ca: root };
  const stream = () => {
    const socket = new Socket();
    const connect = socket.connect.bind(socket) as (port: number, host: string) => Socket;
    return Object.assign(socket, { connect: () => connect((server.address() as AddressInfo).port, "127.0.0.1") });
  };
  const pool = new pg.Pool({ ...options, stream } as pg.PoolConfig);
  try {
    for (let time = 0; time < 2; time++) await pool.query("select 1");
  } finally {
    await pool.end();
  }
}

it("the root is Supabase's", () => {
  const { ca } = optionsFor(ADDRESS).ssl as { ca: string };
  expect(new X509Certificate(ca).fingerprint256.replaceAll(":", "")).toBe("807025AD50D4ED219D2C9C7D299C004F824EB00CF7F65AFEF607D07B72E6CAFA");
});

it("with the right root and name each question has a connection of its own, which carries no limit on time", async () => {
  await askTwice(certificate(NAME));
  expect(hellos).toHaveLength(2);
  for (const hello of hellos) {
    expect(hello).toContain("leafpeek_app.ref");
    expect(hello).not.toContain("timeout");
  }
});

it("a certificate that Supabase did not sign is refused, before the user is named", async () => {
  await expect(askTwice()).rejects.toMatchObject({ code: "DEPTH_ZERO_SELF_SIGNED_CERT" });
  expect(hellos).toEqual([]);
});

it("a certificate for another name is refused, before the user is named", async () => {
  shown = "elsewhere.example";
  await expect(askTwice(certificate(shown))).rejects.toMatchObject({ code: "ERR_TLS_CERT_ALTNAME_INVALID" });
  expect(hellos).toEqual([]);
});

it("no setting of the environment switches the check off", async () => {
  vi.stubEnv("NODE_TLS_REJECT_UNAUTHORIZED", "0"); // Node.js then trusts every certificate, where nothing else is asked for
  try {
    await expect(askTwice()).rejects.toMatchObject({ code: "DEPTH_ZERO_SELF_SIGNED_CERT" });
  } finally {
    vi.unstubAllEnvs();
  }
  expect(hellos).toEqual([]);
});

it.each([NAME.toUpperCase(), `${NAME}.`])("the pooler is known when it is written %s", (name) => {
  expect(optionsFor(ADDRESS.replace(NAME, name))).toHaveProperty("ssl.ca");
});

it('an address with a "?" is refused, since it could switch the check off', () => {
  expect(() => optionsFor(`${ADDRESS}?sslmode=no-verify`)).toThrow('no "?" after it');
});

it("any other database is reached as before", () => {
  expect(optionsFor("postgres://database/leafpeek", 5000)).toEqual(
    { connectionString: "postgres://database/leafpeek", connectionTimeoutMillis: 5000, query_timeout: 5000, statement_timeout: 5000 });
});
