// Runs before all else in Docker, and only looks at the settings: wrong ones end it with a sentence for each. Postgres keeps the
// password it is first started with, so a bad one must be refused before that.
import { startSettings } from "../shared/development.ts";
import { orStop } from "../shared/start.ts";

await orStop(() => startSettings(process.env));
