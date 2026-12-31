import { Table, type Given, type Text } from "../Agreement.tsx";
import { InYourBrowser, NOTHING_SENT, PARTY_ASKED, PARTY_ASKED_GOES, PARTY_GOES, PARTY_ITSELF, PARTY_TAKES } from "./shared.tsx";

// The Privacy Policy of the official site: the whole text, so that another wording goes in here alone. What is said must be true for the code that goes online with it, and for what
// Vercel and Supabase keep (docs/design.md, "The Privacy Policy"). The tests kept.test.ts fail when something more is kept; whoever changes this text for that sets the day too.
//
// It is number 0 (shared/agreement.ts). The next wording gets a file of its own, versions/1.tsx, which shares no words with another file, as this one does with shared.tsx.
// These tests read this text: test/database/privacy.test.ts, test/browser/official.test.ts (its table) and test/plain/schedule.test.ts (for how long a picture is kept). `npm run site -- deploy` reads
// no words of it, only two marks (scripts/site/ask.ts).
//
// It says nothing of agreeing to the terms, since nobody is asked (scripts/site/agreement.ts, SINCE). What number 1 must say of that stands in docs/official-site.md, "Asking players to agree".
const DAY = "27 December 2026";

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
            <>Your Discord id, username, display name, and the address of your Discord picture. With them come two marks: that no e-mail address and no telephone number was confirmed to us</>,
            <>To know you again, and to show your name</>,
            <>your account is deleted</>,
          ],
          [
            <>When your account was made, and when you last signed in</>,
            <>Comes with the sign-in</>,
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
              settings, which plugins are on, which part of LeafPeek failed, and a mark that an AI assistant may read it. These details hold no character&apos;s name; what you write yourself, we keep as you wrote it. With an idea only the site&apos;s version goes along</>,
            <>To find the fault, and to show you what becomes of it</>,
            <>your account is deleted</>,
          ],
          [
            <>A picture of the game that you add to a problem report. You see it before you send it. LeafPeek covers what it does not know to be harmless; what you uncover, and a name that you leave in it, we get</>,
            <>To find the fault</>,
            <>the report is dealt with, after 28 days at the most, or you delete it or your account. If the site stands still for longer, it goes as soon as the site runs again. A copy that we saved to look at it goes
              when we next look at the reports. The AI assistant&apos;s record on our computer can hold it for longer: see &quot;How to delete it&quot;</>,
          ],
          [
            <>If you make or join a party on Party Quester&apos;s page: {PARTY_TAKES}. With them we keep {PARTY_ITSELF}</>,
            <>To show them to your party</>,
            <>{PARTY_GOES}</>,
          ],
          [
            <>How often {PARTY_ASKED}</>,
            <>To share out what this free site can do. For that we also count the requests of all players together, by the day, with nothing of you</>,
            <>{PARTY_ASKED_GOES}</>,
          ],
        ]} />
        <ul>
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
          <li><b>Whoever runs LeafPeek</b> can see all of the above. No other player can, but for your party.</li>
          <li><b>Your party,</b> if you make or join one, sees the name you chose for it and how many of the quest&apos;s items you hold, with how old each number is, whether you typed it, and whether it can be more, until you leave, your page
            is silent for 15 minutes, or the party ends. After that a member&apos;s page can still show them until it asks us again, as a rule within a minute, and at the latest when the party&apos;s 90 minutes are over. Whoever has the party&apos;s code can come in, up to 4 players, until its maker closes joining.</li>
          <li><b>Discord</b> learns that you sign in to LeafPeek, and when. A message there can also tell us that something new was sent to us: how many problems and ideas, and nothing of who sent them or what they
            say.</li>
          <li><b>An AI assistant from Anthropic</b> may read the problems that you report, to help us find the fault. It gets your words, the details that went with them, the picture if you added one, when you sent them, and the
            report&apos;s number and state. It gets nothing else of your account, and no idea that you suggest. Anthropic receives all that the assistant reads. It says that it keeps such data for 30 days as a rule, for 5 years if it
            may train its AI models with them, and for up to 2 years if its safety checks flag them. Here is <a href="https://www.anthropic.com/legal/privacy">Anthropic&apos;s privacy policy</a>.</li>
          <li><b>This holds only for problems sent since this page and the form have said so.</b> Each of those carries a mark, which counts for its picture too. What was sent before has none, and we do not give it to the assistant.</li>
          <li><b>We ourselves give it to nobody else,</b> unless a law forces us to. Vercel&apos;s terms allow it to use content of sites on its free plan to train AI models, and to pass it on for that, unless the site&apos;s owner switches
            that off. We do not know whether that content can include anything about you.</li>
        </ul>
      </>
    ) },
    { title: "Logs", body: (
      <>
        <ul>
          <li>Both companies write down the requests that reach them: the time, the page, the internet address and the kind of browser. Vercel also works out your country and your internet provider from the
            address.</li>
          <li>When you sign in or out, and about once an hour while you use LeafPeek, Supabase writes down your account&apos;s number and your Discord username.</li>
          <li>An open page asks our site every few minutes whether you are still signed in, and every 15 seconds to a minute while you are in a party. So the logs also show when you had LeafPeek open, and Supabase can write
            down your account&apos;s number each time.</li>
          <li>We can look at these logs for about a day. We use them only to find faults and to stop attacks.</li>
          <li>Vercel and Supabase may keep some of it longer for themselves. We do not know how long. <a href="https://vercel.com/legal/privacy-policy">Vercel&apos;s own notice</a> says a little about it.</li>
          <li>If a visit looks like an attack, Vercel may first show a page of its own that checks your browser.</li>
        </ul>
      </>
    ) },
    { title: "In your browser", body: <InYourBrowser dataHere={dataHere} /> },
    // What the program `leafpeek-overlay` asks of the computer and keeps there (rust/overlay-program/)
    { title: "The overlay on your computer", body: (
      <>
        <ul>
          <li><b>You need it only if you want to see LeafPeek on top of the game.</b> It is a small program that you download. It takes no pictures, sends us nothing, and connects only to the browser on the same computer.</li>
          <li><b>To find the game,</b> it asks your computer where windows are, how large they are, which lie above others and which can be seen, and which program (Mac) or which kind of window (Windows) each one is.
            It does not read their titles. On a Mac it also asks how large your screens are.</li>
          <li><b>Of your mouse</b> it asks where it is. It gets clicks, drags and scrolling only on its own buttons and windows, and none that go to the game.</li>
          <li><b>It keeps in the folder <code>LeafPeekData</code>,</b> in your home folder: its settings, a log, and a key for each site that you joined it with, beside that site&apos;s address. While it joins your browser, a small file that opens this site lies there too,
            as a rule for 10 minutes at most. All of it stays on your computer, and we get none of it.</li>
          <li><b>Its log says</b> what it did and what went wrong, each with the time and your time zone&apos;s distance from UTC. It also names the overlay&apos;s version, your system with its version, and the kind of processor.</li>
          <li><b>It opens your browser</b> to join this site, and LeafPeek&apos;s page at GitHub when you press &quot;Report issue&quot; on it.</li>
          <li><b>This is so since the overlay is a program of its own.</b> Up to version 0.4.0 it was a part of a larger program, which can take pictures of your screen.</li>
        </ul>
      </>
    ) },
    { title: "How to delete it", body: (
      <>
        <ul>
          <li><b>Your account:</b> Profile &gt; &quot;Delete my account&quot;. Your account and what you sent us are deleted from the site at once, and so is what LeafPeek keeps for you in that browser. In your other
            browsers it stays until you delete it there.</li>
          <li><b>These stay for a while</b> after your account is deleted: a copy of a picture that we saved, until we next look at the reports; the AI assistant&apos;s record of its work on our computer, which can hold what it read of
            your reports, as a rule for 30 days; the note of a sign-in that you broke off, for a day or somewhat longer; and the logs above, in which we can find you for about a day. What Anthropic has received, we cannot take back.</li>
          <li><b>A picture that you sent:</b> Profile &gt; &quot;What you sent&quot; &gt; &quot;Delete the picture&quot;. The report stays and takes no other picture. A copy that we saved and the
            AI assistant&apos;s record stay as long as said above, and what Anthropic has received, we cannot take back.</li>
          <li><b>Only what is in this browser:</b> the button above, under &quot;In your browser&quot;, also without signing in. It takes what LeafPeek keeps of every player there, and the overlay&apos;s key. For yours alone, and the key: Profile &gt; &quot;Delete my data in
            this browser, and sign out&quot;. The cookies go when you sign out, but for one with a random number that names nobody, and those of a sign-in that you
            cancelled at Discord.</li>
          <li><b>What your party gets:</b> press &quot;Leave the party&quot;, and it goes from the site at once. The button stands at the top of every page that has LeafPeek&apos;s side bar, in the tab where you read the game, and in each other tab that you load
            while you are in a party, unless our database does not answer just then. &quot;Stop sharing&quot; on LeafPeek&apos;s page, signing out and deleting your account do the same.</li>
          <li><b>These do not leave the party:</b> the browser&apos;s own button to stop sharing, and closing the page. The same holds for &quot;Leave the party&quot;, &quot;Stop sharing&quot; and signing out when our database or the sign-in does not answer. Then you are out
            once your page has been silent for 15 minutes, and what your party got goes about an hour after that.</li>
          <li><b>Only the overlay&apos;s key:</b> &quot;Overlay on the game&quot;, at the foot of the side bar &gt; &quot;Forget the overlay&quot;. The overlay on your computer keeps its own, in the file{" "}
            <code>overlay-page.json</code> in the folder <code>LeafPeekData</code>. That file holds its keys for all sites that you joined it with. To delete them all, close the overlay and delete the file.</li>
          <li><b>At Discord:</b> User Settings &gt; Authorized Apps, and take LeafPeek away. We cannot do that for you.</li>
          <li><b>Copies:</b> we make no backups ourselves. If Supabase pauses our database, it keeps a backup. If a backup is ever put back, an account that you had deleted can be there again. Then sign in and delete it once more, or write
            to us.</li>
        </ul>
      </>
    ) },
    { title: "Questions", body: (
      <>
        <p>Write to {contact}: also when you want to know what we keep about you, want it put right, or object to something here. We keep your message and your address.</p>
        <p>When this page changes in something that matters, the day at the top changes. Earlier versions are in <a href="https://github.com/brocef/LeafPeek">LeafPeek&apos;s public repository</a>.</p>
      </>
    ) },
  ],
});
