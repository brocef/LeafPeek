# Spec: the Debugger draws a value as current only when it was accepted from the newest picture

## Capability changes

None. No capability record describes the Debugger's labels.

## Problem

`boxes` in `leafpeek/plugins/debugger/main.py` draws a label green when every value it uses is `visible`. `visible` says that the
value was read in the last picture, not that it was accepted. An EXP that is read but refused leaves the old EXP in green.

The web pages compare a value's `read_at` with the engine's `picture_time` (design 7.3). A plugin is not given that time.

## Goals

- A label is green only when every value it uses was accepted from the newest picture. Otherwise it is violet with its age.

## Non-goals

- The items the Debugger outlines (shops, inventory, descriptions). Their values have no rule that refuses a reading; only an
  identity check does, and then nothing is `visible`.
- The box's colour, which says whether the area was read.

## Design

- The host sends `picture_time` in each `state` message, read before the values, as the view does. The kit gives it as
  `state.picture_time`.
- The Debugger calls a value current when its `read_at` is at or after `picture_time`.
- Without a `picture_time` it goes by `visible`, as before: when no picture arrives nothing is visible, and an older host sends none.
- The rule works the other way too: a level worked out from the EXP is accepted without being read, so its label is now green. This
  follows from the request's rule, and the web page already shows such a level as current.

## Acceptance criteria

1. An EXP that is `visible` but was accepted from an earlier picture is drawn violet with its age.
2. A value accepted from the newest picture is green, also when it is not `visible`. A label of two values needs both.
3. `picture_time` reaches a plugin, and a picture handled while the message is made does not make a new value look old.
4. Without `picture_time`, the labels are as before.

## Risks

- A plugin that builds `State` itself is not affected: the new field is last and has a default.

## QA plan (for the orchestrator to post)

- With the Debugger on, level up and watch the EXP label. Expected: while LeafPeek waits for the new level, the old EXP is violet with
  its age; it turns green once the new EXP is accepted.
- Not tested in the running game by the agent that built this.
