## Changed

- The data folder setting's advice for Windows now reads "On Windows, write it with / between folders." It no longer talks
  about quotes, which only mattered when editing the settings file by hand.

## For plugin authors

These are for anyone who writes a display (a page or program that shows LeafPeek's plugins):

- The view now says how reading goes (`reading`): whether pictures are arriving, why not when they are not, and how many a
  second are read. One picture that is slow or fails changes nothing until LeafPeek's own "No pictures of the game are
  arriving" notice is due, 3 seconds later.
- The view now lists every setting the core and each plugin have, with its type, default, description and limits
  (`declarations`), so a display can build a settings form. The core's font set lists the three values it takes, and a message setting any other is refused.
- Each plugin in the view now has all its setting values (`settings`) and says whether it brings a page of its own
  (`own_page`).
- LeafPeek's own page now answers a refused message with the reason as plain text, instead of an empty answer. A message
  longer than 10,000 bytes is refused unread; before, its first 10,000 bytes were read and could be carried out.
