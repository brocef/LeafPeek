# Spec: with `font_set: auto`, a browser's pictures are read with the letters of the browser's system

Written on Windows, on branch `auto-letters` from main 9c76e967.

## Capability changes

- Changed: `tools/browser-share`. With `font_set: auto`, the shared pictures are read with the letters of the system the
  browser runs on: Windows letters for a browser on Windows, the Mac's for a browser on a Mac. Its gap "text the operating
  system draws is read with the Mac's letters unless the font_set setting says otherwise" goes. What stays is that a system
  the share does not recognise is read with the Mac's letters.

## Problem

`font_set: auto` picks the letters of the computer the pictures come from (`FrameInput.pictures_from`, through
`glyphs.choose_set`). When that computer is not known, it uses the Mac's letters (`crossover`). `SharedInput` does not set
`pictures_from`, so a browser's pictures are always read with the Mac's letters. In the owner's two-computer test the game
and the share were on Windows and `browser-app` on the Mac. The owner had to set `font_set: windows` by hand and restart.

The share page already says what the browser is. With each picture it sends `X-About` with
`browser = "<brand> <version> on <navigator.platform>"`, or the user agent instead of the brand when the browser gives no
brands. The share keeps that field, cut to 200 characters, and `latest()` hands it to `SharedInput`, which drops it today
(`run, arrived, png, _ = found`).

## What was measured

The 240 pictures kept from the owner's share on 2026-12-18 were read with main's code (9c76e967),
`analyse(..., browser=True)`, once with each set.

- Every one of the 240 says `"Google Chrome 159 on Win32"`.
- **With `crossover`:** no gain message line is read, and the job is unread in all 240.
- **With `windows`:** 66 gain lines are read (43 EXP, 4 party EXP, 18 meso, 1 item), and the job ("Bandit") in all 240.
- Level, EXP, HP, MP and the character's name read the same with both sets.
- With the gain messages item's code (branch `gain-browser`, in review) and `windows`, the reads are 642 EXP and meso lines
  and 45 item lines. Without the right letters, that item helps nobody who leaves `auto` on.

No picture from Chrome on a Mac is kept here. The page writes `navigator.platform` there as `MacIntel`, on Intel and Apple
silicon alike.

## Decisions

- **D1. The system comes from the `browser` field's end.**
  - `browser_share.system_of(browser)` takes the text after the field's last `" on "`.
  - Text beginning `Win` gives `"windows"`, and text beginning `Mac` gives `"mac"`.
  - Anything else gives None: Linux, a phone, an empty or missing field, a field that is not text, or one cut before its
    `" on "`.
  - Nothing is read from the pictures themselves. Detecting the letters from the pictures stays the later item named in
    design section 9.
- **D2. `SharedInput.pictures_from` is the system of the newest picture it has handed on.**
  - It is None before the first picture.
  - It is set from each picture before that picture is handed to the engine. So a picture is read with its own system's
    letters, unless a newer picture has arrived by the time the engine reads it, which only matters when the system changes.
  - A picture whose system is not recognised sets it back to None, so that picture is read as today.
  - A share that is stopped and started again keeps the last value until its next picture.
- **D3. A choice made by hand still wins.** `choose_set` is unchanged. A `font_set` of `crossover` or `windows`, or
  `leafpeek run --font-set`, is used whatever the share says. Only `auto` follows the share, and so does a wrong value,
  which is already read as `auto`.
- **D4. `SharedInput` says when the system changes.** With `tell` (`browser-app` prints it), it says once, at the first
  picture and again whenever the system changes: "The shared pictures come from a browser on Windows (Google Chrome 159 on
  Win32)." For a system it does not recognise it says "on a system LeafPeek does not know". The browser's text is cut to 200
  characters by the share already. This is how the owner can see which system was taken.
- **D5. Nothing else changes.**
  - The share page and what the share keeps stay as they are.
  - Pushed pictures (`leafpeek push`) stay unknown.
  - A Mac's share gives `mac`, so it is still read with `crossover`, as today.

Not in this item:
- `leafpeek browser-check` still reads with the Mac's letters. It is a one-off check of what a browser sends, and only its
  job would change. The same rule could be used there as a follow-up.
- The Development plugin's `hello` gives `pictures_from` once, when the plugin starts, so a browser's system does not reach
  its task list. `browser-app` collects no tasks today.

## Acceptance criteria

1. `system_of` gives:
   - `"windows"` for `"Google Chrome 159 on Win32"`;
   - `"mac"` for `"Google Chrome 158 on MacIntel"`;
   - None for `"… on Linux x86_64"`, `"… on iPhone"`, `""`, None, a number, and a field cut before its `" on "`;
   - the right system for a user agent that itself contains `" on "`, since the last one is taken.
2. `SharedInput.pictures_from`:
   - is None before the first picture;
   - follows each picture of a real `Share`: a Win32 picture, then a MacIntel one, then one with no `browser`, give
     `windows`, `mac` and None;
   - is set before the picture reaches `next()`.
3. An `Engine` reading a `SharedInput`:
   - with `font_set="auto"`, reads with `windows` after a Win32 picture (`Engine.font_set()`), and the kept reading records
     `pictures_from: windows`;
   - with `font_set="crossover"`, reads with `crossover` after the same picture.
4. `browser-app`'s host with `font_set: auto` in its settings reads a shared Win32 picture with `windows`. A made picture
   whose job only the Windows letters read shows that job in the host's values.
5. `tell` is called once at the first picture and once per change of system, never for a picture whose system has not
   changed.
6. The documents are updated:
   - the Chrome on Windows row in `docs/compatibility.md` no longer says the Mac's letters are used, and links this item;
   - the gap of `tools/browser-share`;
   - design section 9, which today says a browser's sharing is read with `crossover`;
   - a release note under "Changed".
7. Measured, not tested: on the 240 kept pictures, `system_of` gives `windows` for every picture, so `auto` reads them as
   `windows` does above. The implement round reports this.

## Constraints

- No change to the share page, so a browser page already open keeps working.
- Thread safety: `pictures_from` is written by the share's thread and read by the engine's. It is one attribute holding a
  text or None, written before the picture is submitted.

## QA plan, for the owner

This uses the two-computer setup: the game and Chrome's share on Windows, and `browser-app` on the Mac.

1. On the Mac, open the plugins' page, set the core's `font_set` back to `auto`, and start `browser-app` again with this
   change.
2. Share the game's window from Chrome on Windows, as before.
3. `browser-app`'s terminal says once that the pictures come from a browser on Windows.
4. The Overview shows your job, and after a few kills the Progression Tracker counts mesos.
5. Set `font_set` to `crossover` and restart. The job is no longer read, so a choice made by hand still wins. Set it back to
   `auto`.
