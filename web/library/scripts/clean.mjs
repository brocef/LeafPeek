// Empties dist/ before a build, so a source module that was removed leaves no compiled module behind.
import { rmSync } from "node:fs";

rmSync(new URL("../dist", import.meta.url), { recursive: true, force: true });
