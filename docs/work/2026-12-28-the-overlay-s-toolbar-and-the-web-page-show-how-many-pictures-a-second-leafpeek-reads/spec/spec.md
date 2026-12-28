# Spec: the toolbar and the web page show how many pictures a second LeafPeek reads

## Capability changes

- **Changed: `apps/overlay`.** The toolbar's handle says how many pictures a second LeafPeek reads.
- **Changed: `tools/plugins-web-page`.** The same stands under the version.
- **Changed: `official-web-app/plugin-pages`.** The same there.

## Problem

- The overlay does not say how fast LeafPeek reads. The page does, but only in its connection line ("Reading · 4 a second").
- With the higher setting the number is no longer nearly always 4, so it is worth a look.

## Goals

- A small `4 FPS` on the toolbar's handle, and under the version on the page.
- It never moves anything, and is drawn anew at most once a second on the toolbar.

## Non-goals

- What the computer could reach. The number is what is read.
- A new number from the host. The view has it: `reading.per_second` (`rust/host/src/core/view.rs:110`).
- The connection line on the page. It keeps its words, so the page says the number twice.
- A setting to hide the number.

## Design

### The number

It is the pictures read in the last 5 seconds, divided by 5 and rounded (`rust/engine/src/reading_status.rs:8`). There is none until pictures have come for 5 seconds.

### On the toolbar

- **Where:** in the handle, to the right of the leaf, in the look's smallest text and its quiet colour. The handle still drags the toolbar, also by the number.
- **Also when the drawings are hidden,** when only the handle and Show are left.
- **Its room is always the same:** as wide as the widest of `88 FPS`, `<1 FPS` and `– FPS`. So no number changes the toolbar's width. Above 99 it says `99 FPS`, which cannot happen with the limit of 60.
- **At most once a second:** the toolbar keeps the number that it shows for a second before it takes another.

| State | On the toolbar |
|---|---|
| Reading, with a number | `4 FPS` |
| Reading, less than 1 | `<1 FPS` |
| The first 5 seconds, no picture, no game | `– FPS`, at once |
| A view that says nothing of `reading`, as from an older program | The handle as it is today, without room for a number |

The last row also keeps the answers recorded from Python valid: no view in the overlay's answer book has `reading` (3,098 lines searched for its `per_second`).

### On the page

- **Where:** a second small line under `Version 0.4.0`, in the same type. One place, `Brand` (`web/library/src/pages/Sidebar.tsx:21`), serves both the page of `leafpeek run` and the official web app.
- **Its room is always there** where a version is shown, so nothing moves when it comes or goes.
- **While nothing is read there is no line.** The connection line right below says why. So it is also when the connection is lost or no game is shared.
- Less than 1 a second: `<1 FPS`.
- It changes with the view, 5 times a second at most. Nothing else moves with it.
- A screen reader is not told of each change. The connection line is the one that speaks.
- Pages outside the interface, such as Sign in, have no number.

### Pace

Neither display asks the host more often, and no view is sent for the number alone.

## Acceptance criteria

1. With `per_second` 4 the handle has the text `4 FPS`; with 0 `<1 FPS`; with null, `waiting` or `no_picture` `– FPS`. This also holds with the drawings hidden.
2. The toolbar's width and the place of each of its buttons are the same for 0, 4, 20, 60 and null.
3. When the view's number changes at every drawing for 10 seconds, the handle's text changes at most 10 times.
4. When reading stops, `– FPS` stands there at the next drawing.
5. A view without `reading` gives the same shapes as before the change. All of the overlay's recorded answers still agree.
6. The handle can be dragged by the leaf and by the number.
7. The page has `4 FPS` under the version while it reads, and no such line while it waits, while no game is shared, and after the connection was lost.
8. The page's connection line stands at the same height with and without the number.
9. The official web app shows it on its pages for players, and not on Sign in.

## Risks

- **The toolbar gets wider,** by about the width of `88 FPS`. In a small window it can take room from the cards.
- **The number stands twice on the page.** If the owner finds that too much, the connection line can say only "Reading".
- **Pictures in the README show the toolbar and the page,** and have to be made again.
