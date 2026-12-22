# Spec: scroll bars that fit the dark page

## Capability changes

None.

## Problem

Nothing in the web library or the local app said what colour a scroll bar has, so the browser drew its light ones inside a dark page.

## Goals

- Every scroll bar in the library and the local app has the look's colours.
- A site that the library is used in keeps its own scroll bars and colours.

## Non-goals

- A light scheme: the look has only a dark theme. A second theme would bring its own colours to the same names.
- A plugin's own page in its frame, which has its own style.

## Design

- **`scrollbar-color`**, with the look's moss for the bar and nothing for the track, so the ground shows. The library sets it on its own
  elements; what is inside them inherits it.
- **The window's own bar** is not inside any element of the library, so the local app's `page.css` colours it.
- **`color-scheme: dark` was not chosen.** It also changes form fields and the ground of a plugin's frame.

| Browser | First version with `scrollbar-color` (MDN's compatibility data, read 2026-12-22) |
|---|---|
| Chrome, Edge | 121 |
| Firefox | 64 |
| Safari | 26.2 |

An older browser draws its usual bars.

## Acceptance criteria

1. The rules name only elements of the library, and take their colours from the look.
2. In a page of another site, that site's own scroller and window keep the browser's bars, while a table of the library has the look's.

## Risks

None known.
