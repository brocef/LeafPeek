## Changed

- In development mode, the Development panel on the game shows all of its text: a collection task's instructions and every
  other line are broken onto more lines instead of being cut short with "…", and the task's buttons (Capture, Start
  Recording and the rest) sit right under the task's heading, so they stay in view.
- A card whose "N more" is open but still cannot show all its lines now scrolls. Its foot says which lines it shows, and
  Up and Down move it a line at a time; on the Mac the mouse wheel over the card scrolls it too. While a card scrolls, clicks
  on it no longer reach the game; "Fewer" gives them back.

## For plugin authors

- `Row(..., wrap=True)` asks for a row to be drawn on as many lines as it needs, broken at spaces, instead of being cut
  with "…". The web page breaks such a row at the page's width. Rows without it are drawn as before.
