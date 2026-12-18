# Implement round 1

Built on the Mac, on branch `page-scroll`, from main a6dd5bdb.

## The change

- `web/local-app/src/page.css` is new and holds one rule, `body { margin: 0; }`. `main.tsx` imports it.
- The local app is built again into `leafpeek/host/web/app/`.
- The library, the HTML and the Content-Security-Policy are unchanged.

## Measured

In a headless Chrome 159 with its own temporary profile, on a host started from this branch with a temporary data folder and no
pictures of the game. Page size is the document's `scrollWidth` x `scrollHeight`, in pixels.

| Page | Window | Page before | Page after | Scrolls down after |
|---|---|---|---|---|
| Overview | 1280 x 3000 | 1280 x 3016 | 1280 x 3000 | no |
| Overview | 1280 x 800 | 1280 x 816 | 1280 x 800 | no |
| Overview | 1280 x 300 | 1280 x 803 | 1280 x 787 | yes, by 487, to the end |
| Overview | 700 x 3000 | 700 x 3016 | 700 x 3000 | no |
| Settings | 1280 x 3000 | 1280 x 3016 | 1280 x 3000 | no |
| Settings | 1280 x 800 | 1280 x 1198 | 1280 x 1182 | yes, by 382, to the end |
| Settings | 1280 x 300 | 1280 x 1198 | 1280 x 1182 | yes, by 882, to the end |
| Settings | 700 x 3000 | 778 x 3240 | 770 x 3224 | yes, by 224, to the end |

Before, the app began 8 px from the window's left and top edges, with a white strip around it. After, it begins at the edges and
is as wide as the window.

**Left as it is:** Settings in a window 700 px wide scrolls sideways, by 78 px before and 70 px after. Its content is wider than
the space beside the sidebar, which is another cause and not a rule of this kind.

## Test

`test_the_page_has_no_margin_around_the_app` in `tests/test_built_app.py`: a stylesheet the built page links has a `body` rule
with no margin, and the library's stylesheet has no `body` rule. It failed on the build from before the change. It reads the
files and does not lay the page out; the table above is what shows that the page fits.

## Checks

- `npm test`: exit 0; 404 tests of the library and 6 of the local app passed, and the type checks.
- `tests/test_built_app.py` and `tests/test_web_page.py`: 105 passed. The whole Python suite was not run.
- `leafpeek check-rules leafpeek/`: no forbidden names.
- `tcw validate`: clean.

## Documents

A release note under "Fixed". `docs/design.md` and the capabilities say nothing about this, so they are unchanged.
