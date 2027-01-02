// The image, Compose and the proxy (the spec's criteria 30, 31, 33 and 34), and the reader's files as the proxy gives them out; update.test.ts
// looks into the image.
import { randomBytes } from "node:crypto";
import { existsSync, readFileSync, renameSync, rmSync, statSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { brotliDecompressSync } from "node:zlib";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { readerAnswer, type Asked } from "../../shared/reader-files.ts";
import { nobodyGetsInByAnAddress } from "../email.ts";
import { Program } from "../program.ts";
import { makeVersion, NOT_THE_READERS, oneOfEach, REFUSED } from "../reader.ts";
import { accountOn, cookieOf } from "../visitor.ts";
import { App, docker, LOGS, ORIGIN, readme, UP } from "./app.ts";

let app: App;
beforeAll(async () => { app = await App.open(); });
afterAll(() => app?.[Symbol.asyncDispose]());

describe("the README", () => {
  it("holds the two commands as they are tested here, and its warning comes before the first of them", () => {
    const text = readme();
    expect(text).toMatch(new RegExp(`^\\s*${UP}$`, "m"));
    expect(text).toMatch(new RegExp(`^\\s*${LOGS}$`, "m"));
    const warning = text.indexOf("Do not open a copy in Docker to the internet yet");
    expect(warning).toBeGreaterThan(0);
    expect(warning).toBeLessThan(text.search(/^1\. /m));
  });
});

/** What Compose makes of the settings files, without a container: its answer, and whether it is a good one. */
async function config(variables: Record<string, string> = {}, ...more: string[]): Promise<{ good: boolean; output: string }> {
  await using program = new Program("docker", ["compose", "-f", "official-web-app/compose.yaml", "config", ...more],
    { DOCKER_HOST: process.env.DOCKER_HOST, DOCKER_CONFIG: process.env.DOCKER_CONFIG, ...variables }, app.folder);
  return { good: await program.ended === 0, output: program.output };
}

const noContainer = async () => expect(await docker("ps", "--all", "--quiet", "--filter", `label=com.docker.compose.project=${app.project}`)).toBe("");

// Before the tests that make containers: these look that none was made.
describe("the settings files", () => {
  const own = () => join(app.folder, "official-web-app/.env.production.local");

  it("a start without this computer's own file makes no container, and names the file", async () => {
    expect(existsSync(own())).toBe(false);
    const { code, output } = await app.run(UP);
    expect(code).not.toBe(0);
    expect(output).toContain("official-web-app/.env.production.local");
    await noContainer();
  });

  it("the README's command makes the file, for its owner alone, and leaves one that is there as it is", async () => {
    const [, command] = readme().match(/^ *(\(umask .*)$/m)!;
    await app.run(command!);
    expect(readFileSync(own(), "utf8")).toBe(readFileSync(join(app.folder, "official-web-app/settings/env.production.local"), "utf8"));
    expect(statSync(own()).mode & 0o777).toBe(0o600);
    for (const text of ["LEAFPEEK_SECRET=mine\n", ""]) {
      writeFileSync(own(), text);
      await app.run(command!);
      expect(readFileSync(own(), "utf8")).toBe(text);
    }
  });

  it("nothing starts with the file as it was made: nothing is filled in", async () => {
    writeFileSync(own(), readFileSync(join(app.folder, "official-web-app/settings/env.production.local")));
    const { code, output } = await app.run(UP);
    expect(code).not.toBe(0);
    expect(output).toContain("is empty in official-web-app/.env.production.local");
    await noContainer();
  });

  it.each(["LEAFPEEK_SECRET", "LEAFPEEK_DATABASE_PASSWORD", "DISCORD_CLIENT_ID", "DISCORD_CLIENT_SECRET"])("nothing starts when %s is empty, and it is named", async (name) => {
    app.writeSettings({ [name]: "" });
    const { code, output } = await app.run(UP);
    expect(code).not.toBe(0);
    expect(output).toContain(`${name} is missing a value: it is empty in official-web-app/.env.production.local`);
    expect(app.secretsIn(output)).toEqual([]);
    await noContainer();
  });

  it("the tracked file gives domain and network, this computer's own wins over it, and an empty line hides nothing", async () => {
    const has = async (variables: Record<string, string> = {}) => {
      const { good, output } = await config(variables);
      expect(good).toBe(true);
      return [output.match(/LEAFPEEK_ADDRESS: (\S+)/)?.[1], output.match(/subnet: (\S+)/)?.[1]];
    };
    app.writeSettings();
    expect(await has()).toEqual(["https://localhost", "172.31.250.0/29"]);
    app.writeSettings({ LEAFPEEK_DOMAIN: "", LEAFPEEK_NETWORK: "" });
    expect(await has()).toEqual(["https://localhost", "172.31.250.0/29"]);
    app.writeSettings({ LEAFPEEK_DOMAIN: "play.example", LEAFPEEK_NETWORK: "10.213.77" });
    expect(await has()).toEqual(["https://play.example", "10.213.77.0/29"]);
    expect(await has({ LEAFPEEK_DOMAIN: "other.example" })).toEqual(["https://other.example", "10.213.77.0/29"]);
  });

  it("the address for news of reports reaches the look at the settings and the server, and may be missing", async () => {
    const has = async () => [...(await config()).output.matchAll(/LEAFPEEK_DISCORD_WEBHOOK: (.*)/g)].map(([, value]) => value);
    app.writeSettings();
    expect(await has()).toEqual(['""', '""']);
    app.writeSettings({ LEAFPEEK_DISCORD_WEBHOOK: "https://discord.com/api/webhooks/1/made-up" });
    expect(await has()).toEqual(Array(2).fill("https://discord.com/api/webhooks/1/made-up"));
  });

  it.each(["LEAFPEEK_SECRET", "LEAFPEEK_DATABASE_PASSWORD", "DISCORD_CLIENT_ID", "DISCORD_CLIENT_SECRET", "LEAFPEEK_DISCORD_WEBHOOK"])("nothing starts when %s is left in a plain .env or stands in the environment", async (name) => {
    app.writeSettings();
    const says = `${name} is not taken from a plain .env or from the environment. Move it to official-web-app/.env.production.local`;
    const file = join(app.folder, "official-web-app/.env");
    const left = app.settings[name] ?? "https://discord.com/api/webhooks/1/MARKER"; // the webhook need not be set
    try {
      for (const value of [left, ""]) {
        writeFileSync(file, `${name}=${value}\n`);
        const { code, output } = await app.run(UP);
        expect(code).not.toBe(0);
        expect(output).toContain(says);
        expect(output).not.toContain("MARKER");
        expect(app.secretsIn(output)).toEqual([]);
      }
    } finally {
      rmSync(file, { force: true });
    }
    const { good, output } = await config({ [name]: left });
    expect(good).toBe(false);
    expect(output.includes(says)).toBe(true); // not toContain: it would print the settings
    await noContainer();
    expect((await config()).good).toBe(true);
  });

  it("without the tracked file, or with the app's file given to Docker by itself, nothing starts", async () => {
    app.writeSettings();
    const file = join(app.folder, "official-web-app/.env.production");
    renameSync(file, `${file}.away`);
    expect((await config()).good).toBe(false);
    renameSync(`${file}.away`, file);
    expect((await config()).good).toBe(true);
    const { code, output } = await app.run("docker compose -f official-web-app/compose.app.yaml up -d --wait");
    expect(code).not.toBe(0);
    expect(output).toContain("is missing");
    await noContainer();
  });
});

describe("signing in with a name alone", () => {
  it.each(["yes", "no"])("starts no container when its setting is there as %s, and says to remove it", async (value) => {
    app.writeSettings({ LEAFPEEK_NAME_SIGN_IN: value });
    const { code, output } = await app.run(UP);
    expect(code).not.toBe(0);
    expect(output).toContain("LEAFPEEK_NAME_SIGN_IN works only with npm run dev, never in Docker. Remove it from official-web-app/.env.production.local");
    expect(app.secretsIn(output)).toEqual([]);
    await noContainer();
  });

  it("is given to no container; what .env.development.local holds, and an empty setting, change nothing", async () => {
    app.writeSettings();
    const plain = await config();
    expect(plain.good).toBe(true);
    expect(plain.output).not.toContain("NAME_SIGN_IN");
    app.writeSettings({ LEAFPEEK_NAME_SIGN_IN: "" });
    const file = join(app.folder, "official-web-app/.env.development.local");
    writeFileSync(file, "LEAFPEEK_NAME_SIGN_IN=yes\nLEAFPEEK_SECRET=of-development\n");
    expect((await config()).output === plain.output).toBe(true); // not toBe: it would print the settings
    rmSync(file);
  });
});

describe("a wrong setting", () => {
  it("ends the command, and the log says what to do", async () => {
    app.writeSettings({ DISCORD_CLIENT_ID: "letters" });
    const { code } = await app.run(UP);
    expect(code).not.toBe(0);
    const { output } = await app.run(LOGS);
    expect(output).toContain("DISCORD_CLIENT_ID must be 17 to 20 digits. Copy it from your application in Discord's developer portal.");
    expect(app.secretsIn(output)).toEqual([]);
  });

  it.each([
    ["too weak", () => "MARKER-of-a-weak-one", "LEAFPEEK_DATABASE needs a password of 64 hexadecimal digits. In Docker it comes from LEAFPEEK_DATABASE_PASSWORD."],
    ["the other secret's", () => app.settings.LEAFPEEK_SECRET!, "LEAFPEEK_SECRET is the same as LEAFPEEK_DATABASE_PASSWORD. Use two different ones."],
  ])("a database password that is %s is refused before a database is made with it, so that a good one works afterwards", async (_, bad, sentence) => {
    await app.compose("down --volumes");
    app.writeSettings({ LEAFPEEK_DATABASE_PASSWORD: bad() });
    const { code, output } = await app.run(UP);
    expect(code).not.toBe(0);
    const log = (await app.run(LOGS)).output;
    expect(log).toContain(sentence);
    expect(output + log).not.toContain("MARKER");
    expect(app.secretsIn(output + log)).toEqual([]);
    await app.up();
    expect(await app.knows(await app.signedIn())).toBe(true);
  });
});

describe("with good settings", () => {
  beforeAll(() => app.up());

  it("https://localhost leads to the sign-in page, and a player can sign in", async () => {
    const visitor = app.visitor();
    expect(await visitor.go("/")).toMatchObject({ status: 307, to: "/sign-in" });
    expect((await visitor.go("/sign-in")).text).toContain("Sign in with Discord");
    expect(await app.knows(await app.signedIn())).toBe(true);
  });

  it("a player can delete their account, with the key that the container made", async () => {
    const visitor = await app.signedIn();
    const form = { method: "POST", origin: ORIGIN, headers: { "content-type": "application/x-www-form-urlencoded" }, body: `account=${accountOn(await visitor.go("/"))}` };
    const { session } = visitor;
    expect(await visitor.go("/delete-account", form)).toMatchObject({ status: 204 });
    visitor.session = session;
    expect((await visitor.go("/news", { method: "POST", origin: ORIGIN })).status).toBe(401);
  });

  it("whoever puts the e-mail address back into what Discord is asked for gets into nobody else's account", () => nobodyGetsInByAnAddress(app.discord, app.visitor));

  it("of the sign-in program only the address that Discord sends a player back to is open to the outside", async () => {
    expect(await app.send(`${ORIGIN}/auth/v1/callback`)).toMatchObject({ status: 303 }); // with no state of a sign-in it sends the browser to our own page
    const others = ["/auth/v1/health", "/auth/v1/user", "/auth/v1/token?grant_type=password", "/auth/v1/signup", "/auth/v1/settings", "/auth/v1/authorize?provider=discord", "/auth/v1/admin/users",
      "/auth/v1/", "/auth/v1/callback/", "/auth/v1/callback/../user", "/auth/v1/../v1/user", "/auth//v1/callback", "//auth/v1/user", "/x/../auth/v1/user", "/AUTH/v1/callback", "/%61uth/v1/callback",
      "/auth%2fv1/callback", "/auth/callback", "/auth", "/callback", "/health/../auth/v1/health", "/user"];
    for (const path of others) {
      for (const method of ["GET", "POST"]) expect((await app.send(`${ORIGIN}${path}`, { method })).status, `${method} ${path}`).toBe(404);
    }
    for (const method of ["POST", "HEAD", "OPTIONS", "PUT"]) expect((await app.send(`${ORIGIN}/auth/v1/callback`, { method })).status, method).toBe(404);
  });

  it("a page gets the news through the proxy, with the version of the build; another site gets none, and a stranger that nobody is signed in", async () => {
    const visitor = await app.signedIn();
    const news = (who = visitor, origin = ORIGIN) => who.go("/news", { method: "POST", origin });
    const { status, news: told } = await news();
    expect(status).toBe(204);
    expect(told).toEqual({ account: accountOn(await visitor.go("/")), version: expect.stringMatching(/^[0-9a-f]{12}$/) });
    expect(await news(visitor, "https://evil.example")).toMatchObject({ status: 403, news: undefined });
    expect(await news(app.visitor())).toMatchObject({ status: 401, news: { ...told, account: null } });
  });

  it("holds no version of the reader so far: whatever is asked for under /reader/ is a 404 of the proxy, which nobody keeps", async () => {
    for (const path of ["/reader/x/y", "/reader/v1/worker.js", "/reader/"]) {
      const answer = await app.send(`https://localhost${path}`);
      expect([answer.status, answer.headers.get("cache-control"), (await answer.text()).length], path).toEqual([404, "no-store", 0]);
    }
  });

  it("only the proxy's ports 80 and 443 are open to the outside", async () => {
    const { services } = JSON.parse((await config({}, "--format", "json")).output);
    const published = Object.entries<any>(services).flatMap(([name, { ports = [] }]) => ports.map((port: any) => `${name} ${port.published}:${port.target}/${port.protocol}`));
    expect(published.sort()).toEqual(["proxy 443:443/tcp", "proxy 80:80/tcp"]);
    for (const service of ["server", "auth", "database"]) {
      expect(JSON.parse(await docker("inspect", "--format", "{{json .HostConfig.PortBindings}}", await app.container(service))) ?? {}).toEqual({});
    }
  });

  it("the proxy shares one network with the server and the sign-in program and none with the database, whose own leads nowhere", async () => {
    const [proxy, server, auth, database] = await Promise.all(["proxy", "server", "auth", "database"].map(async (service) =>
      Object.keys(JSON.parse(await docker("inspect", "--format", "{{json .NetworkSettings.Networks}}", await app.container(service))))));
    expect(proxy!.filter((name) => server!.includes(name))).toEqual([`${app.project}_front`]);
    expect(proxy!.filter((name) => auth!.includes(name))).toEqual([`${app.project}_front`]);
    expect(proxy!.filter((name) => database!.includes(name))).toEqual([]);
    expect(database).toEqual([`${app.project}_back`]);
    expect((await docker("network", "inspect", "--format", "{{.Internal}}", `${app.project}_back`)).trim()).toBe("true");
  });

  it("the log holds nothing of a request made to fill it, nor of a player, also when the server or the sign-in program is away", async () => {
    await app.signedIn();
    const visitor = app.visitor();
    const asked = await visitor.start();
    const back = await app.discord.agree(asked);
    await app.send("https://localhost/sign-in", { method: "POST", headers: { "next-action": "MARKER".repeat(10) } });
    await app.send("https://localhost/sign-in", { method: "POST", headers: { "content-type": "multipart/form-data; boundary=MARKER" }, body: "MARKER" });
    const headers = { cookie: cookieOf(visitor), "user-agent": "MARKER" };
    await app.compose("stop server auth");
    for (const address of [`https://localhost${back}`, app.discord.back(asked)]) expect((await app.send(address, { headers })).status).toBe(502);
    await app.compose("up -d --wait");
    for (const query of ["state=MARKER&code=MARKER", "error=MARKER", "MARKER"]) await app.send(`https://localhost/auth/v1/callback?${query}`, { headers });
    const output = await app.compose("logs");
    expect(output).toContain("Next.js has started");
    expect(output).toMatch(/proxy.*"status":502|proxy.*connect: connection refused|proxy.*no such host|proxy.*"level":"error"/); // so there was a line to look at
    expect(output).not.toMatch(/MARKER|\?code=|remote_ip/i);
    expect(app.secretsIn(output)).toEqual([]);
  });

  it("when Next.js ends, the container ends and is started again", async () => {
    const container = await app.container("server");
    const since = String(Date.now() / 1000);
    // The image has no `ps` or `pkill`. Next.js gives itself another name than that of its file.
    const kill = `const fs = require("fs");
      const found = fs.readdirSync("/proc").filter((pid) => Number(pid) && Number(pid) !== process.pid && fs.readFileSync("/proc/" + pid + "/cmdline", "utf8").includes("next-server"));
      for (const pid of found) process.kill(pid, "SIGKILL");
      console.log(found.length);`;
    expect((await docker("exec", container, "env", "NODE_OPTIONS=", "node", "-e", kill)).trim()).toBe("1");
    await using events = new Program("docker", ["events", "--since", since, "--filter", `container=${container}`, "--filter", "type=container", "--format", "{{.Action}}"]);
    await events.line(/^die$[\s\S]*^start$/m);
    await app.compose("up -d --wait");
    expect(await app.container("server")).toBe(container);
    expect((await app.send("https://localhost/health")).status).toBe(200);
  });

  it("a stop takes less than 10 seconds while a sign-in waits for Discord", async () => {
    const visitor = app.visitor();
    const back = app.discord.back(await visitor.start(), { silent: true });
    await using discord = new Program("docker", ["logs", "--follow", await app.container("discord")]);
    const answer = app.send(back).then(() => undefined, () => undefined);
    await discord.line(/it does not answer/);
    const began = performance.now();
    await app.compose("stop");
    const took = performance.now() - began;
    expect(took).toBeLessThan(10_000);
    await answer;
    const codes = await Promise.all(["proxy", "server", "auth", "database"].map(async (service) =>
      `${service} ${(await docker("inspect", "--format", "{{.State.ExitCode}}", await app.container(service))).trim()}`));
    expect(codes).toEqual(["proxy 0", "server 0", "auth 0", "database 0"]); // none had to be ended by Docker
  });
});

describe("the reader's files", () => {
  const noise = randomBytes(5000); // nothing makes it smaller
  let folder: string; // both versions, as shared/reader-files.ts wants them

  beforeAll(async () => {
    folder = join(app.home, "reader");
    app.writeSettings();
    // The proxy comes first here, so it is the one that makes the volume. The server can write to it all the same.
    await app.compose("down --volumes");
    await app.compose("up -d --build --no-deps proxy");
    for (const version of ["v2", "v1"]) {
      const files = { ...oneOfEach(version), "noise.data": noise };
      makeVersion(folder, version, files);
      await app.compose("up -d --build --wait", app.withReader(version, files));
    }
  });

  /** What must be the same in the proxy's answer and in ours. */
  const COMPARED = ["content-type", "cache-control", "content-security-policy", "x-content-type-options"];

  async function both(url: string, { method = "GET", ...headers }: { method?: string } & Asked["headers"] = {}) {
    const [theirs, ours] = [await app.send(`https://localhost${url}`, { method, headers }), readerAnswer(folder, { method, url, headers: { host: "localhost", ...headers } })!];
    let content = Buffer.from(await theirs.arrayBuffer());
    const encoding = theirs.headers.get("content-encoding");
    if (encoding === "br") content = brotliDecompressSync(content);
    return {
      encoding, etag: theirs.headers.get("etag"),
      theirs: { status: theirs.status, headers: COMPARED.map((name) => theirs.headers.get(name)), content: content.toString("latin1") },
      ours: { status: ours.status, headers: COMPARED.map((name) => ours.headers[name] ?? null), content: ours.file && method !== "HEAD" ? readFileSync(ours.file, "latin1") : "" },
    };
  }

  it("each file is given out as shared/reader-files.ts does it, plain, and compressed to a browser that takes that", async () => {
    for (const version of ["v1", "v2"]) {
      for (const name of [...Object.keys(oneOfEach(version)), "noise.data"]) {
        const url = `/reader/${version}/${name}`;
        const plain = await both(url);
        expect(plain.theirs, url).toEqual(plain.ours);
        expect([plain.theirs.status, plain.encoding], url).toEqual([200, null]);
        const packed = await both(url, { "accept-encoding": "gzip, br" } as Asked["headers"]);
        expect(packed.theirs, url).toEqual(packed.ours);
        expect(packed.encoding, url).toBe(["noise.data", "code.wasm"].includes(name) ? null : "br");
      }
    }
    expect((await both("/reader/v1/worker.js")).theirs.headers).toEqual(["text/javascript; charset=utf-8", "no-cache",
      "default-src 'none'; script-src localhost/reader/v1/ 'wasm-unsafe-eval'; connect-src localhost/reader/v1/", "nosniff"]);
  });

  it("the frame for plugins has one policy and not two, also when the browser asks whether it is still right", async () => {
    const policy = "default-src 'none'; script-src 'unsafe-inline' blob: 'wasm-unsafe-eval'; worker-src blob:; frame-ancestors 'self'; sandbox allow-scripts"; // two would have a comma between them
    const { etag, theirs } = await both("/reader/v1/plugin-frame.html");
    expect(theirs.headers).toEqual(["text/html; charset=utf-8", "no-cache", policy, "nosniff"]);
    const again = await both("/reader/v1/plugin-frame.html", { "if-none-match": etag! });
    expect([again.theirs.status, again.theirs.headers[2]]).toEqual([304, policy]);
    expect((await app.headersByHttp2("/reader/v1/plugin-frame.html"))["content-security-policy"]).toBe(policy);
  });

  it("asked whether worker.js is still right, the proxy says so with the policy", async () => {
    const { etag } = await both("/reader/v1/worker.js");
    const { theirs } = await both("/reader/v1/worker.js", { "if-none-match": etag! });
    const [, ...headers] = theirs.headers; // a 304 needs no type
    expect([theirs.status, theirs.content, ...headers]).toEqual([304, "", "no-cache", expect.stringContaining("connect-src localhost/reader/v1/"), "nosniff"]);
  });

  it("everything else is the same 404 as that of shared/reader-files.ts, and never reaches Next.js", async () => {
    for (const url of REFUSED) {
      const { theirs, ours } = await both(url);
      expect(theirs, url).toEqual(ours);
      expect([theirs.status, theirs.headers[1]], url).toEqual([404, "no-store"]);
    }
    for (const method of ["POST", "PUT", "DELETE", "OPTIONS"]) {
      const { theirs, ours } = await both("/reader/v1/worker.js", { method });
      expect(theirs, method).toEqual(ours);
    }
    const { theirs, ours } = await both("/reader/v1/worker.js?x=/..%2f.br", { method: "HEAD" });
    expect(theirs).toEqual(ours);
    expect(theirs.status).toBe(200);
  });

  it("a browser, which speaks HTTP/2, gets the same", async () => {
    expect(await app.headersByHttp2("/reader/v1/worker.js")).toMatchObject({ ":status": 200, "cache-control": "no-cache",
      "content-security-policy": "default-src 'none'; script-src localhost/reader/v1/ 'wasm-unsafe-eval'; connect-src localhost/reader/v1/" });
    for (const url of ["/reader/v1/nothing.js", "/reader/v1/w%6frker.js", "/%72eader/v1/..%2f..%2fsign-out"]) {
      expect(await app.headersByHttp2(url), url).toMatchObject({ ":status": 404, "cache-control": "no-store" });
    }
  });

  it("what is not the reader's still reaches Next.js", async () => {
    // Caddy itself refuses an address that is no text, with 400.
    for (const url of NOT_THE_READERS.filter((url) => url !== "/%E0%A4%A")) expect((await app.send(`https://localhost${url}`)).headers.get("referrer-policy"), url).toBe("same-origin");
  });

  it("an image that is built without one holds none, also where an image with one was built before", async () => {
    const image = (await docker("build", "--quiet", "--target", "compressed", "--file", join(app.folder, "official-web-app/Dockerfile"), app.folder)).trim();
    try {
      expect(await docker("run", "--rm", image, "ls", "-A", "/app/reader")).toBe("");
    } finally {
      await docker("rmi", image);
    }
  });

  it("a page learns the version that the image holds", async () => {
    expect((await (await app.signedIn()).go("/")).html).toContain('\\"reader\\":\\"v1\\"');
  });

  it("the server's own user, whose number never changes, writes to the volume, and the proxy can only read it", async () => {
    const [server, proxy] = [await app.container("server"), await app.container("proxy")];
    expect((await docker("exec", server, "sh", "-c", "id -u; stat -c %u /var/lib/leafpeek-reader /var/lib/leafpeek-reader/.started")).trim().split("\n")).toEqual(["10001", "10001", "10001"]);
    await expect(docker("exec", proxy, "touch", "/srv/reader/v1/worker.js")).rejects.toThrow(/Read-only file system/);
    expect(JSON.parse(await docker("exec", proxy, "cat", "/srv/reader/.started"))).toEqual(["v1", "v2"]);
  });
});

describe("what reaches the server through the proxy", () => {
  const forged = { "x-forwarded-for": "9.9.9.9", "x-forwarded-host": "evil.example", "x-forwarded-proto": "http", forwarded: "for=9.9.9.9", "x-real-ip": "9.9.9.9" };

  it("is Caddy's own X-Forwarded-For from its fixed address, also after everything was taken down and got other addresses", async () => {
    const TEST_MORE = app.write("headers.json", JSON.stringify({ services: { server: { command: ["node", "/test/headers.mjs"], volumes: [`${fileURLToPath(new URL("headers.mjs", import.meta.url))}:/test/headers.mjs:ro`] } } }));
    for (const [network, settings] of [["172.31.250", {}], ["10.213.77", { LEAFPEEK_NETWORK: "10.213.77" }]] as const) {
      app.writeSettings(settings);
      await app.compose("up -d --wait", { TEST_MORE });
      const { headers, from } = await (await app.send("https://localhost/", { headers: forged })).json() as { headers: Record<string, string>; from: string };
      expect(from).toBe(`${network}.2`);
      expect(headers["x-forwarded-for"]).toMatch(/^[\d.]+$/);
      expect(headers["x-forwarded-for"]).not.toBe("9.9.9.9");
      expect(headers).toMatchObject({ "x-forwarded-host": "localhost", "x-forwarded-proto": "https", host: "localhost" });
      expect(headers).not.toHaveProperty("forwarded");
      expect(headers).not.toHaveProperty("x-real-ip");
      await app.compose("down", { TEST_MORE });
    }
  });
});
