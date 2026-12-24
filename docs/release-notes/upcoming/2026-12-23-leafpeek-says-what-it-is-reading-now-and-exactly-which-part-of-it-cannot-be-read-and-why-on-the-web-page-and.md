## New

- **Market Analyzer:** the web page has a section "Under the mouse". While you hold the mouse on an item in a shop it shows the name and the stats that LeafPeek read, and says `Kept for this row.` (`Kept for this row until the Market Analyzer stops.` where its database cannot be opened), or why not and what to do: move the mouse off the list for a moment, move it within the row, hold it still, or move the shop's window away from the screen's edge.
- **Market Analyzer:** it also says when the stats did not read, or fit no such item. Then nothing you do about the row would help, so it does not ask you to. Nor does it where the row or the scroll bar does not read with the mouse away either.
- **Market Analyzer:** with no item under the mouse the section says where to hold it: on the right end of a row, which then reads at once most of the time. The section always has the same height, so the tables below it stay where they are.
- **Market Analyzer:** where a part of an item's description does not read, "Under the mouse" and the overlay name it, such as `“Knockback Chance” does not read, so its stats are not kept.`
- **Market Analyzer:** where the mouse pointer lies on the item's name, it says to move the mouse a little up or down. It also says when LeafPeek does not find where a name begins, as with a name on two lines, and when a shared picture of the game is too small for item details.
- **Web page:** "What is read" on the Overview now says what LeafPeek reads of each panel, or which part does not read, why, and what you can do, such as `The seller's name does not read.` It stands beside the status bar's values. It says something once it has been so for a second, and that rows of a shop are covered after five, and a panel that is not open is no fault.
- **Overlay:** one quiet line under the dock says the most important part that does not read, such as `The pointer is on the item's name: move it`. It moves nothing, lies over nothing, and stays away while an open card of a plugin says the same.
- **Debugger:** each part of an item description, and each row of a player's shop, that does not read has an outline, and a line that says which part, why and how far the reading came, such as `line 3 (Weapon Def.) of 5 found: label read, value not`. In a small window the line is shorter, and the panel has all of it. The panel also says where a part perhaps has no outline to see. Behind it stands LeafPeek's own code for the reason, which helps when you report it.
- **For plugins:** `state.unread` names each part of an item description, and each row of a player's shop, that could not be read, with a code and its place (docs/plugins.md, "Parts that do not read"). It never holds text from the game.
- **For displays:** the view's `now` has these sentences (docs/displays.md, "What is read now"). A plugin that says one itself marks that part of its panel with `Explains` (docs/plugins.md, "Saying yourself what does not read").
- **For extensions:** a reading can name its unread parts, in words that the extension declares (`Unread`, `Reasons`).

## Changed

- **Market Analyzer:** the overlay also says when a shared picture of the game is too small for item details.
- **Web page:** on the Overview, the cards of the Market Analyzer and the Debugger no longer repeat what "What is read" says, such as that a shop's seller does not read. Their own pages still say it, and what follows from it.
- **Market Analyzer:** on the overlay, the line about the item under the mouse comes only while something is missing. It stays for 2 seconds after the description has closed, and goes at once when you hold the mouse on another item. It no longer asks you to move the mouse when the item is one in your own inventory that no row of the shop can be.
- **Market Analyzer:** where a description hides the whole list, as on the first row, it says what works: move the mouse off the list, then hold it on the right end of the row.
- **For plugins and programs:** the reason of `descriptions` is `covered` only where the pointer hides the dot before the name. It is `no_dot` where there is none, and `gave_up` where too many places look like a description.
