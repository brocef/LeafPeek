// What the database and browser tests need, once for a run: Postgres, Supabase's sign-in program, both as compose.dev.yaml has them, and a made-up Discord. They have names of
// their own and free ports, and are removed at the end, also when the run is killed (container/keep.ts). The files share the one sign-in program and its database, so each makes players
// of its own. For its own tables, each makes a database of its own (database.ts).
import { randomBytes } from "node:crypto";
import { mkdtempSync, realpathSync, writeFileSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import type { TestProject } from "vitest/node";
import { makeCertificate } from "./certificate.ts";
import { Program, runFile } from "./program.ts";
import { GOOD } from "./settings.ts";

declare module "vitest" {
  interface ProvidedContext {
    /** The address of a database in the run's Postgres, as its owner. */
    postgres: string;
    /** The address of the sign-in program. */
    auth: string;
  }
}

/** A made-up Discord for the sign-in program of a Compose file, as another file for Compose. The two meet in a network of their own.
 * @param folder of the test. The certificate is made there
 * @param networks those in which the sign-in program is besides
 * @param more settings of the sign-in program */
export function discordFor(folder: string, networks: string[], more: Record<string, string> = {}): object {
  const certificate = join(folder, "certificate");
  makeCertificate("discord.com", certificate);
  return {
    services: {
      auth: {
        environment: { SSL_CERT_FILE: "/certificate/cert.pem", ...more },
        volumes: [`${certificate}/cert.pem:/certificate/cert.pem:ro`],
        networks: [...networks, "discord"],
        depends_on: { discord: { condition: "service_healthy" } },
      },
      discord: {
        image: "node:24.24.0-trixie-slim",
        init: true,
        command: ["node", "/test/made-up-discord.mjs"],
        volumes: [`${certificate}:/certificate:ro`, `${fileURLToPath(new URL("made-up-discord.mjs", import.meta.url))}:/test/made-up-discord.mjs:ro`],
        networks: { discord: { aliases: ["discord.com"] } },
        healthcheck: {
          test: ["CMD", "node", "-e", "require('net').connect(443).on('connect', () => process.exit(0)).on('error', () => process.exit(1))"],
          start_period: "60s", start_interval: "200ms",
        },
      },
    },
    networks: { discord: {} },
  };
}

export default async function setup(project: TestProject): Promise<() => Promise<void>> {
  const name = `leafpeek-test-${randomBytes(6).toString("hex")}`;
  const home = realpathSync(mkdtempSync(join(tmpdir(), "leafpeek-test-")));
  const { DOCKER_HOST, DOCKER_CONFIG = join(homedir(), ".docker") } = process.env;
  const keeper = runFile("test/container/keep.ts", { DOCKER_HOST }, name, home);
  const docker = async (...args: string[]): Promise<string> => {
    await using program = new Program("docker", args, { DOCKER_HOST, DOCKER_CONFIG, DISCORD_CLIENT_ID: GOOD.DISCORD_CLIENT_ID, DISCORD_CLIENT_SECRET: GOOD.DISCORD_CLIENT_SECRET });
    const code = await program.ended.catch(() => "no such program");
    if (code !== 0) throw new Error(`These tests need Docker running. \`docker ${args.slice(-4).join(" ")}\` ended with ${code}:\n${program.output.slice(-3000)}`);
    return program.output.trim();
  };
  try {
    // As the site of the tests has it: the browser reaches the sign-in program through what stands before the app (browser/front.ts).
    writeFileSync(join(home, "discord.json"), JSON.stringify(discordFor(home, ["default"], {
      GOTRUE_SITE_URL: `${GOOD.LEAFPEEK_ADDRESS}/sign-in/end`, GOTRUE_EXTERNAL_DISCORD_REDIRECT_URI: `${GOOD.LEAFPEEK_ADDRESS}/auth/v1/callback`,
    })));
    // JSON has no way to say that these ports take the place of the others.
    writeFileSync(join(home, "ports.yaml"), ["services:", "  database:", '    command: ["postgres", "-c", "fsync=off"]', '    ports: !override ["127.0.0.1::5432"]',
      "  auth:", '    ports: !override ["127.0.0.1::9999"]', ""].join("\n"));
    const compose = (...args: string[]) => docker("compose", "-p", name, "-f", "compose.dev.yaml", "-f", join(home, "discord.json"), "-f", join(home, "ports.yaml"), ...args);
    await compose("up", "-d", "--wait");
    const [database, auth] = await Promise.all([compose("port", "database", "5432"), compose("port", "auth", "9999")].map(async (port) => (await port).split(":").at(-1)));
    project.provide("postgres", `postgres://postgres:only-for-development@localhost:${database}/leafpeek`);
    project.provide("auth", `http://localhost:${auth}`);
  } catch (error) {
    await keeper.endInput();
    throw error;
  }
  return () => keeper.endInput();
}
