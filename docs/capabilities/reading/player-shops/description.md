A program can read a shop a player runs, another player's or the player's own (the same window): the shop's title, the
seller's name, and for each visible row the item (whole name and game ID, also when the game shortens the name, if only
one item begins so, or, for an equipment scroll shortened so that its four tiers fit, by the tier its picture shows, for
sale or sold), the bundles in stock, the items per bundle, the price per bundle, and whether the row is sold. A
row's line that something covers is read when the cover begins only where that line's text can no longer be: after a name
shortened with "...", after the "m" of "N for P mesos" (all digits are in sight then), or 8 or more empty columns after a whole name; otherwise the row is
left unread. Of each unread row the program is told whether something covers it, whether it is in plain view (its item's
name is not in the tables, say), or that neither is certain. Of a row that was read it is told when something certainly covers the end of its price. Of every row, read or not, it is told whether both lines of its text are wholly in plain view. The title or the seller's name that anything covers is left unread, as is a line whose text reaches the end
of its box, but for the seller's name of 12 letters (below), and a seller's name that ends in ".."; the
title's white box goes on past the part read, so a title with ink in that part's last 8 columns, wider than any space
between words in the font, is left unread too. A cover of exactly the background's colour cannot be seen, so the title is
read only when its first letter begins where the game puts it, and the seller's name only when it is centred in its box
exactly as the game centres it and holds no space (one that reaches an edge of its box only with 12 letters or digits, which LeafPeek takes to be the most that a name can have, all of them whole; one that a wider name, cut off at both ends of the box, would look the same as is left unread, and so is one of 10 letters or fewer that leaves room for a letter out of sight at each end); how many seller names were left unread by these two checks is logged
at most once a minute, with no name, and the same line counts, apart, seller names whose ink matches no single text in
the names font (a character the font lacks, say); a count still waiting is written at the next
reading of a shop window a minute or more after the last line, so only a count made in the last minute before the last
shop window LeafPeek reads can go unwritten. The window stays found while the pointer lights its buttons.
In the player's own shop the button "Open Store" says whether the shop is open (grey) or still being stocked (orange); the program is told that neither is known while
something covers most of the button, and in another player's shop, which has no such button. While the button is lit under the mouse or pressed, neither is known, or, from a browser, it can say that the shop is still being stocked, which is so. From the window's
scroll bar it also says whether the first row and the last row of the shop's whole list are among the visible ones, or
that this is not known (when a window, or an item's own picture, covers the bar's thumb, or both of its arrows and more of it), and where the bar's thumb is, in pixels down its track (0 at the
top to 186 at the bottom), or that this is not known. The thumb is also read through an item's description that lies over it, and while the mouse is on it or holds it. A list too short to scroll, of six rows or fewer, is known by its grey arrows: its first and last rows
are visible and its place is 0. So a plugin can see any scroll the thumb shows. An empty row below the last one also shows that the list's last
row is visible, though not whether its first is. An empty row is known as such under an item's description too, while the place of its picture is in sight. The Market Analyzer plugin takes this value as it is, and tells
the player's own shop by its seller's name. A capital I looks like a lowercase l; a seller's name in which one cannot
be told from the other (a capital followed only by l's, such as "Vl") is read with l, and the same name always reads the
same. A row's item name is decided by the table of items, each l tried both ways, whole or shortened with "...": so a name
with a lowercase l at a word's start ("Blue One-lined T-Shirt") or a capital I the usual rule cannot decide ("Return Scroll
to El Nath") is read; a name the table has both ways is left unread. All of this is read from the game's own
pictures and from a browser's screen sharing with the interface at double size.

While the game's window [To sell](tcw://leafpeek.taxonomy/to-sell-window) is open over the player's own shop, a program is told so: where the window is, whether its box "SELL IN A BUNDLE" is ticked, and how much room there is beside it. It is not told which item the window is for, nor
the numbers typed there. This is read from the game's own pictures, and from a browser's screen sharing with the interface at double size.

Of a seller's name that does not read, a program is told whether something covers it, and which letters are whole. In LeafPeek's own captures, while the game's window [Character Info](tcw://leafpeek.taxonomy/character-info-window) is open beside another player's shop, it is told whether the name there is that of the shop's seller, and the name only where this is proved: the name is whole in that window,
agrees with all that is seen of it in the shop, and has 3 letters or more whole there. Where something lies over the coin by which the shop is found, but the shop still stands there, the program is told that too.
