# Spec: share the game from a browser once, and restart LeafPeek's reading as often as needed

## Capability changes

- **New `tools/browser-share`**: keep a browser's screen sharing of the game running on this computer, and read it with the
  full app (the host and its plugins, shown on a page) as often as needed, each reading started and stopped freely.
- **Changed `tools/browser-check`**: it can also read from that kept share instead of asking for a new one.

## Problem

`leafpeek browser-check` (`leafpeek/tools/browser_check.py`) is one program that serves the page and reads the pictures:
`Check.__init__` serves `/` and `/picture` (lines 104–166), and `_run` stops the server when the page says it is done
(lines 189–207). The page stops after `seconds` (`browser_check.html` lines 25, 101–102), stops the shared stream in
`finish` (line 70), and gives up on the first failed send (`catch … break`, lines 120–123). So every run, and every change to
the readers, needs a new share in Chrome, by the owner. Chrome keeps a share alive only while the page that asked for it
stays open and does not stop its track.

## Goals

1. One program, the **share**, that serves the page, keeps the browser's latest picture in memory, and gives it to readers on
   this computer. It is started once and has no reading code, so a change to the readers never needs it restarted.
2. The page keeps the stream alive until the owner stops it or closes the tab: no time limit; a failed send is retried
   without stopping the stream; when Chrome sends no new picture because nothing changed, the last one is sent again, so
   readers keep getting a picture each second.
3. Two readers, each a separate program started and stopped freely while the share runs:
   - `leafpeek browser-check --shared`: the browser check's printout, from the kept share, for `--seconds`;
   - `leafpeek browser-app`: the host with its plugins reading the pictures as browser pictures (`Host(..., browser=True)`),
     with the plugins shown on a page on this computer, and no overlay.

## Non-goals

Another computer or the internet; restarting by itself when a file changes; the overlay from browser pictures; keeping
pictures in the share (it holds only the latest in memory); any change to what the Mac's own capture reads.

## Design

