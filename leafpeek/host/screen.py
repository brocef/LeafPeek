"""The overlay's drawing of a host's view (the new overlay layout's spec): the dock with a chip for each plugin, a card for each
plugin's panel, the notices, the plugins' shapes on the game, and the settings window. It reads the view, keeps where the player
put things and what else they chose about the overlay in `overlay.json` (`leafpeek.host.overlay_settings`), and does what the buttons say; `leafpeek.host.overlay_layout` decides
where everything goes and turns it into shapes. The player drags the dock by its mark, a card by its title bar, and the settings
window by its title bar."""

from __future__ import annotations

import logging
import math
import queue
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from leafpeek import desktop
from leafpeek.host import overlay_layout as layout
from leafpeek.host import settings_window
from leafpeek.host.host import MOST_WANTED
from leafpeek.host.overlay_layout import CardBox, Cards, DockItem, Notice, Rect, Sizes
from leafpeek.host.overlay_settings import MOST_DELAY, OverlaySettings
from leafpeek.host.plugins import SHORT_TITLE
from leafpeek.host.settings_window import Controls, SettingsWindow
from leafpeek.host.targets import RemoteTargets, Targets
from leafpeek.host.ui_parts import _holds, groups_of, read
from leafpeek.overlay import Shape

log = logging.getLogger("leafpeek")
SURE = 4.0  # seconds in which a second click shuts LeafPeek down
TOOLBAR = ""  # the dock's group in overlay.json (the toolbar's before the new layout, so its saved place still applies); cards have their plugin's name
WINDOW = "core"  # the settings window's group, which no plugin can have
REPORT_KEPT = 10.0  # seconds for which what opening a place reported is shown
SAY_AGAIN = 1.0  # seconds between two messages with the text size to a host that does not know it yet
WINDOW_BELOW = 4  # interface pixels between the dock and the settings window below it
NO_PICTURE = (100_000.0, 100_000.0)  # the picture's size before the first picture: nothing is moved to fit it
TONES = ("bad", "warning", "info")  # of a notice
ASK_AGAIN = 60.0  # seconds after which an icon still missing is asked for again: the host forgets what was asked when icons are turned off


def estimate(text: str, size: float, *, face: str, weight: int) -> float:
    """A width for a screen whose caller has not given it the canvas's measure (`Screen.measure`): only for tests and before the
    overlay exists. What is drawn is always measured by its canvas."""
    return len(text) * 0.62 * size


@dataclass(frozen=True)
class Group:
    """Drawings of a plugin that the player can hide together."""

    name: str
    description: str
    shown: bool


@dataclass(frozen=True)
class Shown:
    """A plugin's part of the view."""

    name: str
    title: str
    on: bool
    problem: str
    drawing: dict[str, list[dict[str, Any]]]  # its panel and shapes as `leafpeek.host.ui_parts.read` gives them, without the groups that are hidden
    shown: bool = True  # whether the player wants its shapes and panel drawn here
    short_title: str | None = None  # the dock's name for it
    groups: tuple[Group, ...] = ()  # of its drawings, in the order it declares them
    numbers: tuple[int, ...] = ()  # of each part of the panel in `drawing`, its number in the view's panel, which has those of the hidden groups too


def drawn(shape: dict[str, Any], scale: float = 1, picture: tuple[float, float] | None = None, measure: layout.Measure = estimate) -> list[Shape]:
    """A shape of the view (as `read` gives it) as the overlay draws it (the new overlay layout, "Shapes on the game"): an outline
    as a `Box` and a line as a `Line`, `thickness` its own (1 or 2) times the interface scale, dashed when `remembered`; a label as a
    glass surface or a chip with its text, its tone's mark first, kept inside the picture. Colours come from the shared look, or
    are the plugin's own."""
    return layout.game_shapes([shape], Sizes(scale, 1), picture, measure)


def _entries(given: Any) -> list[Mapping[str, Any]]:
    """The objects of a list in the view; whatever else a newer or an odd host sends there is left out."""
    return [one for one in given if isinstance(one, Mapping)] if isinstance(given, list) else []


