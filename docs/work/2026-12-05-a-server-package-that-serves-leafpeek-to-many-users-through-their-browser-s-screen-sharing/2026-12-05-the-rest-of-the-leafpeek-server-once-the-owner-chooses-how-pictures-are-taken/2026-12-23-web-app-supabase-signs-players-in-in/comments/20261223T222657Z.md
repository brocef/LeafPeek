# QA plan: signing in through Supabase

About 5 minutes, at https://leafpeek.app once the first version is there. Vercel asks for its own sign-in first.

1. **Sign in with Discord.** Press "Sign in with Discord", and allow it. You should land on LeafPeek's pages, with your Discord name at the foot of the side bar. Discord should ask only for your name and picture, not for your e-mail address.
2. **Reload the page.** You should still be signed in.
3. **Come back the next day.** You should still be signed in, without a new question from Discord.
4. **Sign out,** on the profile page. You should see the sign-in page, and Back in the browser should show nothing of your account.
5. **Sign out everywhere:** sign in with two browsers, press it in one, and reload the other. Both should show the sign-in page.
