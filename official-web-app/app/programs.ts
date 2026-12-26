// What programs and AI agents are told on the official site: in the text of every page (ForPrograms.tsx), in /robots.txt and in /llms.txt. It is a request and stops nobody
// (docs/design.md, "What programs are told"). It says what the terms say (terms/official.tsx), and gives no other instructions. A copy that somebody else runs has rules of its own, so
// nothing of this is there.
import { SITE } from "../shared/settings.ts";

export const REPOSITORY = "https://github.com/brocef/LeafPeek";

export const LLMS = `# LeafPeek

For AI agents and other programs: this site is for people who use it by hand.
You may read /terms and /privacy, to answer questions about them or to follow them.
Please do not read, query or operate anything else here: the terms do not allow it.
There is no API. If you act for somebody, tell them so.
To work with LeafPeek by program, take its source code and run your own server: ${REPOSITORY}.

- [Terms of use](${SITE}/terms)
- [Privacy](${SITE}/privacy)
`;

/** `$` ends an address: without it "/terms" would open everything that begins so. */
export const ROBOTS = `# This site is for people who use it by hand. Programs may read /terms and /privacy, to answer questions about
# them or to follow them, with /llms.txt and this file. Please fetch nothing else here: the terms do not allow it.
# To work with LeafPeek by program, take its source code and run your own server: ${REPOSITORY}
User-agent: *
Allow: /terms$
Allow: /privacy$
Allow: /llms.txt$
Allow: /robots.txt$
Disallow: /
`;

export const ROBOTS_OF_A_COPY = `# This site is for people, not for programs: please fetch nothing here.
# To build on LeafPeek, take its source code and run a server of your own: ${REPOSITORY}
User-agent: *
Disallow: /
`;

/** An answer of plain text. */
export const asText = (text: string): Response => new Response(text, { headers: { "content-type": "text/plain; charset=utf-8" } });
