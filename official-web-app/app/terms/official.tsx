import type { Given, Text } from "../Agreement.tsx";

// The terms of the official site: the whole text, and nothing else, so that another wording goes in here alone. What is said must be true for the code that goes online with it, and for
// how the site is run (docs/design.md, "The Terms of Service"). Whoever changes the text in something that matters sets the day too.
//
// It is number 0 (shared/agreement.ts). The next wording gets a file of its own, versions/1.tsx, which shares no words with another file.
// These tests read this text: test/database/privacy.test.ts and test/browser/official.test.ts. `npm run site -- deploy` reads no words of it, only two marks (scripts/site/ask.ts).
const DAY = "26 December 2026";

export const terms = ({ contact }: Given): Text => ({
  above: <p>LeafPeek is a small hobby project, and this site is free. These are the rules for using it. Its makers wrote them, not a lawyer. Last changed: {DAY}.</p>,
  parts: [
    { title: "This site is for people", body: (
      <>
        <p>Use it yourself, by hand, in a web browser.</p>
      </>
    ) },
    { title: "No bots, scripts or scraping", body: (
      <>
        <ul>
          <li><b>Do not let a program use this site for you:</b> no bots, no scrapers or crawlers, no scripts that sign in, click, or ask our addresses for data, and no collecting of its pages or files by a
            program. This also holds for AI assistants and agents that act on their own.</li>
          <li><b>What LeafPeek&apos;s own pages do by themselves</b> while you have them open is fine. So are the ordinary helps of a browser, such as a screen reader, a password manager or a translation.</li>
          <li><b>Programs may read this page,</b> the <a href="/privacy">Privacy Policy</a>, <code>/robots.txt</code> and <code>/llms.txt</code>, to answer questions about them or to follow them. They may read nothing else
            here.</li>
          <li><b>If you want to do something else,</b> ask us first: {contact}.</li>
        </ul>
      </>
    ) },
    { title: "There is no interface for other programs", body: (
      <>
        <ul>
          <li><b>We offer no API.</b> The addresses that our pages use are for our pages alone. They can change or disappear at any time without notice.</li>
          <li><b>If you want to build on LeafPeek,</b> take its source code and run it on your own computer or server: <a href="https://github.com/brocef/LeafPeek">LeafPeek&apos;s public repository</a>. Its licence
            says what you may do with it. These terms are about this site, and take nothing away from that licence.</li>
        </ul>
      </>
    ) },
    { title: "What we do about it", body: (
      <>
        <p>For some of what this site gives out, we limit how often one internet address may ask. We may block an address, or close an account, that breaks these rules.</p>
      </>
    ) },
    { title: "No promises", body: (
      <>
        <p>The site can be slow, wrong, away or gone for good. We give no guarantee for it.</p>
      </>
    ) },
    { title: "Questions", body: (
      <>
        <p>Write to {contact}.</p>
        <p>When these terms change in something that matters, the day at the top changes. Earlier versions are in <a href="https://github.com/brocef/LeafPeek">LeafPeek&apos;s public repository</a>.</p>
      </>
    ) },
  ],
});
