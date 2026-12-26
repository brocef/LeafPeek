# Request: the official site has terms of use

## What and why

The owner asked on 26 December 2026:

> Can we modify the production website terms of service and similar things to say that those services are not for scraping or bot use? basically, I want to make it clear that people can't query the LeafPeak website programmatically, and it's simply for human operation. I'm not looking to make the production website a hub for programmatic integration. If people want that, they can take the source code and run their own server.

The site has no terms today, and no robots.txt (the file in which a site tells crawlers what they may fetch). Both addresses answer 404. So nothing tells a visitor, or the author of a program, that the site is for people.

## Product changes

- Everybody can read the terms of use at `/terms`, without signing in.
- The sign-in page says that signing in means agreeing to them. The other pages outside the interface, the profile and the privacy notice lead to them.
- `/robots.txt` asks every crawler to stay away from the whole site.
- A copy that somebody else runs says that its runner sets the rules.

## Out of scope

- New firewall rules, blocking by the name that a program gives itself, tokens and captchas.
- Any change of what the site keeps, or of LeafPeek's licence.
- Putting the change online: the owner decides that.

## Constraints

- Each sentence must be true for the code and for how the site is run.
- The contact address comes from the settings and never stands in the repository.
- The page opens while Supabase, which keeps the accounts, is away.

## References

- `official-web-app/app/privacy/`: the privacy notice, the model for this page.
- `official-web-app/docs/official-site.md`: how the site is run and what limits it has.
- The wording came with the task, from the session that leads the work.
