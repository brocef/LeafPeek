import { Fragment } from "react";
import { Card } from "../TextPage.tsx";
import { DataHere } from "./DataHere.tsx";

// What is said here must be true for the code that goes online with it, and for what Vercel and Supabase keep (docs/design.md, "The privacy notice").
// The tests kept.test.ts fail when something more is kept; whoever changes this text for that sets the day too.
const CHANGED = "25 December 2026";

type Given = { contact: string | undefined };

/** Whom to write to: one address, or either of two. */
const Contact = ({ contact }: { contact: string }) => contact.split(",").map((one, index) => (
  <Fragment key={one}>{index > 0 && " or "}<a href={one.startsWith("https://") ? one : `mailto:${one}`}>{one}</a></Fragment>
));

const NOTHING_SENT = <li><b>Your browser reads the game itself.</b> No picture of the game is sent to this site, unless you add one to a problem report. Nothing that is read from it is sent either, unless you report a problem.</li>;

/** What lies in the player's own browser: the same on every copy of the app. */
const InYourBrowser = () => (
  <Card title="In your browser">
    <ul>
      <li><b>Cookies</b> whose names begin with <code>__Host-leafpeek</code>. They keep you signed in, and serve nothing else. They hold the facts about your account that this page names, and the passes that
        keep you signed in. No script can read them. They go from this browser when you sign out, or about 400 days after your last visit. You stay signed in for about 400 days at
        most. One cookie stays after you sign out, with a random number that names nobody. It says which sign-in in this browser is the newest, and goes about 400 days after it. If you press
        &quot;Sign in&quot; and then cancel at Discord, the cookies of that attempt stay for up to 400 days, or until you sign in.</li>
      <li><b>What LeafPeek keeps for you:</b> your settings, the shops that you looked at, with prices and the names of their sellers, and your sessions. It stays on your computer when you sign out, until you
        or the browser delete it. We never get it.</li>
      <li><b>Whoever uses the same browser on your computer can read it,</b> also when you are signed out.</li>
      <li><b>For each player who used LeafPeek here,</b> a mark that it keeps something, so that it can tell you when the browser has deleted it.</li>
      <li><b>For each player who has chosen it here,</b> how long LeafPeek waits before it takes a picture for a problem report, and whether it plays a sound then.</li>
      <li><b>If you use LeafPeek&apos;s overlay on the game,</b> a key by which this browser and the overlay on your computer know each other. We never get it. What the overlay draws goes to it from your
        browser, on your computer, and not over the internet.</li>
      <li><b>A log that you save</b> is a file on your computer. It can hold names from the game. Look at it before you give it to somebody.</li>
    </ul>
    <DataHere />
    <noscript><p>To see here what is kept, and to delete it, switch JavaScript on. Your browser&apos;s settings can delete the data of this site too.</p></noscript>
  </Card>
);

