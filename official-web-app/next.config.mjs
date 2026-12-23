// This folder is the app's root. Naming it keeps Next.js from taking the repository's root, one folder up, for the library's
// lock file there.
import { dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { PHASE_DEVELOPMENT_SERVER } from "next/constants.js";

const root = dirname(fileURLToPath(import.meta.url));

// With no-referrer, the sign-in form's Origin would read "null" and sign-in would be refused. Only our own pages may ask to share a window.
// The pages' policy for scripts and all else that they load is another one for each answer, so proxy.ts adds it.
const headers = [
  { key: "Permissions-Policy", value: "display-capture=(self), camera=(), microphone=(), geolocation=()" },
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
  // `next dev` prints each request with its whole address. Discord's answer holds a one-time code, which belongs in no output.
  logging: { incomingRequests: { ignore: [/^\/api\/auth\/callback\//] } },
  // Everything but the build's own files, which hold nothing about a player, and in development the reader's, which have headers of their own.
  headers: async () => [{ source: `/((?!_next/static/${phase === PHASE_DEVELOPMENT_SERVER ? "|reader/" : ""}).*)`, headers }],
});
