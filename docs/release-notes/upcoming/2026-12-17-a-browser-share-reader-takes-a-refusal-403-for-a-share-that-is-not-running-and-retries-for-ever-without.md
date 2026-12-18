## Fixed

- When `leafpeek browser-share` refuses a reader, for example because `--share` gave a name instead of the number address,
  `leafpeek browser-check --shared` now says so. It used to say that nothing answers there.
- `leafpeek browser-app` no longer keeps asking a share that refused it. It says that it was refused, with the address it used, and
  that it has to be started again.
