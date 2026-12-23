// The whole app in Docker, as a person who hosts it runs it: with the commands of the README, under a Compose project of the
// test's own, on free ports, with a made-up Discord on this computer, and in a copy of the repository with settings files of its own: the
// ones in the repository are the person's at this computer.
import { execFile, execFileSync } from "node:child_process";
import { randomBytes } from "node:crypto";
import { once } from "node:events";
import { chmodSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, realpathSync, writeFileSync } from "node:fs";
import { connect, type IncomingHttpHeaders } from "node:http2";
import { request } from "node:https";
import { createServer, type AddressInfo } from "node:net";
import { homedir, tmpdir } from "node:os";
import { join } from "node:path";
import { buffer } from "node:stream/consumers";
import { fileURLToPath } from "node:url";
import { promisify } from "node:util";
import { gunzipSync } from "node:zlib";
import { MadeUpDiscord, newPlayer } from "../discord.ts";
import { Program, runFile } from "../program.ts";
import { askAt, cookieOf, type Page } from "../session.ts";
import { makeVersion } from "../reader.ts";
import { nameOn, Visitor } from "../visitor.ts";

export const REPOSITORY = fileURLToPath(new URL("../../../", import.meta.url));
export const ORIGIN = "https://localhost";

/** What a command of the README is, word for word (the spec's section 10). */
export const UP = "docker compose -f official-web-app/compose.yaml up -d --build --wait";
export const LOGS = "docker compose -f official-web-app/compose.yaml logs settings server";

const TEST = fileURLToPath(new URL("../", import.meta.url));
const COMPOSE = "docker compose -f official-web-app/compose.yaml";

export const readme = (folder = REPOSITORY) => readFileSync(join(folder, "official-web-app/README.md"), "utf8");

/** Copies what the image is built from, as it is now, into a new folder. What Git ignores stays behind. */
export function copyRepository(folder: string): void {
  mkdirSync(folder);
  const files = execFileSync("git", ["-C", REPOSITORY, "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--deduplicate",
    ".gitignore", "package.json", "package-lock.json", "web", "official-web-app"]);
  execFileSync("tar", ["-xf", "-", "-C", folder], { input: execFileSync("tar", ["-C", REPOSITORY, "--null", "-T", "-", "-cf", "-"], { input: files, maxBuffer: 1 << 28 }) });
}

/** The secrets a person fills in, made for one test, which pass every rule. */
export const newSettings = (): Record<string, string> => ({
  LEAFPEEK_SECRET: randomBytes(32).toString("hex"),
  LEAFPEEK_DATABASE_PASSWORD: randomBytes(32).toString("hex"),
  DISCORD_CLIENT_ID: "100000000000000000",
  DISCORD_CLIENT_SECRET: randomBytes(16).toString("hex"),
});

async function freePort(): Promise<number> {
  const server = createServer().listen(0, "127.0.0.1");
  await once(server, "listening");
  const { port } = server.address() as AddressInfo;
  server.close();
  await once(server, "close");
  return port;
}

export type Result = { code: number | null; output: string };

export class App {
  readonly project = `leafpeek-test-${randomBytes(5).toString("hex")}`;
  /** A folder outside the repository, thrown away at the end. It is also the home folder of the commands. */
  readonly home = realpathSync(mkdtempSync(join(tmpdir(), "leafpeek-test-")));
  readonly settings = newSettings();
  readonly discord: MadeUpDiscord;
  readonly #port: number;
  readonly #keeper: Program;
  /** The folder that the commands run in: a copy of the repository. */
  folder = join(this.home, "copy");

  private constructor(discord: MadeUpDiscord, port: number, plainPort: number) {
    this.discord = discord;
    this.#port = port;
    this.#keeper = runFile("test/container/keep.ts", { DOCKER_HOST: process.env.DOCKER_HOST }, this.project, this.home);
    copyRepository(this.folder);
    this.write("extra.json", JSON.stringify({
      services: {
        server: {
          environment: { NODE_OPTIONS: "--import=/test/discord.mjs", LEAFPEEK_TEST_DISCORD: `http://host.docker.internal:${discord.port}` },
          extra_hosts: ["host.docker.internal:host-gateway"],
          volumes: [`${TEST}discord.mjs:/test/discord.mjs:ro`, `${TEST}container/headers.mjs:/test/headers.mjs:ro`],
        },
      },
    }));
    // JSON has no way to say that these ports take the place of the others.
    this.write("ports.yaml", `services:\n  proxy:\n    ports: !override ["127.0.0.1:${port}:443", "127.0.0.1:${plainPort}:80"]\n`);
    // Stands before the real `docker`, and adds the test's files to each command of the README, which stays as it is written.
    mkdirSync(join(this.home, "bin"));
    this.write("bin/docker", `#!/bin/sh
PATH=\${PATH#*:}
[ "$1 $2" = "compose -f" ] || exec docker "$@"
file=$3
shift 3
exec docker compose -f "$file" -f "$HOME/extra.json" -f "$HOME/ports.yaml" \${TEST_MORE:+-f "$TEST_MORE"} "$@"
`);
    chmodSync(join(this.home, "bin/docker"), 0o755);
  }

