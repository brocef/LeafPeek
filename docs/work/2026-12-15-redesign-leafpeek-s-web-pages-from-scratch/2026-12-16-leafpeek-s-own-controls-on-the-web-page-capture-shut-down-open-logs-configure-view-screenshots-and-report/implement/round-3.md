# Round 3: joined with the `main` of 26 December

Built 2026-12-26 in the worktree `.claude/worktrees/web-controls-2`, branch `web-controls-2`, from `main` at 014e94bc with `web-controls`
(0e6115d1) merged into it. Merging into `main` is left to whoever moves the item on. It answers no rejection.

## What `main` had already

None of the six controls was on the local page in another form, so nothing was dropped as a double. The problem report of the official web app
is that site's own, and stays there.

## What the joining changed

1. **The wait before a capture is no setting any more.** The core has no `capture_delay` since the overlay keeps its own choices. The
   page's field now begins with the wait last asked for on a page, which LeafPeek remembers until it ends: the view's `controls` has a new
   key, `wait`. The most is the overlay's own limit, written once. Typing in the field saves nothing.
2. **Show on game is gone from the page,** as on `main`. The settings that Shut down says would be lost name only Run and the forms' settings.
3. **`App` keeps `main`'s form** (a strip, notices, an app's own page and sentence), and the controls were put into it. A page without the view's `controls`
   shows the Overview at `#/controls`, also before a game is shared.
4. **In a window narrower than 1000 pixels the cards of Controls stand below each other.** They overlapped at a phone's width.
5. **The README's two pictures of the page** were made again, since the side bar has Controls now.

## Who can use the controls

| Who | What stops them | Shown by |
|---|---|---|
| Another web site, leafpeek.app included | 403: `Origin` must be the page that LeafPeek serves, and `Host` this computer. No answer allows another site to read it | `test_no_other_site_can_use_a_control`, 12 pairs |
| Another computer, also a listed one | 400: the connection's own address decides, never a header | `test_a_listed_computer_can_use_no_control…`, `test_no_header_makes_…` |
| A page with a path or a command of its own | The message holds neither; an unknown key is refused, and an owner must be one of the host's plugins | `test_a_wrong_shape…`, `test_an_owner_that_is_no_plugin_opens_nothing` |
| The official web app, the reader in the browser, `host-process` | `Host.view()` has no `controls`, and `Host.send()` refuses the messages; without them the page draws none | `test_a_server_with_no_controls…`, `controls.test.tsx` |

There is no token: `/send` has none today either, and the spec says why ("Safety"). Another program of the player's own on this computer can use
the controls, as it can already use everything else on the page. `leafpeek/host/page_link.py`, `web/library/src/share/`, `leafpeek/platform/` and the dependencies are unchanged.

Three rules were broken on purpose to see the tests fail: a control taken from any computer (14 failed), a wait of any length (5), and a wait not remembered (1).

## Test results

- 873 passed, 1 skipped (Windows only): 20 Python test files that the change touches or that lie near it, `test_reader_in_browser` and `test_built_app` among them.
- `npm test`: 1214 passed in the library and 14 in the local app, with the type checks. `npm run check:next`: passed.
- The official web app, after `npm run library`: `npm test`, 942 passed, with the type checks. Its `test:full` was not run, as nothing in its folder changed.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors.

The full suite and Windows were not run.

## What the plan or spec got wrong

- The spec's wait was the core's setting. It says now what the page does instead (the message, the view's table, criterion 14).
- The plan's steps on `capture_delay` describe the first round and were left as they are.
- The spec said nothing of narrow windows.

## Records

The five changed capabilities and the taxonomy's `web-app` were joined with `main`'s words. The README, `docs/displays.md`, `docs/plugins.md`,
`docs/compatibility.md` and the release note too; `docs/privacy.md` is new in this item.

## Not done

- **At a phone's width** the side bar takes 235 of 390 pixels on every page, as on `main`, so a part of the page lies beyond the edge. A phone reaches this page only with
  `browser-app --network`.
- The page was looked at in a browser without a window, with invented data and stand-ins for what is opened and captured. The real places, a real capture and Windows wait for the QA plan.
