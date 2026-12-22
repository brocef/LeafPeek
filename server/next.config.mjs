// The workspace's root is the repository's root, one folder up. Naming it keeps a build in a Git worktree from taking the main
// checkout's lock file as its root.
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");

// Without https://discord.com in form-action, Chrome blocks the redirect after the sign-in form. With no-referrer, the form's
// Origin would read "null" and sign-in would be refused.
const headers = [
  { key: "Content-Security-Policy", value: "frame-ancestors 'none'; base-uri 'none'; object-src 'none'; form-action 'self' https://discord.com" },
  { key: "Referrer-Policy", value: "same-origin" },
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "Cache-Control", value: "no-store" },
];

export default {
  turbopack: { root },
  outputFileTracingRoot: root,
  poweredByHeader: false,
  images: { unoptimized: true },
  // Else `next dev` writes an AGENTS.md of its own into this folder. The repository's own holds for it too.
  agentRules: false,
  experimental: { agentUpgrade: false },
  // Everything but the build's own files, which hold nothing about a player.
  headers: async () => [{ source: "/((?!_next/static/).*)", headers }],
};
