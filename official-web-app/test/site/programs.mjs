// A stand-in for `vercel`, `npm` and the tool that makes the reader, for the tests of `npm run site`. It writes down each call, does what the real one leaves behind on the disk, and
// fails or misbehaves where the test's plan.json says so. It never asks anything of another computer.
import { appendFileSync, copyFileSync, cpSync, existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { basename, dirname, join } from "node:path";
import { LLMS, ROBOTS } from "../../app/programs.ts";
import { readerAnswer } from "../../shared/reader-files.ts";
import { allSet } from "../firewall.ts";

const [program, ...args] = process.argv.slice(2);
const place = process.env.STAND_IN;
const plan = JSON.parse(readFileSync(join(place, "plan.json"), "utf8"));
const step = program === "node" ? "reader" : program !== "vercel" ? program : args[0] === "api" ? `api ${args[1].match(/\/(domains|env)\?/)?.[1] ?? args[1].split("/")[2]}` : args[0];
const after = (name) => args[args.indexOf(name) + 1];
const put = (path, text) => { mkdirSync(dirname(path), { recursive: true }); writeFileSync(path, text); };

const input = args[0] === "env" ? readFileSync(0, "utf8") : undefined;
const settings = Object.keys(process.env).filter((name) => /^(LEAFPEEK|SUPABASE|DISCORD)_/.test(name));
appendFileSync(join(place, "calls"), `${JSON.stringify({ step, args, input, settings })}\n`);
if (plan.failAt === step) {
  process.stderr.write(`made-up failure of ${step}\n`);
  process.exit(3);
}

/** What the real one sends: the result, and the files that its functions name. */
function sendUp() {
  cpSync(".vercel/output", join(place, "up"), { recursive: true });
  const { filePathMap } = JSON.parse(readFileSync(".vercel/output/functions/index.func/.vc-config.json", "utf8"));
  for (const path of Object.values(filePathMap)) copyFileSync(path, join(place, "up", basename(path)));
}

const policy = (reader) => ({ "content-security-policy": `${reader && `frame-src leafpeek.app/reader/${reader}/plugin-frame.html; `}frame-ancestors 'none'`, "cache-control": "no-store" });
/** The sign-in page with the time from which on accounts are asked to agree, or without one. */
const signIn = (since, reader = "v1") => ({ status: 200, headers: policy(reader), body: `<p class="lp-card-text"${since ? ` data-agreement-since="${since}"` : ""}>page</p>` });
/** An official text, with words about whom to write to as the lawyer's drafts have them. */
const agreement = (number) => ({ status: 200, body: `<nav aria-label="Contents" data-version="${number}"></nav><h2>14. Contact</h2><p><a href="mailto:privacy@example.org" data-contact="true">privacy@example.org</a></p>` });

/** The answer to one request, as the app gives it. `plan.online`: that of the sign-in page which the domain has before it moves; `plan.after`: answers at the domain once it has moved. */
function answer(address) {
  const { origin } = new URL(address);
  const path = address.slice(origin.length);
  const atDomain = origin === "https://leafpeek.app", hasMoved = existsSync(join(place, "moved"));
  if (atDomain && !hasMoved && path === "/sign-in") return plan.online ?? signIn();
  if (atDomain && hasMoved && plan.after?.[path]) return plan.after[path];
  if (plan.answers?.[path]) return plan.answers[path];
  const version = readFileSync(join(place, "version"), "utf8");
  if (path === "/health") return { status: 200, body: "ok" };
  if (path === "/news") return { status: 401, headers: { "leafpeek-news": JSON.stringify({ account: null, version }) } };
  if (path === "/sign-out") return args.includes("account=x") && args.includes("Origin: https://leafpeek.app") ? { status: 303, headers: { location: "/sign-in" } } : { status: 403 };
  if (path === "/privacy" || path === "/terms") return agreement(plan.numbers ?? 0);
  if (path === "/robots.txt") return { status: 200, body: ROBOTS };
  if (path === "/llms.txt") return { status: 200, body: LLMS };
  if (path === "/sign-in") return signIn(readFileSync(join(place, "since"), "utf8"), readFileSync(join(place, "reader"), "utf8"));
  const { status, headers, file } = readerAnswer("public/reader", { url: path, headers: { host: "leafpeek.app" } });
  // Vercel names the letters' encoding for JSON too, though our rule does not.
  const type = headers["content-type"] === "application/json" && { "content-type": "application/json; charset=utf-8" };
  return { status, headers: { ...headers, ...type, etag: "another" }, body: file && readFileSync(file) };
}

const does = {
  reader: () => { for (const [name, text] of Object.entries({ ...(plan.noWorker ? {} : { "worker.js": plan.worker ?? "work" }), "packages.json": "{}", "python.wasm": "wasm", ...Object.fromEntries((plan.moreFiles ?? []).map((name) => [name, name])) })) put(join(after("--to"), plan.reader ?? "v1", name), text); },
  "--version": () => console.log(plan.version ?? "69.9.0"),
  pull: () => {
    put(".vercel/project.json", JSON.stringify({ settings: { rootDirectory: plan.rootDirectory ?? null } }));
    put(".vercel/.env.production.local", "SUPABASE_SECRET_KEY=MARKER\n");
  },
  build: () => {
    for (const [name, text] of Object.entries({ BUILD_ID: "random", "static/a.js": "a", "routes-manifest.json": '{"headers":[]}' })) put(join(".next", name), text);
    cpSync("public", ".vercel/output/static", { recursive: true });
    if (plan.beside) put(".vercel/output/static/debug/worker.js", plan.beside);
    for (const name of plan.alsoThere ?? []) put(name, "MARKER");
    // As the real one does: every file whose name begins with .env goes into each function.
    const files = readdirSync(".").filter((name) => name.startsWith(".env") || plan.alsoThere?.includes(name));
    put(".vercel/output/functions/index.func/.vc-config.json", JSON.stringify({ filePathMap: Object.fromEntries(files.map((name) => [name, name])) }));
  },
  deploy: () => {
    sendUp();
    writeFileSync(join(place, "version"), args.find((one) => one.startsWith("LEAFPEEK_VERSION=")).split("=")[1]);
    writeFileSync(join(place, "reader"), args.find((one) => one.startsWith("LEAFPEEK_READER_VERSION="))?.split("=")[1] ?? "");
    writeFileSync(join(place, "since"), args.find((one) => one.startsWith("LEAFPEEK_AGREEMENT_SINCE="))?.split("=")[1] ?? "");
    console.log(JSON.stringify({ url: "https://new-one.vercel.app", inspectorUrl: "https://vercel.com/x" }));
  },
  promote: () => writeFileSync(join(place, "moved"), ""),
  curl: () => {
    const { status, headers = {}, body = "" } = answer(args[1]);
    writeFileSync(after("--dump-header"), `HTTP/2 ${status} \r\n${Object.entries(headers).map(([name, value]) => `${name}: ${value}\r\n`).join("")}\r\n`);
    writeFileSync(after("--output"), body);
    process.stderr.write("MARKER: the secret of vercel curl\n");
  },
  "api projects": () => console.log(plan.project ?? JSON.stringify({ ssoProtection: { deploymentType: plan.protection ?? "all" }, protectionBypass: { MARKER: {} } })),
  "api domains": () => console.log(JSON.stringify({ domains: ["www.leafpeek.app", "leafpeek.app", "leafpeek-site.vercel.app"].map((name) => ({ name })) })),
  "api env": () => console.log(JSON.stringify({ envs: (plan.atVercel ?? ["SUPABASE_URL", "LEAFPEEK_CONTACT"]).map((key) => ({ key, target: ["production"], value: "MARKER" })) })),
  "api security": () => console.log(plan.firewall ?? JSON.stringify(allSet())),
  "api deployments": () => console.log(JSON.stringify({ url: "old-one.vercel.app" })),
};
if (program === "npm" && !existsSync("package.json")) process.exit(4);
does[step]?.();
