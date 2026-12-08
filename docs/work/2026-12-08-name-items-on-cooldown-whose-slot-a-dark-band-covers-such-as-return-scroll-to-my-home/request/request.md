# Name items on cooldown, whose slot a dark band covers, such as Return Scroll to My Home

Requested by the project owner on 2026-12-08: "I also captured two pics of a home teleport scroll which is not being
identified correctly (likely due to the cooldown overlay on the item)" (capture-20261208-122122 and -122127).

## What and why

An item on cooldown has a dark band over the lower part of its slot, rising or falling as the cooldown runs. Once the band
reaches the part of the picture the fingerprint covers, the item is no longer named, and its count is not read.

## Product changes

- An item whose picture is known is named under a cooldown's band, with its count.

## Assumptions (made without asking)

- A picture under a band is never kept as a new picture, since the band moves.
