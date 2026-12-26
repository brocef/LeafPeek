import { Table, type Given, type Text } from "../Agreement.tsx";
import { InYourBrowser, NOTHING_SENT } from "./shared.tsx";

// The Privacy Policy of the official site: the whole text, so that another wording goes in here alone. What is said must be true for the code that goes online with it, and for what
// Vercel and Supabase keep (docs/design.md, "The Privacy Policy"). The tests kept.test.ts fail when something more is kept; whoever changes this text for that sets the day too.
//
// It is number 0 (shared/agreement.ts). The next wording gets a file of its own, versions/1.tsx, which shares no words with another file, as this one does with shared.tsx.
// These tests read this text: test/database/privacy.test.ts, test/browser/official.test.ts (its table) and test/plain/schedule.test.ts (for how long a picture is kept). `npm run site -- deploy` reads
// no words of it, only two marks (scripts/site/ask.ts).
const DAY = "26 December 2026";

export const privacy = ({ contact, dataHere }: Given): Text => ({
  above: <p>LeafPeek is a small hobby project. This page says what this site knows about you, and how you get rid of it. Its makers wrote it, not a lawyer. Last changed: {DAY}.</p>,
  parts: [
    { title: "In short", body: (
      <>
        <ul>
          {NOTHING_SENT}
          <li><b>We keep who you are at Discord,</b> so that you can sign in. We do not ask Discord for your e-mail address, and there is no password.</li>
          <li><b>No advertising, no visitor statistics, no scripts of other companies in our pages.</b> We sell nothing about you.</li>
        </ul>
      </>
    ) },
    { title: "What we keep about your account", body: (
      <>
        <Table heads={["What", "What for", "Until"]} rows={[
          [
            <>Your Discord id, username, display name, and the address of your Discord picture</>,
            <>To know you again, and to show your name</>,
            <>your account is deleted</>,
          ],
          [
            <>When your account was made, and when you last signed in</>,
            <>Comes with the sign-in</>,
            <>your account is deleted</>,
          ],
          [
            <>Once we ask you to agree to our Terms of Service: which version of them you agreed to, which version of this page you ticked to have read, and when</>,
            <>To be able to show it</>,
            <>your account is deleted</>,
          ],
          [
            <>For each browser that you are signed in with: since when, when that was last renewed, and the internet address you had then. It is renewed about once an hour while you use LeafPeek</>,
            <>To keep you signed in, and to end it when you say so</>,
            <>you sign out there or everywhere, or your account is deleted</>,
          ],
          [
            <>What you send us with &quot;Report a problem or suggest something&quot;: your words, when you sent them, what became of it, and whether it had a picture. With a problem also the details that the page shows you before you send:
              versions, your browser, how far sharing had got and what stopped it, sizes, places and speed of the pictures, your character&apos;s level, job, EXP, HP, MP and map, whether its name was read, your
              settings, which plugins are on, which part of LeafPeek failed, and a mark that an AI assistant may read it. These details hold no character&apos;s name; what you write yourself, we keep as you wrote it</>,
            <>To find the fault, and to show you what becomes of it</>,
            <>your account is deleted</>,
          ],
          [
            <>A picture of the game that you add to a problem report. You see it before you send it. LeafPeek covers what it does not know to be harmless; what you uncover, and a name that you leave in it, we get</>,
            <>To find the fault</>,
            <>the report is dealt with, after 28 days at the most, or you delete it or your account. If the site stands still for longer, it goes as soon as the site runs again. A copy that we saved to look at it goes
              when we next look at the reports</>,
          ],
        ]} />
        <ul>
          <li><b>An account without an answer stays.</b> Once we ask you to agree, your account exists before you have answered, and until then you can use nothing with it. If you close the page, we ask again at your next visit. You can
            also delete the account there, with &quot;No, delete my account&quot;, or ask us to delete it.</li>
          <li><b>If you only delete the cookies,</b> or sign out while the sign-in is not answering, our entry for that browser stays. &quot;Sign out everywhere&quot; in your profile removes all of them.</li>
          <li><b>If you break off a sign-in</b> after Discord has sent you back, a note of it stays for a day or somewhat longer. It holds your account&apos;s number, and passes from Discord with which
            one can only ask who you are.</li>
          <li><b>Discord tells a few more things,</b> such as your language. They are not kept. Your picture is not shown, and your browser does not load it.</li>
        </ul>
      </>
    ) },
    { title: "Where, and who can see it", body: (
      <>
        <ul>
          <li><b>Mostly in the USA.</b> Two companies run the site for us. <a href="https://supabase.com">Supabase</a> keeps the accounts and what you send us, in Oregon. Our program runs at <a href="https://vercel.com">Vercel</a>,
            in Oregon too. Your requests reach it through one of Vercel&apos;s computers near you, which can be in another country.</li>
          <li><b>Whoever runs LeafPeek</b> can see all of the above. No other player can.</li>
          <li><b>Discord</b> learns that you sign in to LeafPeek, and when. A message there can also tell us that something new was sent to us: how many problems and ideas, and nothing of who sent them or what they
            say.</li>
          <li><b>An AI assistant from Anthropic</b> may read the problems that you report, to help us find the fault. It gets your words, the details that went with them, the picture if you added one, and when you sent them, and nothing else
            of your account. Anthropic thereby receives them. Here is <a href="https://www.anthropic.com/legal/privacy">Anthropic&apos;s privacy policy</a>. How long Anthropic keeps them, we do not know. An idea that you suggest is not given to it.</li>
          <li><b>This holds only for problems sent since this page and the form have said so.</b> Each of those carries a mark, which counts for its picture too. What was sent before has none, and we do not give it to the assistant.</li>
          <li><b>We give it to nobody else,</b> unless a law forces us to.</li>
        </ul>
      </>
    ) },
    { title: "Logs", body: (
      <>
        <ul>
          <li>Both companies write down the requests that reach them: the time, the page, the internet address and the kind of browser. Vercel also works out your country and your internet provider from the
            address.</li>
          <li>When you sign in or out, and about once an hour while you use LeafPeek, Supabase writes down your account&apos;s number and your Discord username.</li>
          <li>An open page asks our site every few minutes whether you are still signed in. So the logs also show when you had LeafPeek open, and Supabase can write
            down your account&apos;s number each time.</li>
          <li>We can look at these logs for about a day. We use them only to find faults and to stop attacks.</li>
          <li>Vercel and Supabase may keep some of it longer for themselves. We do not know how long. <a href="https://vercel.com/legal/privacy-policy">Vercel&apos;s own notice</a> says a little about it.</li>
          <li>If a visit looks like an attack, Vercel may first show a page of its own that checks your browser.</li>
        </ul>
      </>
    ) },
    { title: "In your browser", body: <InYourBrowser dataHere={dataHere} /> },
    { title: "How to delete it", body: (
      <>
        <ul>
          <li><b>Your account:</b> Profile &gt; &quot;Delete my account&quot;. It goes at once, with all that we keep about it, and so does what LeafPeek keeps in that browser.
            Only a copy of a picture that we saved to look at it can stay until we next look at the reports.
            In your other browsers it stays until you delete it there. Only the note of a sign-in that you broke off stays, for a day or somewhat longer. In the logs
            above we can still find you for about a day. What the AI assistant
            has read of your reports by then, we cannot take back.</li>
          <li><b>Your account, when we ask you to agree to our Terms of Service:</b> &quot;No, delete my account&quot; on that page deletes the same, but not what LeafPeek keeps in the browser. For that there is the button above, under &quot;In your browser&quot;.</li>
          <li><b>A picture that you sent:</b> Profile &gt; &quot;What you sent&quot; &gt; &quot;Delete the picture&quot;. The report stays and takes no other picture. A copy that we saved can stay too, until we next look at the reports. What the AI assistant has seen by then, we cannot take back.</li>
          <li><b>Only what is in this browser:</b> the button above, under &quot;In your browser&quot;, also without signing in. It takes what LeafPeek keeps of every player there, and the overlay&apos;s key. For yours alone, and the key: Profile &gt; &quot;Delete my data in
            this browser, and sign out&quot;. The cookies go when you sign out, but for one with a random number that names nobody, and those of a sign-in that you
            cancelled at Discord.</li>
          <li><b>Only the overlay&apos;s key:</b> &quot;Overlay on the game&quot;, at the foot of the side bar &gt; &quot;Forget the overlay&quot;. LeafPeek on your computer keeps its own.</li>
          <li><b>At Discord:</b> User Settings &gt; Authorized Apps, and take LeafPeek away. We cannot do that for you.</li>
          <li><b>Copies:</b> we make no backups today, so nothing comes back.</li>
        </ul>
      </>
    ) },
    { title: "Questions", body: (
      <>
        <p>Write to {contact}: also when you want to know what we keep about you, want it put right, or do not agree with something here. We keep your message and your address.</p>
        <p>When this page changes in something that matters, the day at the top changes. Earlier versions are in <a href="https://github.com/brocef/LeafPeek">LeafPeek&apos;s public repository</a>.</p>
      </>
    ) },
  ],
});
