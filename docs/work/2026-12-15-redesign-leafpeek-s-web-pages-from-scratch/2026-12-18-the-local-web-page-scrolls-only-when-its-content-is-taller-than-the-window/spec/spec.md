# Spec: the local web page scrolls only when its content is taller than the window

## Capability changes

None. What the pages show and do stays the same.

## The cause, measured in a browser

`.lp-app` (`web/library/src/styles.css`) is at least as tall as the window (`min-height: 100vh`). The browser puts its own 8 px
margin around `body`, and nothing removed it. So the page was always 16 px taller than the window: in a window 800 px high, the
Overview was 816 px high.

## Decision

- **The local app sets `body { margin: 0; }`**, in a small stylesheet of its own, `web/local-app/src/page.css`, which `main.tsx`
  imports.
- **Not in the library.** It is also used inside other sites' pages (`web/next-check`), where a rule for `body` would change the
  whole site.
- **Not in the HTML.** The page's Content-Security-Policy (the list of what the browser may load) blocks styles written there.

## Not part of this

In a window 700 px wide, the Settings page also scrolls sideways, because its content is wider than the space beside the sidebar.
That was so before this change, and the margin is not its cause.

## Acceptance criteria

1. With content that fits, the page is exactly the window's height and width, on the Overview and on Settings, and the app
   reaches the window's edges.
2. In a window shorter than the content, the page still scrolls to the content's end.
3. The committed build holds the rule, and the library's stylesheet has no rule for `body`. A test checks both.
4. A release note under "Fixed".

## QA plan, for the owner

1. Open LeafPeek's web page in a window tall enough for the whole Overview. It should not scroll, and there should be no thin
   strip of another colour around the edges.
2. Make the window much shorter. The page should scroll down to the end of its content.
