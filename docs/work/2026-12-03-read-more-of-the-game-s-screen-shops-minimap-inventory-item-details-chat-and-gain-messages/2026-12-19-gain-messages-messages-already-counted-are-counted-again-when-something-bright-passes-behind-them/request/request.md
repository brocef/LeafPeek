# Gain messages: messages already counted are counted again when something bright passes behind them

`Gains` works out how many lines are new from how far the stack of messages moved (`_moved` in `leafpeek/helpers/gains.py`). When something bright passes behind the stack, a fading line can look a
little brighter than before. The helper can then take lines that it has already told for new ones, and tells them again.

On the 86 recordings, a follower that works by pixels finds this for 13 EXP messages and one item ("Lupin's Banana"), out of 1,073 EXP and 153 item messages. One moment counts an item, the mesos and two
EXP messages twice. The 13 were not checked by eye. They are the same before and after the change that counts an item at its first reading.

## Asked for

Tell each message once, and lose none that is told rightly today. EXP and meso totals over the recordings will go down; show by eye that each one taken away was a repeat.

## Origin

The work on 2026-12-19-gain-messages-an-item-read-only-once-below-strength-0-95-is-not-counted-though-its-name-is-in-the-item-table (implement round 1).
