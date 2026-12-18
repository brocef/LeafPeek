# Request

Found on 2026-12-18 in the owner's two-computer test. EXP, meso and item messages fade within a second or two, and the share sends
one picture about every 1.1 seconds, so a message can come and go between two pictures. Mesos and items then count too low even when
every message in every picture is read.

## What was measured (Chrome 159 on Windows, 2560 x 1440)

- 60 pictures in a row: 1.12 seconds apart (median), 1.41 at most. Encoding one as PNG took 1,103 ms (median), so encoding alone sets the pace.
- The page also waits until a second has passed since it began a picture (leafpeek/tools/browser_share.html).
- Sending is not the limit: 5.7 MB crossed the home network in 0.14 seconds.
- On 240 pictures the newest message was first seen at strength 0.84 (median), and most messages were in one or two pictures.

## To settle in the spec

- How often is enough: measure how long a message stays readable.
- How: a faster lossless form, encoding in a worker, sending only the parts that changed, or sending the message area more often than
  the whole picture. Pictures must stay lossless after the browser's own video step.
- The cost on the player's computer while the game runs, and on the computer that reads.
- The server's future share page (the parent item) has the same need, and there the pictures cross the internet.

## Product changes

- Changed: fewer gain messages are missed when the game is shared from a browser.
