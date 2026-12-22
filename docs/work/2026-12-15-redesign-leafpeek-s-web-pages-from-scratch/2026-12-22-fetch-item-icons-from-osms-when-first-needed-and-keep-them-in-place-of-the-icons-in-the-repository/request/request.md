The owner decided on 2026-12-22 that LeafPeek may fetch an item's icon from OSMS Data Explorer when it is first needed, and keep it, once the OSMS team approves. The owner is asking on their Discord. Until then the icons ship in the repository.

**Waits for:** the OSMS team's approval, with any limits and credit they ask for.

**Known (checked 2026-12-22):** the address is https://osmsdataexplorer.com/data/current/images/items/<ID in 8 digits>.png; one icon answered with `access-control-allow-origin: *` and a lifetime of 4 hours. The site publishes no rule for or against loading icons this way in the pages read.

**To settle:** the exception to the design's rules that LeafPeek contacts no internet service on its own (section 2) and fetches nothing while running (section 11); a setting to turn it off; what OSMS learns of a player; one cache for the web page and the overlay; a server with many users; offline; whether the packed file then goes.
