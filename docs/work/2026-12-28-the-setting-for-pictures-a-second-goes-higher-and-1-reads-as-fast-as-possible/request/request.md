# The setting for pictures a second goes higher, and -1 reads as fast as possible

The setting `pictures_per_second` allows 1 to 5 today. It should allow more, for example up to 20, and have the special value `-1` for no limit: LeafPeek then reads as many pictures as it can. A faster pace shows changes sooner and misses fewer short messages.

## Origin

The owner, on 2026-12-28. Asked whether the setting should go up to 10 or 20 once Python is gone: "Yes". And: "The setting that lets the user specify the FPS cap should also have a special value of `-1` for no limit (as fast as possible)".

## What is known

- The setting: `leafpeek/host/settings.yaml`; its usual value is 4, or 2 when a browser reads the game. The owner did not ask for another usual value.
- Reading everything takes about 3.7 ms a picture in Rust on the Mac, taking the picture not counted.

## To be settled in the spec

- The highest number, and what "as fast as possible" waits for: the same picture need not be read twice, so the screen's own pace is the natural end.
- What must not change with the pace: rules that count pictures and not time, how much a recording writes (a recording at full speed would fill the disk), and how often plugins, the page and the overlay are told.
- How it is shown in the settings of the overlay and the page: a field with `-1`, or the words "no limit" that store `-1`.
- What it costs: the processor, and whether the game itself becomes slower, on both computers and in a browser.

## References

- `2026-12-28-the-overlay-s-toolbar-and-the-web-page-show-how-many-pictures-a-second-leafpeek-reads`: shows the pace that is reached

Blocked by the switch: no new features go into the Python version.