/** The notice of the official site. */
function Official({ contact }: Given) {
  const us = contact ? <Contact contact={contact} /> : "whoever gave you this address";
  return (
    <>
      <p>LeafPeek is a small hobby project. This page says what this site knows about you, and how you get rid of it. Its makers wrote it, not a lawyer. Last changed: {CHANGED}.</p>
      <Card title="In short">
        <ul>
          {NOTHING_SENT}
          <li><b>We keep who you are at Discord,</b> so that you can sign in. We do not ask Discord for your e-mail address, and there is no password.</li>
          <li><b>No advertising, no visitor statistics, no scripts of other companies in our pages.</b> We sell nothing about you.</li>
        </ul>
      </Card>
      <Card title="What we keep about your account">
        <div className="lp-table">
          <table>
            <thead><tr><th>What</th><th>What for</th><th>Until</th></tr></thead>
            <tbody>
              <tr>
                <td>Your Discord id, username, display name, and the address of your Discord picture</td>
                <td>To know you again, and to show your name</td>
                <td>your account is deleted</td>
              </tr>
              <tr><td>When your account was made, and when you last signed in</td><td>Comes with the sign-in</td><td>your account is deleted</td></tr>
              <tr>
                <td>For each browser that you are signed in with: since when, when that was last renewed, and the internet address you had then. It is renewed about once an hour while you use LeafPeek</td>
                <td>To keep you signed in, and to end it when you say so</td>
                <td>you sign out there or everywhere, or your account is deleted</td>
              </tr>
              <tr>
                <td>What you send us with &quot;Report a problem or suggest something&quot;: your words, when you sent them, what became of it, and whether it had a picture. With a problem also the details that the page shows you before you send:
                  versions, your browser, how far sharing had got and what stopped it, sizes, places and speed of the pictures, your character&apos;s level, job, EXP, HP, MP and map, whether its name was read, your
                  settings, which plugins are on, which part of LeafPeek failed, and a mark that an AI assistant may read it. These details hold no character&apos;s name; what you write yourself, we keep as you wrote it</td>
                <td>To find the fault, and to show you what becomes of it</td>
                <td>your account is deleted</td>
              </tr>
              <tr>
                <td>A picture of the game that you add to a problem report. You see it before you send it. LeafPeek covers what it does not know to be harmless; what you uncover, and a name that you leave in it, we get</td>
                <td>To find the fault</td>
                <td>the report is dealt with, after 28 days at the most, or you delete it or your account. If the site stands still for longer, it goes as soon as the site runs again. A copy that we saved to look at it goes
                  when we next look at the reports</td>
              </tr>
            </tbody>
          </table>
        </div>
        <ul>
          <li><b>If you only delete the cookies,</b> or sign out while the sign-in is not answering, our entry for that browser stays. &quot;Sign out everywhere&quot; in your profile removes all of them.</li>
          <li><b>If you break off a sign-in</b> after Discord has sent you back, a note of it stays for a day or somewhat longer. It holds your account&apos;s number, and passes from Discord with which
            one can only ask who you are.</li>
          <li><b>Discord tells a few more things,</b> such as your language. They are not kept. Your picture is not shown, and your browser does not load it.</li>
        </ul>
      </Card>
      <Card title="Where, and who can see it">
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
      </Card>
      <Card title="Logs">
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
      </Card>
      <InYourBrowser />
      <Card title="How to delete it">
        <ul>
          <li><b>Your account:</b> Profile &gt; &quot;Delete my account&quot;. It goes at once, with all that we keep about it, and so does what LeafPeek keeps in that browser.
            Only a copy of a picture that we saved to look at it can stay until we next look at the reports.
            In your other browsers it stays until you delete it there. Only the note of a sign-in that you broke off stays, for a day or somewhat longer. In the logs
            above we can still find you for about a day. What the AI assistant
            has read of your reports by then, we cannot take back.</li>
          <li><b>A picture that you sent:</b> Profile &gt; &quot;What you sent&quot; &gt; &quot;Delete the picture&quot;. The report stays and takes no other picture. A copy that we saved can stay too, until we next look at the reports. What the AI assistant has seen by then, we cannot take back.</li>
          <li><b>Only what is in this browser:</b> the button above, under &quot;In your browser&quot;, also without signing in. It takes what LeafPeek keeps of every player there, and the overlay&apos;s key. For yours alone, and the key: Profile &gt; &quot;Delete my data in
            this browser, and sign out&quot;. The cookies go when you sign out, but for one with a random number that names nobody, and those of a sign-in that you
            cancelled at Discord.</li>
          <li><b>Only the overlay&apos;s key:</b> &quot;Overlay on the game&quot;, at the foot of the side bar &gt; &quot;Forget the overlay&quot;. LeafPeek on your computer keeps its own.</li>
          <li><b>At Discord:</b> User Settings &gt; Authorized Apps, and take LeafPeek away. We cannot do that for you.</li>
          <li><b>Copies:</b> we make no backups today, so nothing comes back.</li>
        </ul>
      </Card>
      <Card title="Questions">
        <p>Write to {us}: also when you want to know what we keep about you, want it put right, or do not agree with something here. We keep your message and your address.</p>
        <p>When this page changes in something that matters, the day at the top changes. Earlier versions are in <a href="https://github.com/brocef/LeafPeek">LeafPeek&apos;s public repository</a>.</p>
      </Card>
    </>
  );
}

/** The notice of a copy that somebody else runs, with other logs and backups, of which we know nothing. */
const Copy = ({ contact }: Given) => (
  <>
    <p>This copy of LeafPeek is not run by LeafPeek&apos;s makers. Whoever runs it answers for it: {contact ? <Contact contact={contact} /> : "ask whoever gave you this address"}.</p>
    <ul>
      {NOTHING_SENT}
      <li><b>For your account it keeps</b> your Discord id, username, display name, the address of your picture, and when you signed in. It asks for no e-mail address. It also keeps what you
        send with &quot;Report a problem or suggest something&quot;: your words, and with a problem the details that the page shows you before, and a picture of the game, if you add one. The app deletes a picture
        after 28 days at the most, while the site runs. You can delete it earlier: Profile &gt; &quot;What you sent&quot; &gt; &quot;Delete the picture&quot;.</li>
      <li><b>Ask whoever runs it</b> how long they keep logs and backups. Your account you delete yourself: Profile &gt; &quot;Delete my account&quot;.</li>
    </ul>
    <InYourBrowser />
  </>
);

/** What this site keeps of a player. */
export const Notice = ({ official, contact }: Given & { official: boolean }) => (official ? <Official contact={contact} /> : <Copy contact={contact} />);
