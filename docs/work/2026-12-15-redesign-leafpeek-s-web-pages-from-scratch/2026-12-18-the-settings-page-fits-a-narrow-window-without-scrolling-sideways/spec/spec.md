# Spec: the Settings page fits a window 700 px wide

## Capability changes

None.

## Problem

Measured on main's build in a headless browser: at 700 px wide, the core's Settings page is 770 px wide. Beside the sidebar stand the
list of owners and the form, and a text field has a fixed width, so the field runs past the window's right edge.

Already at 800 px, the description beside a text field has no width left.

## Goals

- **The narrowest window the pages are meant for is 700 px wide.** At that width Settings does not scroll sideways, and nothing on
  it is cut off.

## Non-goals

- Phones, and windows under 700 px.
- The other pages. Long one-line rows on the Overview and on a plugin's page scroll inside their own card, as before.
- Windows 1000 px wide and wider, which look as before.

## Design

In a window under 1000 px wide:

- The owners are a row above the form, which wraps, instead of a column beside it.
- A text field or a list is as wide as a number field.

The limit is 1000 px because below it the description beside a text field gets narrower than about 190 px in the old layout. The
rule goes by the window's width, since the app fills the window.

## Acceptance criteria

1. At 700 px, the page's width is 700 px on the Settings of the core and of each plugin that comes with LeafPeek.
2. At 700 px, no element of those pages lies outside the window, and no text is wider than its place.
3. At 1000 px and wider, the layout is as before.

## Risks

- A long text, such as a data folder's path, shows less of itself in the narrower field. It scrolls inside the field, as it did.

## QA plan (for the orchestrator to post)

- Open Settings on the web page and make the window 700 px wide. Expected: no sideways scrolling, the owners in a row above the form,
  and every description readable.
- Make it wider than 1000 px. Expected: the owners beside the form, as before.
