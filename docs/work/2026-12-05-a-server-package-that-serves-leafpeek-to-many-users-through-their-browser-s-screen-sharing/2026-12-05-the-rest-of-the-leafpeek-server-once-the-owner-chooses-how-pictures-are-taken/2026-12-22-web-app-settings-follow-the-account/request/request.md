# Web app: settings follow the account

## What and why
A player who changes a setting on one computer should find it on another. So the settings of LeafPeek and of its own plugins are kept with the account, in the site's
database, as well as in the browser.

**This whole part depends on question 2,** which the owner has not answered: which of LeafPeek's own features may keep data in the site's database? This request is written for
the recommended answer, "settings only".

- **"Nothing":** this part falls away, with criterion 16. Settings move only by the file of child 10. Child 15 then no longer waits for it.
- **"More than settings":** the parent's goal 2 and the privacy notice change first, and this request is written again.

## Product changes
A setting changed in one browser is there in another at its next start.

## In
- One address of the site, at most 8 KB. It takes only declared settings, and of these only numbers and yes or no.
- The rules of section 9: each setting on its own, the mark until it is confirmed, the first copy.

## Out of scope
`font_set`, settings marked `local`, and those of a player's own plugin: they stay in the browser. Prices, sessions and everything else that is read from the game.

## What must hold
The parent's criteria 16, and 5 for the settings' address.

## Its own spec settles
- **Which settings win after "Bring data back",** and after the site went back to an older backup.
- **A change that arrives twice,** because its confirmation was lost.
- How the server knows which settings are declared, when page and server are of two versions.
- What the library offers for this, in general words, and what is the site's.

## Constraints
- No text ever goes to the server: the address refuses it. Values are the player's choices, never something read from the game.
- A new file of migrations; merged ones are not edited. Deleting the account's row removes the settings.
- No player's name and no picture of the game goes into the repository.
- Documents: `official-web-app/docs/design.md` ("The database"), `docs/plugins.md` (which settings may follow an account), a release note.

## References
- The parent's spec, `../spec/spec.md`, question 2, section 5 ("Settings") and section 9 ("Settings, in the browser and the account").
- The interface of child 8, `../2026-12-22-one-way-for-plugins-to-keep-data/`.
