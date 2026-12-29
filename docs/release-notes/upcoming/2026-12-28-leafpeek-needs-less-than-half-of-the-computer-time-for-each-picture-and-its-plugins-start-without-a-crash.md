## Changed

- LeafPeek needs much less of your computer: in ordinary play less than half of the processor time for each picture. What it reads stays the same. With the setting -1 for pictures a second, more of them fit.

## Fixed

- On a Mac, now and then a plugin crashed the moment LeafPeek started it, and came back a second later. That no longer happens.

## For plugin authors

- On a Mac a plugin now runs in a process group of its own, and no longer in a session of its own. Ctrl+C in the terminal still reaches LeafPeek alone. A program that your plugin starts and that asks for something at the terminal itself, such as a password, is halted there without a word, so give it what it needs another way (docs/plugins.md).
- On a Mac, a plugin whose program is a script given by a path from its folder, such as `./start.sh`, now sees its whole path as its own name (`$0`, `sys.argv[0]`).
