# Spec

## Design

`_build` starts its level digits from the stored `level.json`; each digit a frame shows must equal the stored one (or, for a
digit not stored, the one from an earlier frame), else `Refused` ("differs from the one stored"). `exp_format` of null is taken
as `number_and_percent`.

## Acceptance criteria

1. Three tests, failing before the change: the full build on a level-41 frame, with the templates' "1" removed, gives back
   exactly the stored digits plus the "1"; a stored "4" unlike the frame's is refused; a null `exp_format` builds.
2. All tests pass.

## Records

None: no capability's wording changes; the design's tools list says the digits are kept.
