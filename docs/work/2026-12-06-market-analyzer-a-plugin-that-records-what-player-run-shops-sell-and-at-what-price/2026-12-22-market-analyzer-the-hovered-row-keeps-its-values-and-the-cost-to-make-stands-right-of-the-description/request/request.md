Asked by the owner on 2026-12-22, while playing on the Windows PC:

> we hide the market value info things that we show next to shop items if you're hovering an item [...] it's too sensitive right now and hides the market value for a hovered item which it doesn't need to do since the details UI is below the cursor.

> Another thing, can we display the cost to make text to the right of the hover details panel?

**Wanted**
1. The labels beside a shop's rows go only where the open description really covers them. The hovered row keeps its own, since the description opens below the mouse.
2. The cost to make a scrolled piece stands to the right of the description, and below it as today where there is no room.

The first is built on the branch `hovered-row-labels` (41f54125), which also shortens the panel's hints, since the panel cut them off.
