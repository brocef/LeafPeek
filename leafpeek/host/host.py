"""The core and the plugins for one player, with any number of displays, or none (design section 12.5, docs/displays.md)."""

from __future__ import annotations

import contextlib
import dataclasses
import logging
import os
import queue
import sys
import threading
import time
from collections.abc import Callable, Iterable, Mapping
from pathlib import Path
from types import MappingProxyType
from typing import TYPE_CHECKING, Any

import leafpeek.plugins
from leafpeek import held
from leafpeek.engine.asking import Asking
from leafpeek.engine.glyphs import CHOICES
from leafpeek.engine.inputs import FrameInput
from leafpeek.engine.loop import Engine, Looked
from leafpeek.frames.data import chosen_data_folder
from leafpeek.helpers import BUILT_IN
from leafpeek.host import early, logs
from leafpeek.host import plugins as bridge
from leafpeek.host.collecting import REPORT_WAIT
from leafpeek.host.hide import Hide
from leafpeek.host.now import Now
from leafpeek.host import settings as declared
from leafpeek.host.ui_parts import BIGGEST  # the largest page offset: JavaScript and Python's floats both hold it exactly

if TYPE_CHECKING:
    from leafpeek.host.item_icons import ItemIcons  # a host without icons never loads it

log = logging.getLogger("leafpeek")
STOP_WAIT = 5.0  # seconds `stop` waits for the host's own thread to finish its step
INTERVAL = 0.1  # seconds between two messages with the state to the plugins
SIZES = (0.6, 2.5)  # smallest and largest text of an overlay, compared with the usual size
PANEL = Path(__file__).with_name("web") / "panel.html"
CORE = bridge.CORE
RATE_SETTING = "pictures_per_second"
TOLD = 10.0  # seconds for which the view's notice shows a problem with the settings
ADDED = declared.ADDED  # the setting the core gives every plugin
_BEGIN = object()  # among the messages, where `begin` was called; no display can send it
MOST_WANTED = 500  # items' icons a display may ask for in one message
SURFACES = ("window", "monitor", "browser")  # the kinds of share that displays know, in the browser's words: a window, a whole screen, a tab
ODD_SURFACES = 5  # how many other kinds are logged and kept, since a page can say another one with each picture
LONGEST_TYPED = 200  # letters a display may pass on from an `input` part
ALWAYS_READ = frozenset({"status_bar", "minimap", "change_channel"})  # the panels that are read whoever needs them
# What the view's `values` can hold, by the game state's own names.
STATUS_BAR_VALUES = ("level", "exp", "exp_percent", "hp", "hp_max", "mp", "mp_max", "character_name", "character_name_folded", "job")


def _sendable(value: Any, longest: int) -> bool:
    """Text a display may pass to a plugin: at most `longest` letters, and no half a letter (a lone UTF-16 surrogate), which could
    not be written to the plugin as UTF-8."""
    if not isinstance(value, str) or len(value) > longest:
        return False
    try:
        value.encode()
    except UnicodeEncodeError:
        return False
    return True


FONT_SET_CHOICES = f"{', '.join(CHOICES[:-1])} or {CHOICES[-1]}"  # "auto, crossover or windows", for both refusals of a font_set


def font_set_of(value: Any) -> tuple[str, list[str]]:
    """The core's `font_set` setting as the engine takes it, and why it is not used, if so."""
    if value in CHOICES:
        return value, []
    return "auto", [f"settings/core.yaml: font_set must be {FONT_SET_CHOICES}, not {value!r}; auto is used"]


