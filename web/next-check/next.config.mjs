// The workspace's root is the repository's root, two folders up. Naming it keeps a build in a Git worktree from taking the main
// checkout's lock file as its root.
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..", "..");

export default {
  turbopack: { root },
  outputFileTracingRoot: root,
};