def _notices(given: Any) -> list[tuple[str, str]]:
    """The caller's notices: (text, tone) pairs, one pair, or a text alone (a warning). Empty texts are left out."""
    if isinstance(given, str):
        return [(given, "warning")] if given else []
    if isinstance(given, tuple) and len(given) == 2 and all(isinstance(v, str) for v in given):
        given = [given]
    return [(text, tone if tone in TONES else "warning") for text, tone in given if text]


class Screen:
    def __init__(self, send: Callable[[Mapping[str, Any]], object], file: Path | None = None, capture: Callable[[], object] | None = None, *,
                 targets: Targets | None = None, opener: Callable[[desktop.Target, Callable[[str], object]], object] | None = None,
                 clock: Callable[[], float] = time.monotonic, pixels: Callable[[int], Any] | None = None) -> None:
        """`send` passes messages to the host. `file` keeps the overlay's own settings (`OverlaySettings`). `capture`, where
        the pictures are at hand, saves the newest one; the settings window then has a button for it. `targets` says what the window's
        Configure, Open logs, View screenshots, Report issue and Open web UI open (by default what is safe with the core elsewhere: no paths), and
        whether Shut down shuts LeafPeek down or closes only this overlay; `opener` opens them (`leafpeek.desktop.open`). `clock`
        gives the time for the layout's waits (tests move it). `pixels` gives the pixels of an item's icon that the view's `icons` names,
        from memory and at once (`ItemIcons.pixels`); without it, tables show names alone and no icon is asked for.

        Its caller sets `measure` (the canvas's: `Overlay.measure`) and `pointer` (`Overlay.pointer`) once the overlay exists."""
        self._send, self._capture = send, capture
        self._targets = targets if targets is not None else RemoteTargets()
        self._opener = opener if opener is not None else desktop.open
        self._clock = clock
        self._pixels = pixels
        self._versions: Mapping[str, str] | None = None  # the view's `icons`; None while icons are off or there are none
        self._kept: dict[int, tuple[str, Any]] = {}  # each icon drawn so far: its version and its pixels
        self._lacking: dict[int, None] = {}  # the items of the drawing under way that have no icon yet
        self._wanted: dict[int, float] = {}  # those asked for, and when
        self.measure: layout.Measure = estimate
        self.pointer: Callable[[], tuple[float, float] | None] = lambda: None
        self._window = SettingsWindow()
        self._reports: queue.SimpleQueue[tuple[str, str]] = queue.SimpleQueue()  # (text, tone) from any thread
        self._shown_reports: list[tuple[str, str, float]] = []  # each with when it goes
        self._layout = layout.Layout()
        self._dock_at = Rect(layout.DOCK_FALLBACK_X, layout.DOCK_Y, 0, 0)  # where the dock was last drawn, in pixels of the picture
        self._window_at: Rect | None = None  # where the settings window opened: it stays there while open
        self._plugins: list[Shown] = []
        self.hidden, self.scale = False, 1  # `hidden`: whether the player hid every drawing in play
        self._before_play = False  # whether the last view was of a screen before play
        self._opened = False  # whether the player opened the overlay on the screens before play that are shown now
        self.shut_down = False  # whether the player asked for it
        self._asked = -SURE  # when the button for it was clicked once
        self._picture: tuple[float, float] = NO_PICTURE
        self._more: set[str] = set()  # the cards whose "N more" is open; not kept
        self._scroll: dict[str, int] = {}  # each scrolling card's first line shown; not kept
        self._wheel_rest: dict[str, float] = {}  # each card's wheel turned by less than a whole line so far; not kept
        self._for_room: set[str] = set()  # the cards the layout last folded for want of room
        self._in_sight: dict[str, set[int]] = {}  # by each open card's plugin, the parts of its panel that were last drawn whole, by their numbers in the view
        self._unfold: set[str] = set()  # those the player unfolded anyway: drawn open, dimmed where there is no room; not kept
        self._own = OverlaySettings(file, lambda text: self._reports.put((text, "warning")))
        self._said: float | None = None  # when the host was last told the text size
        self._due: float | None = None  # when a delayed capture is taken
        self._size: str | None = None  # this size of the picture, by its name among the kept places; None before the first picture
        self._places: dict[str, tuple[float, float]] = {}  # of the groups that were dragged, in pixels of the game's interface, for this size of the picture

    # the overlay's own settings

    def _save(self) -> None:
        self._own.save(self._clock())

    @property
    def folded(self) -> set[str]:
        """The plugins whose cards are folded."""
        return self._own.folded

    @property
    def text_size(self) -> float:
        return self._own.text_size or 1.0

    @property
    def delay(self) -> int:
        """The Capture button's, in seconds."""
        return self._own.delay or 0

    def _say_text_size(self, view: Mapping[str, Any], now: float) -> None:
        """Tells the host the text size, by which plugins place their labels on the game: at the first view, and again when the view says
        that nobody told it, as after a new start of the host. An older host's view does not say."""
        if "text_size" in view and (self._said is None or view["text_size"] is None and now - self._said >= SAY_AGAIN):
            self._said = now
            self._send({"type": "text_size", "size": self.text_size})

    def leave(self) -> None:
        """For an overlay that ends while its host goes on: the host forgets the text size, and an overlay that stays then says its own.
        Without this, the plugins would go on placing their labels by the size of the one that went."""
        if self._said is not None:
            self._send({"type": "text_size", "size": None})

    # what the buttons do

    def _dragged(self, group: str, x: float, y: float) -> Callable[[float, float, bool], None]:
        """What moves a group drawn at (x, y), and saves its place when it is let go."""
        scale = self.scale

        def drag(dx: float, dy: float, done: bool) -> None:
            if group in self._places or dx or dy:  # a click alone moves nothing
                self._places[group] = ((x + dx) / scale, (y + dy) / scale)
                if self._size is not None:
                    self._own.places[self._size] = self._places  # only now, so that the sizes of a window being resized leave nothing behind
            if done:
                self._save()

        return drag

    def _place(self, group: str) -> tuple[float, float] | None:
        """Where the player put a group, in pixels of the picture, or None."""
        return (self._places[group][0] * self.scale, self._places[group][1] * self.scale) if group in self._places else None

    def _resize(self, factor: float) -> None:
        self._own.text_size = self._own.resized(factor)
        self._save()
        self._send({"type": "text_size", "size": self.text_size})

    def _shut_down(self) -> None:
        now = time.monotonic()
        self.shut_down, self._asked = now - self._asked < SURE, now

    def _press_capture(self) -> None:
        """At once, or after the delay, so that the mouse can be put on something first; a second click cancels it. A delayed
        capture closes the settings window, so that the game is uncovered; the countdown goes on in the dock."""
        if self._due is not None:
            self._due = None
        elif self.delay:
            self._due = time.monotonic() + self.delay
            self._window.close()
        else:
            self._capture()

    def _set_delay(self, change: int | None) -> None:
        """Changes the delay by a second, or sets it back to none."""
        self._own.delay = 0 if change is None else min(max(self.delay + change, 0), MOST_DELAY)
        self._save()

    def _counting(self) -> str:
        """Takes the delayed capture when it is due, and says how long is left until then."""
        if self._due is None:
            return ""
        left = self._due - time.monotonic()
        if left <= 0:
            self._due = None
            self._capture()
            return ""
        return f"Capture in {math.ceil(left)}"

    @property
    def minimized(self) -> bool:
        """Whether only the dock's grip and Show button are drawn: before play until the player opens the overlay there, and in play once they hid it."""
        return not self._opened if self._before_play else self.hidden

    def _minimize(self, on: bool) -> None:
        """What the player chose, for these screens before play or for play, whichever is shown now. Minimizing closes the settings window."""
        if self._before_play:
            self._opened = not on
        else:
            self.hidden = on
        if on:
            self._window.close()

    def _see_before_play(self, now: bool) -> None:
        """Takes in whether the view is of a screen before play. What the player opened there holds until play."""
        if now != self._before_play:
            self._before_play, self._opened = now, False
            if self.minimized:
                self._window.close()

    def _toggle(self) -> None:
        """The dock's Hide and Show: every drawing hidden, or shown again."""
        self._minimize(not self.minimized)

    def _hide_all(self) -> None:
        self._minimize(True)

    def _settings_button(self) -> None:
        """Opens or closes the settings window. While everything is hidden it shows everything again, and opens the window."""
        if self.minimized:
            self._minimize(False)
            if not self._window.open:
                self._window.toggle()
        else:
            self._window.toggle()

    def _open_settings(self) -> None:
        """"N more in Settings": the window, open."""
        if not self._window.open:
            self._window.toggle()

    def fold(self, name: str) -> None:
        """Folds a card to its title bar, or unfolds it; kept in overlay.json for every size of the picture. A card folded for want
        of room is unfolded anyway, for this run: the layout then places it open, dimmed if it still has no free place."""
        if name in self._for_room:
            self._unfold.add(name)
            self._for_room.discard(name)
            return
        self.folded.symmetric_difference_update({name})
        self._unfold.discard(name)
        self._save()

    def _more_or_fewer(self, name: str) -> None:
        self._more ^= {name}
        if name not in self._more:  # closed: it opens again at its first line
            self._scroll.pop(name, None)
            self._wheel_rest.pop(name, None)

    def _scroll_by(self, name: str, lines: int, most: int) -> None:
        """Moves a card's window by `lines`, within 0 and `most`, its last position at the drawing Up, Down or the wheel came
        from. A position past `most` (the card lost lines since) counts as `most`."""
        held = min(self._scroll.get(name, 0), most)
        self._scroll[name] = max(0, min(most, held + lines))

    def _wheel(self, name: str, steps: float, most: int) -> None:
        """A wheel turn over a scrolling card: each whole step is a line; the rest is kept for the next turn."""
        rest = self._wheel_rest.get(name, 0.0) + steps
        whole = int(rest)  # toward zero
        self._wheel_rest[name] = rest - whole
        if whole:
            self._scroll_by(name, whole, most)

    def _chip(self, plugin: Shown) -> Callable[[], None]:
        """A plugin's chip in the dock: opens the settings window at it when it has a problem, is off or is not shown; otherwise
        folds or unfolds its card."""
        def press() -> None:
            if plugin.problem or not plugin.on or not plugin.shown:
                self._window.open_at(plugin.name)
            else:
                self.fold(plugin.name)

        return press

    def _open(self, what: str, owner: str) -> None:
        """A button of the settings window that opens a place, or says where the thing is."""
        target = self._targets.where(what, owner)
        if isinstance(target, str):
            self._reports.put((target, "info"))
        else:
            self._opener(target, lambda text: self._reports.put((text, "info")))

    def _start(self, plugin: str, on: bool) -> None:
        """Start and Stop, which are the plugin's own setting."""
        self._send({"type": "setting", "owner": plugin, "name": "started", "value": on})

    def _show(self, plugin: str, group: str | None, shown: bool) -> None:
        """Whether this overlay draws a plugin, or with `group` one of its groups. Nobody else is told."""
        if group is None:
            self._own.shown[plugin] = shown
        else:
            self._own.groups.setdefault(plugin, {})[group] = shown
        self._save()

    def _shown(self, plugin: Mapping[str, Any]) -> Shown:
        """A plugin's part of the view, with what the player chose for it here."""
        name, short = plugin["name"], plugin.get("short_title")
        chosen = self._own.groups.get(name, {})
        groups = tuple(Group(group, given["description"], chosen.get(group, given["shown"])) for group, given in groups_of(plugin).items())
        shown, panel = {group.name: group.shown for group in groups} | chosen, plugin.get("panel")
        return Shown(name, plugin["title"], plugin["on"], plugin["problem"],
                     read({**plugin, "web_panel": None, "overview": None}, chosen),  # the parts for web pages are not drawn here, so they are not read at every view
                     self._own.is_shown(name), short[:SHORT_TITLE] if isinstance(short, str) else None,
                     groups, tuple(number for number, part in enumerate(panel if isinstance(panel, list) else ()) if _holds(part, shown)))

    def _take_reports(self, now: float) -> list[tuple[str, str, float]]:
        """Empties the queue of reports, on the main thread, and gives those still shown, each with when it goes."""
        while True:
            try:
                text, tone = self._reports.get_nowait()
            except queue.Empty:
                break
            self._shown_reports = [r for r in self._shown_reports if r[0] != text] + [(text, tone, now + REPORT_KEPT)]
        self._shown_reports = [r for r in self._shown_reports if now < r[2]]
        return self._shown_reports

    # items' icons

    def _icon(self, item: int) -> Any:
        """The pixels of the icon of an item that is being drawn, or None while it is not there: then it is asked for afterwards."""
        version = self._versions.get(str(item)) if self._versions is not None else None
        if version is None:
            self._lacking[item] = None
            return None
        kept = self._kept.get(item)
        if kept is None or kept[0] != version:
            pixels = self._pixels(item) if self._pixels is not None else None
            if pixels is None:  # icons were turned off since this view
                return None
            kept = self._kept[item] = version, pixels
        return kept[1]

    def _ask(self, now: float) -> None:
        """Asks the host for the icons that the last drawing lacked, each at most once in ASK_AGAIN."""
        self._wanted = {item: at for item, at in self._wanted.items() if now - at < ASK_AGAIN}
        ids = [item for item in self._lacking if item not in self._wanted]
        self._lacking.clear()
        self._wanted.update(dict.fromkeys(ids, now))
        for at in range(0, len(ids), MOST_WANTED):
            self._send({"type": "icons", "ids": ids[at:at + MOST_WANTED]})

    # the drawing

    def shapes(self, view: Mapping[str, Any], notices: Any = ()) -> list[Shape]:
        """What the overlay draws for this view. `notices` are the caller's, as (text, tone) pairs (bad, warning or info), one
        pair, or a text alone, which is a warning."""
        self.scale = view["scale"]
        picture = view.get("picture")
        self._picture = (float(picture[0]), float(picture[1])) if picture else NO_PICTURE
        self._see_before_play(view.get("before_play") is True)  # an older host does not say
        now = self._clock()
        if self._own.take_over(view):
            self._save()
        self._own.keep_trying(now)
        self._say_text_size(view, now)
        self._size = "x".join(map(str, picture)) if picture else None  # nothing can be moved before the first picture
        self._places = self._own.places.get(self._size, {}) if self._size is not None else {}
        self._plugins = [self._shown(p) for p in view["plugins"]]
        icons = view.get("icons")  # an older host sends none
        self._versions = icons if self._pixels is not None and isinstance(icons, Mapping) else None
        if self._versions is None:
            self._wanted.clear()  # the host forgets what was asked for when icons are turned off
        if not self._window.open or self.minimized:
            self._window_at = None
        sizes = Sizes(self.scale, self.text_size)
        reports = self._take_reports(now)  # also while hidden, so that reports never pile up
        notices = self._all_notices(view, _notices(notices), reports)
        counting = self._counting()
        if self.minimized:
            waiting = next((n.tone for n in layout.ordered(notices) if n.tone in ("bad", "warning")), None)
            items = [self._grip(), DockItem("button", "Show", self._toggle, dot=waiting)]
            return self._dock_only(items, sizes, view, now)
        found: list[Shape] = []
        for plugin in self._plugins:
            if plugin.shown:
                found += layout.game_shapes(plugin.drawing["shapes"], sizes, picture and self._picture, self.measure)
        found += self._layout_shapes(view, sizes, notices, counting, now)
        if self._window.open:  # last, so that it is drawn above everything else
            found.append(self._dialog(reports[-1][0] if reports else ""))
        return found

    def _all_notices(self, view: Mapping[str, Any], given: list[tuple[str, str]], reports: list[tuple[str, str, float]]) -> list[Notice]:
        """Each plugin's problem (bad), the host's notices, the caller's, and the screen's own reports with their seconds left."""
        found = [Notice(p.problem, "bad") for p in self._plugins if p.problem]
        host = view.get("notices")
        if isinstance(host, list):
            found += [Notice(n["text"], n["tone"] if n.get("tone") in TONES else "warning") for n in host
                      if isinstance(n, Mapping) and isinstance(n.get("text"), str) and n["text"]]
        elif isinstance(view.get("notice"), str) and view["notice"]:  # an older host
            found.append(Notice(view["notice"], "warning"))
        found += [Notice(text, tone) for text, tone in given]
        now = self._clock()
        found += [Notice(text, tone, left=until - now) for text, tone, until in reports]
        return found

    def _grip(self) -> DockItem:
        return DockItem("grip", drag=self._dragged(TOOLBAR, self._dock_at.x, self._dock_at.y))

    def _dock_items(self, counting: str) -> list[DockItem]:
        items = [self._grip()]
        chips = []
        for plugin in self._plugins:
            has_card = bool(plugin.drawing["panel"])
            if not (has_card or not plugin.on or plugin.problem):
                continue
            if plugin.problem:
                dot = "bad"
            elif not plugin.on:
                dot = "off"
            elif plugin.name in self.folded or plugin.name in self._for_room or not plugin.shown:
                dot = "folded"
            else:
                dot = "on"
            label = layout.chip_label(Sizes(self.scale, self.text_size), self.measure, plugin.short_title, plugin.title)
            chips.append(DockItem("chip", label, self._chip(plugin), dot=dot))
        items += chips
        if chips:
            items.append(DockItem("divider"))
        if counting:
            items.append(DockItem("quiet", counting, self._press_capture))
        items += [DockItem("button", "Settings", self._settings_button), DockItem("button", "Hide", self._toggle)]
        return items

    def _areas(self, view: Mapping[str, Any], sizes: Sizes, now: float) -> tuple[list[layout.KeepOut], float | None]:
        seen, right_now = layout.view_areas(view), layout._number(view.get("minimap_right"))
        areas, minimap_right = self._layout.steady.update(seen, right_now, now)
        picture = self._layout.minimap_picture.update(seen.get("minimap"), right_now, layout._number(view.get("minimap_bottom")), sizes,
                                                      self._picture, now)
        return layout.keep_out(view, sizes, self._picture, areas, minimap_right, picture), minimap_right

    def _dock_only(self, items: list[DockItem], sizes: Sizes, view: Mapping[str, Any], now: float) -> list[Shape]:
        keep, minimap_right = self._areas(view, sizes, now)
        size = layout.dock_size(items, sizes, self.measure)
        placed = self._layout.place(self._picture, keep, sizes, size, self._place(TOOLBAR), minimap_right, None, [], None, now)
        self._dock_at = placed.dock.rect
        items[0] = self._grip()
        return self._dimmed(layout.dock_shapes(items, sizes, self.measure, placed.dock.rect.x, placed.dock.rect.y), placed.dock)

    def _dimmed(self, shapes: list[Shape], placed: layout.Placed) -> list[Shape]:
        """Drawn faint where it was placed dimmed, unless the mouse is over it."""
        return layout.dimmed(shapes) if placed.dimmed and not placed.rect.holds(self.pointer()) else shapes

    def _layout_shapes(self, view: Mapping[str, Any], sizes: Sizes, notices: list[Notice], counting: str, now: float) -> list[Shape]:
        keep, minimap_right = self._areas(view, sizes, now)
        items = self._dock_items(counting)
        dock = layout.dock_size(items, sizes, self.measure)
        block = layout.notice_block(notices, sizes, self.measure)
        cards_maker = Cards(sizes, self.measure, time.time(), self._icon if self._versions is not None else None)
        cards = []
        for plugin in self._plugins:
            if plugin.drawing["panel"] and plugin.shown:
                click = lambda id, name=plugin.name: lambda: self._send({"type": "click", "plugin": name, "id": id})  # noqa: E731
                cards.append(layout.make_card(plugin.name, plugin.title, plugin.drawing["panel"], cards_maker, click))
        boxes = [CardBox(c.name, c.width, lambda cap, c=c: layout.card_height(c, sizes, cap, c.name in self.folded),
                         c.units, c.name in self.folded, c.name in self._more, self._place(c.name), c.name in self._unfold,
                         lambda cap, c=c: layout.card_height(c, sizes, cap, c.name in self.folded, True)) for c in cards]
        window = self._window_rect(sizes) if self._window.open else None
        placed = self._layout.place(self._picture, keep, sizes, dock, self._place(TOOLBAR), minimap_right,
                                    (block.width, block.height) if block else None, boxes, window, now)
        self._dock_at = placed.dock.rect
        self._for_room = {name for name, where in placed.cards.items() if where.folded}
        items = self._dock_items(counting)  # again, with the grip where the dock now is and the dots of cards folded for room
        found: list[Shape] = []
        budget, numbers, self._in_sight = layout.MOST_BUTTONS, {p.name: p.numbers for p in self._plugins}, {}
        for card in cards:
            where = placed.cards[card.name]
            folded = card.name in self.folded or where.folded
            scroll = layout.Scroll(self._scroll.get(card.name, 0), lambda lines, most, name=card.name: self._scroll_by(name, lines, most),
                                   lambda steps, most, name=card.name: self._wheel(name, steps, most))
            shapes, used = layout.card_shapes(card, sizes, self.measure, where.rect, where.cap, folded, where.opened and not folded,
                                              budget, lambda name=card.name: self.fold(name), lambda name=card.name: self._more_or_fewer(name),
                                              self._dragged(card.name, where.rect.x, where.rect.y), scroll)
            if not folded:
                self._in_sight[card.name] = {numbers[card.name][at] for at in layout.parts_in_sight(card, sizes, where.cap, where.opened, scroll)}
            budget -= used
            found += self._dimmed(shapes, where)
        self._ask(now)
        if block is not None and placed.notices is not None:
            found += self._dimmed(layout.notice_shapes(block, sizes, self.measure, placed.notices.rect.x, placed.notices.rect.y,
                                                       self._open_settings), placed.notices)
        if text := self._unread_now(view):
            line = layout.now_line(text, sizes, self.measure)
            taken = [*(where.rect for where in placed.cards.values()), *([window] if window is not None else [])]
            clear = layout.beside_the_minimap(keep, minimap_right, sizes)
            where = layout.now_place(line, placed.dock.rect, placed.notices.rect if placed.notices is not None else None, clear, taken, sizes, self._picture)
            if where is not None:
                found += self._dimmed(layout.now_shapes(line, sizes, where.rect.x, where.rect.y), where)
        found += self._dimmed(layout.dock_shapes(items, sizes, self.measure, placed.dock.rect.x, placed.dock.rect.y), placed.dock)
        return found

    def _unread_now(self, view: Mapping[str, Any]) -> str:
        """What does not read now (the view's `now`), in one line: what the player can do something about first. Left out is what a plugin tells itself in
        parts of its panel that are drawn here now: not on a folded card, in a hidden group, or behind "N more". "" where all reads, and from an older host."""
        fine = {p.name for p in self._plugins if p.on and not p.problem}

        def told(by: Mapping[str, Any]) -> bool:
            name, each = by.get("plugin"), by.get("at")
            if not isinstance(name, str) or name not in fine or not isinstance(each, list) or not each:
                return False
            drawn = self._in_sight.get(name, set())
            return all(isinstance(parts, list) and any(type(at) is int and at in drawn for at in parts) for parts in each)

        left = [one for entry in _entries(view.get("now")) for one in _entries(entry.get("unread"))
                if isinstance(one.get("short"), str) and one["short"] and not any(told(by) for by in _entries(one.get("told_by")))]
        return min(left, key=lambda one: not one.get("do"), default={"short": ""})["short"]

    def _window_rect(self, sizes: Sizes) -> Rect:
        """The settings window, where the player left it for this size of the picture, or just below the dock's left end where it
        opened; always inside the picture, its top-left corner first when the picture is smaller. It stays where it opened while
        it is open, though the dock grows with the text size, so that its buttons stay under the mouse."""
        s, capture = self.scale, self._capture is not None
        width, height = settings_window.WIDTH * s, settings_window.height(capture) * s
        kept = self._place(WINDOW)
        if kept is not None:
            left, top = kept
        elif self._window_at is not None:
            left, top = self._window_at.x, self._window_at.y
        else:
            left, top = self._dock_at.x, self._dock_at.bottom + WINDOW_BELOW * s
        self._window_at = layout.inside(Rect(left, top, width, height), self._picture)
        return self._window_at

    def _dialog(self, report: str) -> Shape:
        rect = self._window_rect(Sizes(self.scale, self.text_size))
        asked = time.monotonic() - self._asked < SURE
        if self._targets.local:
            shut_down = "Click again to shut down" if asked else "Shut down"
        else:
            shut_down = "Click again to close" if asked else "Close overlay"
        capture = self._capture is not None
        controls = Controls(text_size=self.text_size, delay=self.delay, capture=capture, page=bool(self._targets.page), capture_text="Cancel capture" if self._due is not None else "Capture",
                            shut_down_text=shut_down, notice=report, drag=self._dragged(WINDOW, rect.x, rect.y), start=self._start, show=self._show, open=self._open,
                            resize=self._resize, press_capture=self._press_capture, set_delay=self._set_delay, hide_all=self._hide_all,
                            shut_down=self._shut_down)
        return self._window.dialog(rect.x, rect.y, self.scale, self._plugins, controls)