1. **`leafpeek browser-share`** (`leafpeek/tools/browser_share.py`, port 8772 by default, `--port`). It serves:
   - `GET /`: the page (`browser_share.html`);
   - `POST /picture` from the page: a PNG with the browser's `X-About`, with the check's size limit and checks
     (`browser_check.py` lines 120–138); kept in memory as the latest, with a number that goes up by one each time, and the
     time it arrived;
   - `GET /latest?after=N` for readers: the first picture with a number above N, waiting up to 2 seconds for one; answered
     with the PNG and the headers `X-Share` (an id for this run of the share: its start time), `X-Number`, and `X-About`
     (the page's JSON parsed, cut to 200 characters per field as `Check.add` does at line 164, and written out again), or
     204 when none came. A picture older than 5 seconds is never given, so a reader started long after the page stopped
     gets nothing rather than an old picture. A reader must send `X-LeafPeek: reader`.
   - Only this computer: the server listens on 127.0.0.1, every request's `Host` must be its own address, `POST` must come
     from its own page (`Origin`), and `/latest` needs the `X-LeafPeek` header, which a web page of another site can send
     only after a CORS preflight (`OPTIONS`) that the server never accepts.
   It prints when pictures start and stop arriving, and every 10 seconds how many arrived.
2. **The page** keeps `browser_check.html`'s way of taking a picture (`oneFrame`), with none of the three things that end
   the stream there: no time limit (lines 101–102), no giving up on a failed send (lines 120–123), and no `finish()` posting
   `/done` (lines 68–77). On "still" it sends the last PNG again; on a failed send it waits a second and tries again, and
   shows that LeafPeek's share is not answering. Only its Stop button, or the track ending, stops the stream. So a reader
   (which the page never talks to) and even the share itself can be restarted while the page keeps the stream.
3. **`SharedInput`** (in `leafpeek/tools/browser_share.py`, so the framework's public inputs do not change), a `FrameInput`:
   `open()` starts a daemon thread that asks `/latest` for the next picture, with a timeout of 4 seconds, and hands each to a
   `PushInput`; `next()` is `PushInput.next()`, so no pictures for 3 seconds is told as `STREAM_LOST`, as for any program
   that hands pictures over. The thread catches every error (the share not running, a refused or unreadable picture),
   waits a second and goes on, so a reader recovers when the share comes back. When `X-Share` changes, or `X-Number` is
   lower than its own, it starts over from 0, so a restarted share is followed. `close()` sets a flag and does not wait for
   the thread.
4. **`leafpeek browser-check --shared [--seconds N]`**: reads pictures from the share for N seconds with the check's own
   reading and keeping (`Check.add` separated from serving, so `--shared` opens no server of its own), and prints the same
   summary. Its "pictures read" counts every picture the share gave, including ones the page sent again because the game
   did not change; the summary says so. When the share is not running, it says so, names `leafpeek browser-share`, and
   exits with 1.
5. **`leafpeek browser-app [--port 8770]`**: `Host(SharedInput(), <data>/browser-app, [<data>/plugins], browser=True)`: the
   plugins come from the owner's plugins folder, but everything the host and plugins write goes to `<data>/browser-app`, so
   the owner's own records (`leafpeek run`'s) are never written from browser pictures, and both can run at once. The
   plugins page of `examples/web_page.py` moves into `leafpeek/host/web_page.py` (`serve(host, port)`), and the example
   imports it. SIGINT and SIGTERM both stop it with `host.stop()`, so plugins get their time to save, as `host-process` does
   (`process.py` lines 180–188).
6. `docs/displays.md` and the README describe the three commands and the order: start the share, share the game once, then
   start and stop the readers as needed; and which port each uses.

## Acceptance criteria

1. Tests (no browser): a picture posted to the share is given to a reader by `/latest`, with its number and `X-Share`;
   `/latest?after=` the newest waits and answers 204 after about 2 seconds; a newer picture is given as soon as it arrives;
   a picture older than 5 seconds is not given; `X-About` comes back as JSON with fields cut to 200 characters.
2. Tests: the share refuses (403) a request with another `Host`, a `POST` with another or no `Origin`, and `/latest` without
   `X-LeafPeek`; an `OPTIONS` request is not accepted; a `POST` that is not a PNG gets 400.
3. Tests of `SharedInput`: it hands the share's pictures to an `Engine`, whose areas say `browser=True`; it reports
   `STREAM_LOST` when the share stops sending; started before the share, it gets pictures once the share starts; after the
   share is stopped and started again (numbers from 1 again), it gets the new share's pictures; `close()` returns within
   0.5 seconds while a request is waiting.
4. Test: a reader stopped and started again, and a reader killed in the middle of a `/latest` request, while the share keeps
   running: another reader still gets the newer pictures from the same share.
5. Test: `browser-check --shared --seconds 2` against a share holding a generated picture prints the summary and keeps the
   pictures, and opens no port of its own; with no share running it exits with 1 and a message naming
   `leafpeek browser-share`.
6. Tests: `browser-app`'s host, fed by the share, answers `/view` on its page; it writes only inside `<data>/browser-app`
   (the data folder's other files unchanged); a SIGTERM stops it with the plugins saved; `examples/web_page.py` still serves
   its page through the moved `serve` (the existing test passes).
7. QA at the game: the owner shares the game once; `browser-check --shared` is run, stopped and run again, and
   `browser-app` started, stopped and started again, without a new share; the share program itself is restarted while the
   page stays open, and readers go on; with the game standing still, pictures keep arriving; after the share has run for at
   least 10 minutes with Chrome in the background, a newly started reader still gets pictures.
8. `.venv/bin/pytest`, `leafpeek check-rules leafpeek/` and `tcw validate` pass; the existing `leafpeek browser-check`
   (without `--shared`) and `leafpeek run` are unchanged (their tests pass unchanged).

## Risks

- Re-sending the last picture when nothing changed makes a still game look alive while the window is hidden or
  minimised; the page says "the shared window did not change", as the check does.
- Ports: 8770 (plugins page, also the example's), 8771 (check), 8772 (share) must be free; each has `--port`.
- Chrome may slow down a page in a tab in the background; a tab that is sharing is believed to be exempt, which QA checks
  with a share left running 10 minutes.
- A full-screen game on its own Space: the first QA runs of the last item sent black pictures while the overlay was in
  front; `browser-app` draws no overlay.
