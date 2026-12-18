## Changed

- The browser share's page sends about two pictures a second instead of one, from a worker, so the pace holds while the page is
  behind the game. A message in the game stays readable for about a second, so fewer meso and item messages are missed. Reload
  the share page, after starting `leafpeek browser-share` again, to get it.
- A reader slower than the share now reads the newest picture, never one that waited.
- With each picture the share page tells how it was made (`X-About`), and `tools/measure_picture_rate.py` prints the pace.