class Host:
    """`view()` and `send()` can be called from any thread."""

    # What a host without threads has otherwise (leafpeek.host.driven): how a plugin is run, None for a program of its own; and the
    # pause between two tries at replacing a settings file.
    _runs_as: type[bridge._Process] | None = None
    _pause: Callable[[float], object] = staticmethod(time.sleep)
    _opening_pause: Callable[[float], object] = staticmethod(time.sleep)  # at the start and the stop, where a host without threads waits for a held file too

    @staticmethod
    def _usual_rate(frames: FrameInput, browser: bool) -> int | None:
        """The pictures a second without a choice, which is the default of `pictures_per_second`; None where neither this host nor a program
        that follows its settings sets the pace, and the setting then does not exist."""
        return frames.usual_rate

    def __init__(self, frames: FrameInput, folder: str | Path, plugins: Iterable[str | Path] = (), browser: bool = False, *,
                 settings_folder: str | Path | None = None, local: bool = False,
                 log_file_kb: int | None = None, log_files_kept: int | None = None, development: Path | None = None, collector: Any = None,
                 font_set: str | None = None, learned: str | Path | None = None, hide_computer: bool = False,
                 checking: bool = False, icons: ItemIcons | None = None, asking: Asking | None = None, reads: Iterable[str] | None = None) -> None:
        """Everything it writes is in `folder`, and its settings in `folder / "settings"` unless `settings_folder` says otherwise.
        `plugins` are folders with more plugins. `browser` says that the pictures come through a browser's screen sharing.
        `local` says that it runs on the player's own computer (`leafpeek run`), so that settings marked `local` exist.
        `log_file_kb` and `log_files_kept`, when given, are used instead of the settings (`leafpeek host-process`'s arguments); the logs
        are in `folder / "logs"`. `development` is the folder of the Development plugin (`leafpeek run` with LEAFPEEK_DEVELOPMENT=1),
        searched last; a plugin found there may collect for collection tasks through `collector` (leafpeek.host.collecting), and no
        other plugin may (design section 12.5). `font_set`, when given (`leafpeek run --font-set`), is used instead of the setting.
        `learned` is a folder of items that the same player's `leafpeek run` learned, which name items in a browser's pictures too; it is
        only read (`Engine`). A program that runs hosts for several players must never name one player's folder for another. `hide_computer` is for a player who is not at this computer
        (`leafpeek host-process`): the logs, the view's texts and the problems told to plugins do not say where things are on it, and
        `start` prints that on standard error instead (leafpeek.host.hide). `checking` reads the pictures and runs no plugin until
        `begin`, so that a player can first see whether the game is read well. `icons` fetches the items' icons that displays show and
        keeps them; the host closes it in `stop`. Without it, names show alone and the setting `item_icons` does not exist.
        `asking` is the engine's (`Engine`): what a program that sends only what changed is asked for. `reads` names the panels that the program itself uses, as
        a plugin's `reads` does (docs/plugins.md): with it, only these, the status bar, the minimap and what the plugins that are on use are read. Without it
        everything is, since the program can take any value from `engine`. `()` is for a program that takes none. ValueError for a panel that LeafPeek does not know.
        `leafpeek.held.StillHeld` when another program keeps the core's settings file open."""
        self._reads = None if reads is None else frozenset(reads)
        if unknown := sorted((self._reads or frozenset()) - set(bridge.PANELS)):
            raise ValueError(f"reads must name panels, which are {', '.join(bridge.PANELS)}, not {unknown[0]!r}")
        self.folder = Path(folder).expanduser().absolute()  # a plugin runs in a folder of its own
        self.settings_folder = Path(settings_folder).expanduser().absolute() if settings_folder is not None else self.folder / "settings"
        self.local = local
        self._icons = icons
        more = [Path(p).expanduser().absolute() for p in plugins]
        self._hide = Hide.for_host(self.folder, more) if hide_computer else None
        manifests = bridge.find([Path(leafpeek.plugins.__file__).parent, *more,
                                 *([development] if development is not None else [])])
        if development is not None:
            manifests = self._allow_development(manifests, development, collector is not None)
        self._told: list[list[Any]] = []  # each report as [text, its log level, until when a display shows it]
        self._log: logging.Handler | None = None
        self._detach: Any = None  # what takes the core's log off the `leafpeek` logger
        self._files, problems = self._open_settings(manifests, self._usual_rate(frames, browser))
        self._values = {owner: MappingProxyType(dict(file.values)) for owner, file in self._files.items()}
        kb, kept = logs.sizes(self._values[CORE])
        self.log_sizes = (kb if log_file_kb is None else log_file_kb, kept if log_files_kept is None else log_files_kept)
        self.logs = self.folder / "logs"
        if icons is not None:
            icons.turn(self._values[CORE]["item_icons"])
        self._frames, self._browser = frames, browser
        self._odd_surfaces: set[str | None] = set()  # what browsers said they share that no display knows, once it was logged
        if RATE_SETTING in self._values[CORE]:
            frames.set_rate(self._values[CORE][RATE_SETTING])
        chosen, problem = font_set_of(self._values[CORE].get("font_set", "auto"))
        problems += problem
        # The newest picture is kept only for development mode's reports, which only a collector saves; so are the samples of
        # the bold letters (`leafpeek description-font`).
        self.engine = Engine(frames=frames, helpers=BUILT_IN, learn=self.folder / "items", browser=browser,
                             font_set=chosen if font_set is None else font_set, keep_last_picture=collector is not None,
                             keep_samples=self.folder / "samples" if collector is not None else None, learned=learned, asking=asking)
        read_from = getattr(collector, "read_from", None)
        if read_from is not None:
            read_from(self.engine)
        self._now = Now(self.engine._panel_of)
        self._collector = collector
        self._plugins = bridge.Plugins(manifests, self.folder / "plugin-data", self.engine.subscribe, lambda name: self._values[name],
                                       logs=self.logs / "plugins", sizes=self.log_sizes, collector=collector, hide=self._hide, held=checking, run=self._runs_as)
        hear = getattr(collector, "hear", None)
        if hear is not None:
            hear(self._plugins.reports)
        self._checking, self._begin_lock = checking, threading.Lock()
        self._by_name = {p.manifest.name: p for p in self._plugins.all}
        self._events = self.engine.subscribe(("problem", "capture_resumed", "game_window_found", "game_window_lost"))
        self._unread: dict[str, str] = {}  # why each plugin's page could not be found or read, as the log last said it
        self._unread_lock = threading.Lock()  # the views and a request for a page come from different threads
        self._notice, self._scale = "", 1
        self._text_size: float | None = None  # what an overlay said last, None again when one goes; only remembered, as it is the overlay's own setting
        self._seen: tuple[Any, int] | None = None  # the game's picture's size and scale, as the log last said them
        self._messages: queue.SimpleQueue[Any] = queue.SimpleQueue()
        self._changed, self._stopped = threading.Event(), threading.Event()
        self._thread = threading.Thread(target=self._run, name="leafpeek host", daemon=True)
        self._report(problems)
        self._not_needed: tuple[str, ...] | None = None  # the panels that are not read; None before `_need` first said it
        self._need()

    def _need(self) -> None:
        """Tells the engine which panels somebody needs now, and the log when that changes. It goes by which plugins are on."""
        by_plugins = self._plugins.needed()
        needed = frozenset(bridge.PANELS) if self._reads is None or by_plugins is None else ALWAYS_READ | self._reads | by_plugins
        not_needed = tuple(panel for panel in bridge.PANELS if panel not in needed)
        if not_needed == self._not_needed:
            return
        self.engine._need(needed if not_needed else None)
        before, self._not_needed = self._not_needed, not_needed
        if before is not None:  # the first time the log is not open yet: `start` says it
            self._say_what_is_read()

    def _say_what_is_read(self) -> None:
        needed, not_needed = [panel for panel in bridge.PANELS if panel not in self._not_needed], self._not_needed
        log.info("what is read: %s; not read, since no plugin that is on needs it: %s", ", ".join(needed), ", ".join(not_needed) or "nothing")

    @staticmethod
    def _allow_development(manifests: list[bridge.Manifest], development: Path, collecting: bool) -> list[bridge.Manifest]:
        """Gives the plugins found in the development folder leave to collect, when there is a collector; says in the core's log when
        that folder gave no plugin."""
        if any(m.folder.parent == development for m in manifests):
            return [dataclasses.replace(m, collects=True) if collecting and m.folder.parent == development else m for m in manifests]
        # `os.path.exists` is False on every Python for a folder that cannot be opened, where 3.13's `Path.exists` raises; `find` said why.
        own = sorted(p for p in development.iterdir() if os.path.exists(p / "plugin.yaml")) if development.is_dir() else []
        first = {m.name: m for m in manifests}
        for path in own:
            if path.name in first:
                log.warning("development mode is on, but the plugin %s in %s was found first, so the one in %s is not used",
                            path.name, first[path.name].folder, path)
        if not own:
            log.warning("development mode is on, but this copy of LeafPeek has no Development plugin")
        return manifests

    def _open_settings(self, manifests: list[bridge.Manifest], usual_rate: int | None) -> tuple[dict[str, declared.File], list[str]]:
        """Makes or reads the core's file and each plugin's, and tells which of its groups are left out. Settings marked `local` are left out unless the host is local,
        `item_icons` from a host that has no icons, and `pictures_per_second` without a `usual_rate`, which is its default here. Until the
        player chooses, its file says `auto`, since the next host to use the file may have another usual rate."""
        wanted = lambda found: [s for s in found if self.local or not s.local]  # noqa: E731
        core, problems = declared.core_declarations()
        core = [dataclasses.replace(s, default=usual_rate, automatic=True) if s.name == RATE_SETTING else s
                for s in core if s.name != RATE_SETTING or usual_rate is not None]
        files = {CORE: declared.File(self.settings_folder / "core.yaml", "settings/core.yaml", "LeafPeek's core",
                                     [s for s in wanted(core) if s.name != "item_icons" or self._icons is not None], sleep=self._pause)}
        for manifest in manifests:
            own, refused = declared.declarations(manifest.settings, manifest.name)
            problems += [*refused, *manifest.group_problems]
            files[manifest.name] = declared.File(self.settings_folder / "plugins" / f"{manifest.name}.yaml", f"settings/plugins/{manifest.name}.yaml",
                                                 manifest.title, declared.for_plugin(manifest.on, wanted(own)), sleep=self._pause,
                                                 turned_off_once=manifest.name in declared.TURNED_OFF_ONCE)
        problems += files[CORE].open(sleep=self._opening_pause)
        if files[CORE].held_back:  # the defaults would delete, record or download against what the player chose
            raise held.StillHeld(files[CORE].path, "your settings")
        tries = held.TRIES
        for owner, file in files.items():
            if owner != CORE:
                problems += file.open(tries, self._opening_pause)
                if file.held_back:  # one second in all, also when a program holds the whole folder
                    tries = 1
        return files, problems + self._data_folder_problem(files[CORE].values)

    def _data_folder_problem(self, core: Mapping[str, Any]) -> list[str]:
        """The same check as `leafpeek.frames.data.data_folder()`, which reads the setting quietly."""
        if "data_folder" not in core:
            return []
        why = chosen_data_folder(core["data_folder"], self.settings_folder.parent)[1]
        return [f"settings/core.yaml: {why}"] if why else []

    def settings_file(self, owner: str) -> Path:
        """The settings file of `owner`, "core" or a plugin's name, which "Configure" opens. KeyError for an owner it does not have."""
        return self._files[owner].path

    @property
    def core_settings(self) -> Mapping[str, Any]:
        """The core's current values. Safe to read from any thread: a change gives a new mapping."""
        return self._values[CORE]

    def start(self) -> None:
        """Opens the core's log, which starts with two lines of its own and then what was logged before it opened (`early`)."""
        self._log = self._open_log()
        if self._hide is not None:
            self._tell_operator(self._hide)
        if self._log is not None:
            for line in (logs.started_line(), self.where(self.settings_folder, self.folder)) if self._hide is None else (logs.started_line(short=True),):
                self._log.handle(log.makeRecord(log.name, logging.INFO, __file__, 0, line, (), None))
        early.release(self._log)
        if self._log is not None:
            self._detach = logs.attach(self._log)
        for plugin in self._plugins.all:
            if not plugin.manifest.says_reads:
                log.info("the plugin %s does not say in its plugin.yaml which panels it uses (`reads`), so everything is read while it is on", plugin.manifest.name)
        self._say_what_is_read()
        for told in self._told:
            told[2] = time.monotonic() + TOLD  # from when a display can show it
        self._begin_running()

    def _begin_running(self) -> None:
        self.engine.start()
        self._thread.start()

    def _tell_operator(self, hide: Hide) -> None:
        """On standard error, what a player's log leaves out: with it, every line of that log can be read back in full."""
        with contextlib.suppress(Exception):
            for line in (logs.started_line(), f"settings in {self.settings_folder}, data in {self.folder}", hide.legend()):
                print(line, file=sys.stderr, flush=True)

    def for_player(self, text: str) -> str:
        """A text as this host's player may see it: without this computer's folders when it hides them, else as it is."""
        return text if self._hide is None else self._hide(text)

    def _open_log(self) -> logging.Handler | None:
        """The core's log, `<folder>/logs/core.log`. Its folder is made when the first line is written."""
        return logs.LogFile(self.logs / "core.log", *self.log_sizes, hide=self._hide)

    @staticmethod
    def where(settings: Path, data: Path) -> str:
        """The log line saying where the settings and the data are, with the home folder written as ~."""
        return f"settings in {logs.shown(settings)}, data in {logs.shown(data)}"

    def stop(self) -> None:
        """Handles the display messages still queued, so that a setting clicked just before shutting down is kept. Then plugins have
        2 seconds to save, and changes that waited for a held file get their last try. Waits at most STOP_WAIT seconds for the host's own thread to finish its step, and not at all for an icon
        still being downloaded."""
        if self._icons is not None:
            self._icons.close()
        self._stopped.set()
        self._changed.set()
        settled = False
        if self._thread.is_alive():
            self._thread.join(STOP_WAIT)
        if self._thread.is_alive():  # a step stuck (a plugin that cannot be written to, say): its messages are left to it
            log.warning("the host's own thread was still busy %g seconds after it was asked to stop; stopping anyway", STOP_WAIT)
        else:
            self._handle_messages()
            settled = True
        self._finish_report()
        self._plugins.close()
        if settled:  # after the plugins, which must have saved by then
            self._finish_settings()
        self.engine.stop()
        log.info("LeafPeek shut down")
        if self._detach is not None:
            self._detach()
            self._detach = None

    def _finish_settings(self) -> None:
        """Writes the changes that are not written yet, within one second for all files together."""
        files = [file for file in self._files.values() if file.waits]
        settle = min(declared.SETTLED, 0.5 / max(len(files), 1))
        left = 1.0 - settle * len(files)

        def pause(seconds: float) -> None:
            nonlocal left
            seconds = min(seconds, left)
            left -= seconds
            if seconds > 0:
                self._opening_pause(seconds)

        for file in files:
            self._report(file.finish(pause, lambda: self._opening_pause(settle)))

    def _finish_report(self) -> None:
        """Waits a little for a report being saved, so that quitting just after its countdown still finishes it, and its answer
        reaches the Development plugin before the plugins are closed."""
        try:
            close = getattr(self._collector, "close", None)
            if close is not None:
                close()  # a countdown ending while the plugins are closed starts no report that nobody waits for
            join = getattr(self._collector, "join", None)
            if join is not None:
                join(REPORT_WAIT)
        except Exception:
            log.exception("a report being saved could not be waited for")

    def view(self) -> dict[str, Any]:
        """What every display shows now, as JSON can hold it. Places are in pixels of the picture."""
        looked = self.engine.state._looked  # read once: the engine replaces the whole record with each picture
        areas = looked.areas
        now = time.monotonic()
        told = [(text, level) for text, level, until in self._told if now < until]
        notices = [{"text": self.for_player(self._notice), "tone": "warning"}] if self._notice else []
        notices += [{"text": self.for_player(text), "tone": "info" if level <= logging.INFO else "warning"} for text, level in told]
        reading = self.engine.state.reading  # read once: the engine replaces the whole record
        plugins = [(p, p.drawing) for p in self._plugins.all]  # each drawing read once, so that `icons` is about the drawings given
        return {"picture": looked.picture, "scale": self._scale, "status_bar": areas["exp_text"].y if "exp_text" in areas else None,
                "areas": {name: [area.x, area.y, area.width, area.height] for name, area in areas.items()},
                "minimap_right": self._minimap_right(areas), "minimap_bottom": self._minimap_bottom(areas), "notices": notices,
                "notice": "   ".join(n["text"] for n in notices), "settings": dict(self._values[CORE]),
                "values": self._status_bar_values(now),
                "reading": {"state": reading.state, "reason": reading.reason.value if reading.reason is not None else None,
                            "per_second": reading.per_second, "missed": reading.state == "reading" and self._now.missed},
                "now": self._now.entries({p.manifest.name: drawing.explains for p, drawing in plugins if p.on and not p.shown_problem}) if reading.state == "reading" else [],
                "not_needed": list(self._not_needed), "silent": self._plugins.silent(),
                "declarations": self._declarations(),
                "plugins": [self._plugin_view(p, drawing) for p, drawing in plugins],
                "icons": self._icons.versions(frozenset().union(*(drawing.items for _, drawing in plugins))) if self._icons is not None else None,
                "text_size": self._text_size, "earlier": self._earlier(), "share": self._share(looked), "before_play": looked.before_play,
                "unsaved": self._unsaved()}  # after the values: a change is marked before its value is here, so none looks saved

    def _share(self, looked: Looked) -> dict[str, str] | None:
        """What kind of share the picture that was read comes from, or None when pictures come from no browser. A display that draws on the game
        needs it: a picture of a window holds its title bar, and one of a screen or a tab says nothing of where the game is. When a new share
        begins, this changes only with the areas, once a picture of it was read. `said` comes from a page."""
        if not self._browser:
            return None
        said = looked.surface
        if said in SURFACES:
            return {"surface": said}
        odd = None if said in (None, "unknown") else str(said)[:40]  # "unknown" is the share kit's word for a browser that did not say
        if odd not in self._odd_surfaces and len(self._odd_surfaces) < ODD_SURFACES and looked.picture is not None:  # before any picture, nobody can have said anything
            self._odd_surfaces.add(odd)
            log.info("the browser did not say whether it shares a window" if odd is None else f"the browser shares something that LeafPeek does not know: {odd!r}")
        return {"surface": "unknown"}

    def _earlier(self) -> dict[str, dict[str, Any]]:
        """What the player chose before the overlay kept its own settings, by owner, for an overlay that has no choice of its own yet: such
        names stay in the settings files, as names that are no setting of this version. Owners without any are left out."""
        found = {}
        for owner, file in self._files.items():
            names = ("text_size", "capture_delay") if owner == CORE else ("shown", *(f"show_{group.name}" for group in self._by_name[owner].manifest.groups))
            kept = {name: value for name in names if name not in file.by_name and type(value := file.undeclared.get(name)) in (bool, int, float)
                    and 0 <= value <= 1000}  # no NaN, which not every display could read
            if kept:
                found[owner] = kept
        return found

    def _unsaved(self) -> dict[str, list[str]]:
        """The settings whose values the host holds but could not write to the owner's file, by owner; owners without any are left out."""
        return {owner: [name for name in file.by_name if name in unsaved]
                for owner, file in self._files.items() if (unsaved := file.unsaved)}

    def _status_bar_values(self, now: float) -> dict[str, dict[str, Any]]:
        """The status bar's values, the map's name, the world and the channel (`server` and `channel`, kept while they are out of sight), each with how many whole seconds ago it was last accepted, or None when it was accepted from the
        newest picture. One not read since this character's play began is left out, and so is the level while the EXP was accepted
        without one (design 7.2). It does not go by `visible`, which says that a value was read, not that it was accepted: an EXP can
        be read and refused, and a level can be accepted without being read.

        The ages are right only for an input that uses the monotonic clock, as every host's does today. A recording (`Replay`)
        has a clock of its own, so a host given one would show wrong ages."""
        # The time first, then the values: if a picture is handled in between, its values are compared with an older time and are
        # current. In the other order, a value just read would be compared with a newer time and look old.
        newest = self.engine.state.picture_time
        values = self.engine.state.snapshot()
        found = {}
        for name in (*STATUS_BAR_VALUES, "map", "server", "channel"):
            if (accepted := values.get(name)) is not None:
                current = newest is not None and accepted.read_at >= newest
                value = accepted.value.name if name == "map" else accepted.value  # a `Map`, or a `MapTitle` that several maps share
                found[name] = {"value": value, "age": None if current else max(0, int(now - accepted.read_at))}
        return found

    def icon(self, item_id: int, version: str) -> bytes | None:
        """The PNG file of an item's icon that the view's `icons` named with this version, or None. It only looks in memory: asking for
        a file never starts a download, since any web site open in the player's browser could ask."""
        return self._icons.png(item_id, version) if self._icons is not None else None

    def _plugin_view(self, plugin: Any, drawing: bridge.Drawing) -> dict[str, Any]:
        """One plugin's entry in the view. `started` and `settings` come from the same values, so they always agree."""
        name = plugin.manifest.name
        values = self._values[name]
        return {"name": name, "title": plugin.manifest.title, "short_title": plugin.manifest.short_title, "on": plugin.on,
                "problem": self.for_player(plugin.shown_problem), "started": values["started"], "settings": dict(values),
                "own_page": self._has_own_page(name), "groups": [dataclasses.asdict(group) for group in plugin.manifest.groups], **drawing.to_json()}

    def _declarations(self) -> dict[str, list[dict[str, Any]]]:
        """Every setting this host takes from a display, for the core and each plugin in the order of the view's plugins, so that a
        display can build a form. A `local` setting is here only on a local host, as `_open_settings` left it out otherwise. Made
        fresh for each view, so that a caller changing one cannot change the next."""
        found = {}
        for owner in (CORE, *(p.manifest.name for p in self._plugins.all)):
            found[owner] = [declared.declaration(s) for s in self._files[owner].settings]
        for entry in found[CORE]:
            if entry["name"] == "font_set":
                entry["choices"] = list(CHOICES)  # the only values the engine takes; made here, so it cannot drift
        return found

    def _minimap_right(self, areas: Mapping[str, Any]) -> float | None:
        """Where the minimap ends, in pixels of the picture: its area's x plus the minimap reader's edge times the area's scale.
        None without either. The area alone cannot say it: held at x 0, it runs past the minimap's right edge."""
        area, edge = areas.get("minimap"), self.engine.state.snapshot().get("minimap_edge")
        if area is None or edge is None or not isinstance(edge.value, (int, float)):
            return None
        return area.x + edge.value * area.scale

    def _minimap_bottom(self, areas: Mapping[str, Any]) -> float | None:
        """Where the minimap ends below, in pixels of the picture: its area's y plus the minimap reader's lower edge times the area's
        scale. None without either. The area ends below the title, above the map's picture."""
        area, edge = areas.get("minimap"), self.engine.state.snapshot().get("minimap_bottom")
        if area is None or edge is None or not isinstance(edge.value, (int, float)):
            return None
        return area.y + edge.value * area.scale

    def send(self, message: Mapping[str, Any]) -> None:
        """What somebody did at a display: `click` with `plugin` and `id`, `input` with `plugin`, `id` and `text` (typed in an
        `input` part), `page` with `plugin`, `id` and `offset` (a paged table's), `turn` with `plugin` and `on`, `text_size` with
        `size`, which an overlay says for the labels that plugins place on the game (None when it goes), `setting` with `owner`, `name` and `value`, or `icons` with `ids`: 1 to 500 items it shows and has no icon for, which a
        host without icons takes and passes over. ValueError for anything else."""
        kind = message.get("type") if isinstance(message, Mapping) else None
        if kind == "setting":
            self._check_setting(message)
        elif kind == "icons":
            ids = message.get("ids")
            if not (isinstance(ids, list) and 1 <= len(ids) <= MOST_WANTED
                    and all(isinstance(i, int) and not isinstance(i, bool) and 1 <= i <= BIGGEST for i in ids)):
                raise ValueError(f"icons needs ids, a list of 1 to {MOST_WANTED} whole numbers from 1")
        else:
            if kind in ("click", "input", "page", "turn") and not self.knows(message.get("plugin")):
                raise ValueError(f"there is no plugin {message.get('plugin')!r}")
            size, offset = message.get("size") if kind == "text_size" else None, message.get("offset") if kind == "page" else None
            if not (kind in ("click", "input", "page") and _sendable(message.get("id"), bridge.LONGEST_ID)
                    and (kind != "input" or _sendable(message.get("text"), LONGEST_TYPED))
                    and (kind != "page" or isinstance(offset, int) and not isinstance(offset, bool) and 0 <= offset <= BIGGEST)
                    or kind == "turn" and isinstance(message.get("on"), bool)
                    or kind == "text_size" and (isinstance(size, (int, float)) and 0 < size < 1000 or size is None and "size" in message)):
                raise ValueError(f"a display cannot send {message!r}")
        self._messages.put(dict(message))
        self._changed.set()

    def begin(self) -> None:
        """Ends the checking: the plugins saved as started are started, on the host's own thread, after everything sent before this. From
        any thread. ValueError when the host is not checking, or no longer."""
        with self._begin_lock:
            if not self._checking:
                raise ValueError("this host is not checking")
            self._checking = False
        self._messages.put(_BEGIN)
        self._changed.set()

    def _check_setting(self, message: Mapping[str, Any]) -> None:
        owner, name = message.get("owner"), message.get("name")
        file = self._files.get(owner) if isinstance(owner, str) else None
        if file is None:
            raise ValueError(f"there are no settings of {owner!r}")
        setting = file.by_name.get(name) if isinstance(name, str) else None
        if setting is None:  # also a `local` one on a host that is not on the player's own computer
            raise ValueError(f"{owner} has no setting {name!r} here")
        if "value" not in message or not setting.fit(message["value"])[0]:
            raise ValueError(f"{owner}'s {name} must be {setting.allowed()}, not {message.get('value')!r}")
        if (owner, name) == (CORE, "font_set") and message["value"] not in CHOICES:  # the choices the view offers (`_declarations`)
            raise ValueError(f"{owner}'s {name} must be {FONT_SET_CHOICES}, not {message['value']!r}")

    def knows(self, plugin: Any) -> bool:
        """Whether this is the name of one of its plugins. Anything may be asked, as a display sent it."""
        return isinstance(plugin, str) and plugin in self._by_name

    def page(self, plugin: str) -> Path:
        """The HTML file that shows a plugin: its own, or the one for every plugin. When it cannot find out whether the plugin has its own
        (its `web` folder cannot be opened, say), the operator is told and the `OSError` is raised, for the caller to answer."""
        own = self._by_name[plugin].manifest.folder / "web" / "index.html"
        try:
            own.stat()  # not `exists`: for such a folder Python 3.13's raises, and 3.14's says False and hides why
        except (FileNotFoundError, NotADirectoryError):
            return PANEL
        except OSError as error:
            self.page_unread(plugin, error)
            raise
        return own

    def _has_own_page(self, plugin: str) -> bool:
        """For the view: False also when it cannot be found out, so that one plugin's folder does not stop the views."""
        try:
            return self.page(plugin) != PANEL
        except OSError:
            return False

    def page_unread(self, plugin: str, error: Exception, page: Path | None = None) -> None:
        """Tells the operator why a plugin's page could not be found or read: once until the reason changes, since every view and every
        display asks again. `page` is the file, once it was found. From any thread."""
        why = f"{type(error).__name__}: {error}"
        with self._unread_lock:
            if self._unread.get(plugin) == why:
                return
            self._unread[plugin] = why
        log.warning("the page of the plugin %s%s cannot be read: %s", plugin, "" if page is None else f", {page},", why)

    def page_read(self, plugin: str) -> None:
        """The page was read, so the next failure is told again. Finding it is not enough: a page can be found and still not be readable."""
        with self._unread_lock:
            self._unread.pop(plugin, None)

    def _run(self) -> None:
        while not self._stopped.is_set():
            self._one_step()
            self._changed.wait(INTERVAL)
            self._changed.clear()

    def _one_step(self) -> None:
        try:
            self._step(time.monotonic())
        except Exception:  # nothing may end the host
            log.exception("the host failed")

    def _step(self, now: float) -> None:
        self._handle_messages()
        for owner, file in self._files.items():
            changed, problems = file.check(now)
            self._report(problems)
            self._act(owner, changed)
        self._need()  # before the state is taken: from the next picture on, a plugin that was just turned on has what it uses
        for event in self._events.poll():
            if event.kind == "game_window_found":
                log.info("the game's window was found, %d×%d", *event.data["size"])
            elif event.kind == "game_window_lost":
                log.info("the game's window was lost")
            elif "panel" not in event.data:  # what is wrong with one panel is said by its sentence (`now`), only while the picture shows it
                if event.kind == "problem" and event.data["text"] != self._notice:
                    log.warning("the overlay shows: %s", event.data["text"])
                self._notice = event.data["text"] if event.kind == "problem" else ""
        newest, new = self.engine.state.picture_time, self.engine.state.new_picture_time  # before the values, as `_status_bar_values` says
        values, looked = self.engine.state._of_one_picture()
        areas = looked.areas
        self._now.see(looked, values)
        self._scale = max((area.scale for area in areas.values()), default=self._scale)  # without a status bar, the last one known
        if (picture := self.engine.state.picture) is not None and (picture, self._scale) != self._seen:  # once for each change of size or display mode
            self._seen = (picture, self._scale)
            log.info("the game's picture is %d×%d, at scale %d", picture[0], picture[1], self._scale)
        self._plugins.step(now, {"time": now, "picture_time": newest, "new_picture_time": new, "values": values, "areas": bridge.areas_for_plugins(areas), "scale": self._scale,
                                 "text_size": self._text_size or 1.0, "unread": bridge.unread_for_plugins(looked.unread)})

    def _handle_messages(self) -> None:
        """What the displays sent, in order. One that fails is logged, and the rest are still handled."""
        while not self._messages.empty():
            message = self._messages.get()
            try:
                if message is _BEGIN:
                    self._plugins.release()
                elif message["type"] == "click":
                    self._by_name[message["plugin"]].click(message["id"])
                elif message["type"] == "input":
                    self._by_name[message["plugin"]].input(message["id"], message["text"])
                elif message["type"] == "page":
                    self._by_name[message["plugin"]].page(message["id"], message["offset"])
                elif message["type"] == "turn":
                    self._change(message["plugin"], "started", message["on"])
                elif message["type"] == "setting":
                    self._change(message["owner"], message["name"], message["value"])
                elif message["type"] == "icons":
                    if self._icons is not None:
                        self._icons.want(message["ids"])
                else:
                    self._text_size = None if message["size"] is None else float(min(max(message["size"], SIZES[0]), SIZES[1]))
            except Exception:  # nothing may end the host
                log.exception("a message from a display could not be handled")

    def _change(self, owner: str, name: str, value: Any) -> None:
        """A change from a display, which is written to the owner's file."""
        file = self._files[owner]
        value = file.by_name[name].fit(value)[1]  # checked when it was sent; a whole `number` becomes 2.0
        changed, problems = file.set(name, value)
        self._report(problems)
        self._act(owner, changed)
        if name == "started" and name not in changed:  # acted on also when unchanged: a plugin off after crashing has `started` true
            self._by_name[owner].turn(value)

    def _act(self, owner: str, changed: Mapping[str, Any]) -> None:
        """Passes on the values that changed, from the file or from a display."""
        if not changed:
            return
        self._values[owner] = MappingProxyType(dict(self._files[owner].values))
        if owner == CORE:
            if later := [name for name in changed if self._files[CORE].by_name[name].restart]:
                self._report([f"settings/core.yaml: {', '.join(later)} applies when LeafPeek next starts"], logging.INFO)
            if "data_folder" in changed:
                self._report(self._data_folder_problem(self._files[CORE].values))
            if "item_icons" in changed and self._icons is not None:
                self._icons.turn(changed["item_icons"])
            if RATE_SETTING in changed:
                self._frames.set_rate(changed[RATE_SETTING])
            return
        plugin = self._by_name[owner]
        if "started" in changed:
            plugin.turn(changed["started"])
        if set(changed) - set(ADDED):
            plugin.configure()

    def _report(self, problems: list[str], level: int = logging.WARNING) -> None:
        """A line in the log for each, and the view's notice for 10 seconds, kept apart from the engine's notice."""
        for problem in problems:
            log.log(level, "%s", problem)
        until = time.monotonic() + TOLD
        self._told = [told for told in self._told if told[2] > time.monotonic() and told[0] not in problems]
        self._told += [[problem, level, until] for problem in problems]
