export const dynamic = "force-dynamic";

/** What crawlers are asked, on the official site and on a copy alike. It stops no program that does not ask. */
const TEXT = `# This site is for people, not for programs: please fetch nothing here.
# Its terms of use are at /terms.
# To build on LeafPeek, take its source code and run a server of your own: https://github.com/brocef/LeafPeek
User-agent: *
Disallow: /
`;

export const GET = (): Response => new Response(TEXT, { headers: { "content-type": "text/plain; charset=utf-8" } });