  static async open(): Promise<App> {
    // Docker Desktop leads a container to what listens on this computer alone; on Linux it must listen for the container too.
    const discord = await MadeUpDiscord.open(process.platform === "linux" ? "0.0.0.0" : undefined);
    return new App(discord, await freePort(), await freePort());
  }

  /** Writes a file into the test's folder, and gives its path. */
  write(name: string, text: string): string {
    writeFileSync(join(this.home, name), text);
    return join(this.home, name);
  }

  /** Lets the image be built with this version of the reader in its stage `reader`, which is empty so far.
   * @param server what else Compose is told of the server
   * @param more and of the rest
   * @returns the variables for run() and compose() */
  withReader(version: string, files: Record<string, string | Buffer>, { server = {}, ...more }: { server?: object; volumes?: object } = {}): Record<string, string> {
    const folder = join(this.home, "images", version);
    makeVersion(folder, version, files);
    // Both services that are built from it, as in compose.app.yaml. When only one of them had the files, Docker mixed up the two builds.
    const service = { build: { additional_contexts: { reader: folder } } };
    return { TEST_MORE: this.write("reader.json", JSON.stringify({ services: { settings: service, server: { ...service, ...server } }, ...more })) };
  }

  /** Writes this computer's own settings file, as a person fills it in. */
  writeSettings(changes: Record<string, string> = {}): void {
    writeFileSync(join(this.folder, "official-web-app/.env.production.local"), Object.entries({ ...this.settings, ...changes }).map(([name, value]) => `${name}=${value}\n`).join(""));
  }

  /** Starts commands of the README with bash, in the repository's folder. */
  start(commands: string, variables: Record<string, string> = {}): Program {
    return new Program("bash", ["-c", commands], {
      ...variables,
      HOME: this.home,
      PATH: `${this.home}/bin:${process.env.PATH}`,
      COMPOSE_PROJECT_NAME: this.project,
      DOCKER_HOST: process.env.DOCKER_HOST,
      DOCKER_CONFIG: process.env.DOCKER_CONFIG ?? join(homedir(), ".docker"), // where Docker finds Compose
    }, this.folder, true);
  }

  /** Runs commands of the README to their end. */
  async run(commands: string, variables: Record<string, string> = {}): Promise<Result> {
    const program = this.start(commands, variables);
    return { code: await program.ended, output: program.output };
  }

  /** A command of Compose that must work; gives what it wrote. */
  async compose(command: string, variables: Record<string, string> = {}): Promise<string> {
    const { code, output } = await this.run(`${COMPOSE} ${command}`, variables);
    if (code !== 0) throw new Error(`compose ${command.slice(0, 60)} ended with ${code}:\n${output.slice(-3000)}`);
    return output;
  }

  /** Starts everything with the README's own command. */
  async up(): Promise<void> {
    this.writeSettings();
    const { code, output } = await this.run(UP);
    if (code !== 0) throw new Error(`${UP} ended with ${code}:\n${output.slice(-6000)}`);
  }

  readonly container = async (service: string) => (await this.compose(`ps --all --quiet ${service}`)).trim();

  /** Sends a request to https://localhost, which is the test's own port of this computer. */
  readonly send = ((address: string, { method = "GET", headers = {}, body }: { method?: string; headers?: Record<string, string>; body?: string } = {}) =>
    new Promise<Response>((resolve, reject) => {
      const asked = request({
        host: "127.0.0.1", port: this.#port, servername: "localhost", rejectUnauthorized: false, agent: false,
        path: address.replace(ORIGIN, ""), method, headers: { host: "localhost", ...headers, ...(body && { "content-length": String(Buffer.byteLength(body)) }) },
      }, (response) => {
        const heard = new Headers();
        for (let at = 0; at < response.rawHeaders.length; at += 2) heard.append(response.rawHeaders[at]!, response.rawHeaders[at + 1]!);
        buffer(response).then((bytes) => resolve(new Response(bytes.length > 0 ? new Uint8Array(bytes) : null, { status: response.statusCode, headers: heard })), reject);
      });
      asked.on("error", reject).end(body);
    })) as unknown as typeof fetch;

