## Fixed

- EXP, meso and item messages are read from a game shared through Chrome on Windows with the interface at double size. Most
  EXP and meso lines went unread before, because the browser changes the letters' colours, and no item line was read, so
  the Progression Tracker missed most mesos and every item. An item there is read only when exactly one known name fits the
  line; otherwise it is left unread, never guessed.
- A fresh message that cannot be read from a browser's pictures is now told as unread there too.
