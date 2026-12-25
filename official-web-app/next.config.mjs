// This folder is the app's root. Naming it keeps Next.js from taking the repository's root, one folder up, for the library's
// lock file there.
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { PHASE_DEVELOPMENT_SERVER } from "next/constants.js";
import { FORM, rulesFor } from "./shared/reader-files.ts";

const root = dirname(fileURLToPath(import.meta.url));

// With no-referrer, the sign-in form's Origin would read "null" and sign-in would be refused. Only our own pages may ask to share a window,
// and to reach a program on the player's computer, as LeafPeek's overlay is (app/(player)/overlay.ts). Nobody may ask for the home network.
// The pages' policy for scripts and all else that they load is another one for each answer, so proxy.ts adds it.
const headers = [
  { key: "Permissions-Policy", value: "display-capture=(self), camera=(), microphone=(), geolocation=(), loopback-network=(self), local-network=()" },
  { key: "Cross-Origin-Opener-Policy", value: "same-origin" },
  { key: "Referrer-Policy", value: "same-origin" },
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "Cache-Control", value: "no-store" },
];

// The files that are a page or a route. Two endings are routes only in development, so that a build never holds them: .reader.ts, the reader's
// files (app/reader), and .dev.ts, signing in with a name alone (app/sign-in/name), which needs its setting too.
const files = (phase) => ["ts", "tsx", ...(phase !== PHASE_DEVELOPMENT_SERVER ? [] : ["reader.ts", ...(process.env.LEAFPEEK_NAME_SIGN_IN ? ["dev.ts"] : [])])];

export default (phase) => ({
  pageExtensions: files(phase),
  turbopack: { root },
  outputFileTracingRoot: root,
  poweredByHeader: false,
  images: { unoptimized: true },
  // The sign of Next.js's development tools stands at the bottom left by itself, over the player's name.
  devIndicators: { position: "bottom-right" },
  // Else `next dev` writes an AGENTS.md of its own into this folder. The repository's own holds for it too.
  agentRules: false,
  experimental: { agentUpgrade: false },
  // `next dev` prints each request with its whole address. The end of a sign-in holds a one-time code, which belongs in no output.
  logging: { incomingRequests: { ignore: [/^\/sign-in\/end/] } },
  // Everything but the build's own files, which hold nothing about a player, and the reader's, which have headers of their own: in development from
  // their route, and on Vercel from the rules that follow here. public/reader/ is there only when the official site is built.
  headers: async () => (phase === PHASE_DEVELOPMENT_SERVER ? [{ source: "/((?!_next/static/|reader/).*)", headers }]
    : [{ source: `/((?!_next/static/|${FORM}).*)`, headers }, ...rulesFor(join(root, "public", "reader"), process.env.LEAFPEEK_ADDRESS)]),
});