  /** The headers of the answer to a request over HTTP/2, which browsers use; `:status` is among them. */
  async headersByHttp2(path: string): Promise<IncomingHttpHeaders & { ":status"?: number }> {
    const session = connect(`https://127.0.0.1:${this.#port}`, { servername: "localhost", rejectUnauthorized: false });
    try {
      return await new Promise((resolve, reject) => {
        session.on("error", reject);
        session.request({ ":path": path, ":authority": "localhost" }).on("error", reject).on("response", resolve).resume();
      });
    } finally {
      session.destroy();
    }
  }

  readonly visitor = () => new Visitor(ORIGIN, ORIGIN, this.send);

  /** A browser that has signed in as a new player. */
  async signedIn(): Promise<Visitor> {
    this.discord.player = newPlayer();
    const visitor = this.visitor();
    await visitor.signIn(this.discord);
    return visitor;
  }

  /** Whether the page greets this visitor by name. */
  readonly knows = async (visitor: Visitor) => nameOn(await visitor.go("/")) !== undefined;

  /** Asks for a WebSocket through the proxy. */
  readonly ask = (visitor: Visitor, origin = ORIGIN): Promise<Page | number> =>
    // The types of ws do not know `servername`, which it hands to Node's own tls.
    askAt(`wss://127.0.0.1:${this.#port}/ws`, { ...{ servername: "localhost" }, rejectUnauthorized: false, headers: { host: "localhost", origin, cookie: cookieOf(visitor) } });

  /** Asks the database, as its own container may. Gives the rows as text. */
  readonly sql = async (question: string) => (await this.compose(`exec -T database psql -U leafpeek -d leafpeek -qAt -c "${question}"`)).trim();

  /** Which kinds of secret a text holds; never the secrets themselves. */
  secretsIn(text: string): string[] {
    const { DISCORD_CLIENT_ID: _, ...secret } = this.settings;
    const kinds = { ...secret, ...Object.fromEntries([...this.discord.secrets].map((value, at) => [`of Discord, ${at}`, value])),
      ...Object.fromEntries([...Visitor.secrets].filter(Boolean).map((value, at) => [`of a cookie, ${at}`, value])) };
    return Object.entries(kinds).filter(([, value]) => text.includes(value)).map(([kind]) => kind);
  }

  async [Symbol.asyncDispose](): Promise<void> {
    await this.#keeper.endInput();
    await this.discord[Symbol.asyncDispose]();
    if (this.#keeper.output) throw new Error(`not all could be removed:\n${this.#keeper.output}`);
  }
}

const run = promisify(execFile);

/** Asks Docker something; gives what it wrote. */
export const docker = async (...args: string[]) => (await run("docker", args, { maxBuffer: 1 << 28 })).stdout;

/** The names of all files in all layers of an image, also those that a later layer hides, and the layers that hold a secret. */
export async function layers(app: App, image: string): Promise<{ files: string[]; holders: string[] }> {
  const folder = join(app.home, image);
  mkdirSync(folder);
  await docker("save", "--output", `${folder}.tar`, image);
  await using unpacked = new Program("tar", ["-xf", `${folder}.tar`, "-C", folder]);
  if (await unpacked.ended !== 0) throw new Error(unpacked.output);
  const files: string[] = [];
  const holders: string[] = [];
  for (const name of readdirSync(join(folder, "blobs/sha256"))) {
    let bytes: Buffer = readFileSync(join(folder, "blobs/sha256", name));
    if (bytes.readUInt16BE(0) === 0x1f8b) bytes = gunzipSync(bytes, { maxOutputLength: 2 ** 31 });
    holders.push(...app.secretsIn(bytes.toString("latin1")).map((kind) => `${name}: ${kind}`));
    if (bytes.toString("latin1", 257, 262) !== "ustar") continue;
    await using list = new Program("tar", ["-tf", join(folder, "blobs/sha256", name)]);
    await list.endInput();
    files.push(...list.output.split("\n"));
  }
  return { files, holders };
}
