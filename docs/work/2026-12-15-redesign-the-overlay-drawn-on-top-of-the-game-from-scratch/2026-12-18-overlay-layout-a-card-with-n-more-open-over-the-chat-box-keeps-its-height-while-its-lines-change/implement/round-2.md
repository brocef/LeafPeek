# Implement round 2

The independent review covered both items on `card-memory`. For this one it found one thing: the column's end for a card
with "N more" opened was `max(end_of(...), end_at_band(...))`, which is always `end_at_band(...)`, since the band is never
above the chat box's top. Simplified; the tests are unchanged and pass. The rest of the review, a fault in what the other
item remembers of a dragged card, is in that item's round 2.
