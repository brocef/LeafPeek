# The overlay's toolbar and the web page show how many pictures a second LeafPeek reads

LeafPeek shows, small, how many pictures of the game it reads each second, as `4 FPS`: on the main handle of the overlay's toolbar, and on the web page below the version.

## Origin

The owner, on 2026-12-28, after asking how many pictures a second the Rust version can process: "We should show the processing FPS in the web UI and in the overlay. It can be small ("*N* FPS") in the Toolbar's main UI handle and in the web UI below the version".

## What is known

- **The number is there already.** The engine's reading status has `per_second`, the pictures read each second over the last 5 seconds, and none until pictures have arrived for that long. The host sends it to its displays.
- **It is the pace, not what the computer could do.** The setting `pictures_per_second` is 4 unless the player chose (2 in a browser), and 5 at most. So the player mostly sees `4 FPS`, and less when the computer does not keep up.
- **What Rust could do:** reading everything takes about 3.7 ms a picture on the Mac (170 pictures at 1366 x 768 with shop and inventory open, 77 at 2560 x 1440 while hunting; one thread, taking the picture not counted; measured 2026-12-28 while the game ran). That is about 270 a second.

## To be settled in the spec

- "The web UI" is taken to be both the page of `leafpeek run` and the official web app, which shows the version below its logo.
- What stands there while no picture is read, such as before the game is open.
- Whether the most that the setting allows goes up from 5. The owner has been asked.

Blocked by the switch: no new features go into the Python version, and 0.4.0 is in its trial as it is.
