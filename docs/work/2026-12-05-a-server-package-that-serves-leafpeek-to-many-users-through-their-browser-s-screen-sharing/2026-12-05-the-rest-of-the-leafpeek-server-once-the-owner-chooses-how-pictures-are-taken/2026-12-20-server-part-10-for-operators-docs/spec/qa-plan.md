QA plan

For the project owner: a browser, and a Discord account. No game is needed.

1. **Read it as a player.** Open the site signed out. Beside the button a sentence leads to the privacy notice. Read it from top to bottom: is anything unclear, or not so?
2. **The address for questions.** Write a message to the address on the page. It arrives where you read it.
3. **From the profile.** Share the game or a window, open Profile, press "Privacy". It opens in another tab, and LeafPeek reads on.
4. **The account number.** It stands in your profile. At Supabase, under Authentication > Users, the same number stands beside your name.
5. **Discord.** In Discord's settings, look whether "Authorized Apps" is still its name and LeafPeek stands there.
6. **Licences.** Open them from the notice. FFmpeg stands at the top; two links of the list lead to a source; the file with the texts opens.

7. **Old log rows.** Before the notice goes online: at Supabase, SQL Editor, `select count(*) from auth.audit_log_entries`. It says 0. Else the rows must go first, since they name accounts and outlive them.
8. **Other cookies.** Sign in once with the browser's developer tools open. Only cookies whose names begin with `__Host-leafpeek` are set, by our site. If Supabase's address sets one, such as `__cf_bm`, the notice must name it.

Not tested: whether the notice satisfies the law of a country. What Vercel and Supabase keep for themselves.
