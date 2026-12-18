## Fixed

- The Debugger no longer shows an old value in the green of a current one when LeafPeek read a new value but did not accept it, for
  example the EXP just after a level-up. The old value is violet, with its age.
- A level that LeafPeek worked out from the EXP of the newest picture is now green in the Debugger. It used to be violet.

## For plugin authors

- `state.picture_time` says when the newest picture was taken. A value is current when its `read_at` is at or after it; `visible` says
  only that the value was read (docs/plugins.md).
