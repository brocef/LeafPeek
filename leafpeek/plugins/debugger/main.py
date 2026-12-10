"""Shows on the game everything that LeafPeek reads, and where. Its panel lists what it noticed last, and the items on screen. Each kind
of drawing (inventory, NPC shops, player shops, item descriptions, gain messages, the other read areas, the recent events) has a setting
that hides it."""

from __future__ import annotations

from collections import deque
from collections.abc import Iterator, Mapping
from typing import Any

from leafpeek.plugin import Area, Box, Event, Plugin, Row, State, Text, same_name

GREEN, RED, OWN = "#00ff00", "#ff5050", "#60c0ff"  # OWN: the player's own shop
OLD = 2.0  # seconds after which items are not shown; during an identity check, the core keeps the last ones it accepted
# What is printed above a reader's area, from its values, and how far above: fixed pixels and lines of text. The name is below the job in the game, so both are
# printed above the job.
LABELS = {
    "level_badge": (lambda v: v["level"], 0, 1),
    "name_text": (lambda v: v["character_name"], 14, 1),
    "job_text": (lambda v: v["job"], 0, 2),
    "hp_text": (lambda v: f"{v['hp']}/{v['hp_max']}", 0, 1),
    "mp_text": (lambda v: f"{v['mp']}/{v['mp_max']}", 0, 1),
    "exp_text": (lambda v: f"{v['exp']} {v['exp_percent']}%", 0, 1),
    # below the minimap, which is at the top of the picture
    "minimap": (lambda v: f"{v['map']['street']}: {v['map']['name']}" + (f" #{v['map']['id']}" if v["map"]["id"] else ""), -80, 0),
}

# Readers whose area is another's, already outlined and labelled: not drawn again. The folded name is shown by the name's label.
SAME_PLACE = {"name_folded_text"}


def _outline(area: Area, place: tuple[int, int, int, int], colour: str, number: int | None = None) -> Iterator[Box | Text]:
    x, y, width, height = (n * area.scale for n in place)
    yield Box(area.x + x, area.y + y, width, height, colour)
    if number is not None:
        yield Text(area.x + x + area.scale, area.y + y + area.scale, str(number), colour, 8 * area.scale)


def _item(item: Mapping[str, Any]) -> str:
    return (f"{item['count']} × " if item["count"] is not None else "") + item["name"] + (f" #{item['id']}" if item["id"] is not None else "")


def _mesos(value: Mapping[str, Any]) -> str:
    return "? mesos" if value["mesos"] is None else f"{value['mesos']:,} mesos"


def inventory(area: Area, value: Mapping[str, Any]) -> Iterator[Box | Text | Row]:
    yield Row(f"inventory: {value['tab'] or '?'}, {_mesos(value)}", colour=GREEN)
    for number, slot in enumerate(value["slots"], 1):
        if not slot["empty"]:
            colour = GREEN if slot["name"] else RED
            yield from _outline(area, slot["place"], colour, number)
            yield Row(f"{number:3}. {_item(slot) if slot['name'] else 'unknown or covered'}", colour=colour)


def shop(area: Area, value: Mapping[str, Any]) -> Iterator[Box | Text | Row]:
    """Rows that cannot be read have a number and no outline."""
    stock = {True: "buy back", False: "stock", None: "?"}[value["buy_back"]]
    yield Row(f"shop: {stock} and own {value['own_tab'] or '?'}, {_mesos(value)}", colour=GREEN)
    for number, item in enumerate([*value["stock"], *value["own"]], 1):
        if item is None:
            yield Row(f"{number:3}. unreadable or covered", colour=RED)
        else:
            yield from _outline(area, item["place"], GREEN, number)
            yield Row(f"{number:3}. {_item(item)}, {item['price']:,} mesos", colour=GREEN)


# Which part of a player shop's list is shown, by whether its first row and its last row are visible
PART_SHOWN = {(True, True): "start and end of the list shown", (True, False): "start of the list shown",
              (False, True): "end of the list shown", (False, False): "middle of the list shown"}


def player_shop(area: Area, value: Mapping[str, Any], player: str | None = None) -> Iterator[Box | Text | Row]:
    """Rows that cannot be read have a number and no outline. The player's own shop (its seller is `player`, the character's
    name as `character_name_folded` gives it, every capital I written as a lowercase l) says so, and its rows are in another
    colour. The seller and `player` are compared by `same_name`, the rule the Market Analyzer uses."""
    part = PART_SHOWN.get((value.get("first_row_visible"), value.get("last_row_visible")), "part of the list unknown")
    if (position := value.get("scroll_position")) is not None:  # the thumb's pixels down its track, 0 to 186
        part += f", scroll bar at {position} of 186"
    mine = same_name(value["seller"], player) is True
    colour = OWN if mine else GREEN
    yield Row(f"{'your shop' if mine else 'player shop'}: {value['title'] or '?'} by {value['seller'] or '?'}, {part}", colour=colour)
    for number, row in enumerate(value["rows"], 1):
        if row is None:
            yield Row(f"{number:3}. unreadable or covered", colour=RED)
        else:
            yield from _outline(area, row["place"], colour, number)
            state = "sold" if row["sold"] else f"{row['count']} left"
            yield Row(f"{number:3}. {row['name']}" + (f" #{row['id']}" if row["id"] is not None else "")
                      + f", {row['per_bundle']} for {row['price']:,} mesos, {state}", colour=colour)


def descriptions(area: Area, value: list[Mapping[str, Any]]) -> Iterator[Box | Text | Row]:
    for place, item in enumerate(value):
        yield from _outline(area, item["place"], GREEN)
        name = item["name"] + (f" ({item['gender']})" if item["gender"] else "") + (f" (+{item['improved']})" if item["improved"] else "")
        yield Row(f"{'worn' if place else 'under the mouse'}: {name}" + (f" #{item['id']}" if item["id"] is not None else ""), colour=GREEN)
        if equipment := item["equipment"]:
            needs = ", ".join(f"{name} {n}" for name, n in equipment["requirements"] if n) or "nothing"
            speed = f", {equipment['attack_speed']}" if equipment["attack_speed"] else ""
            yield Row(f"     {equipment['type']}{speed}, {equipment['enhancements']} enhancements left", colour=GREEN)
            yield Row(f"     for {', '.join(equipment['jobs'])}; needs {needs}", colour=GREEN)
            for stat in equipment["stats"]:
                yield Row(f"     {stat['name']} {stat['total']}" + (f" ({stat['added']:+})" if stat["added"] else ""), colour=GREEN)


ITEMS = {"inventory": inventory, "shop": shop, "player_shop": player_shop, "descriptions": descriptions}  # descriptions are last, since they come and go with the mouse

# The Debugger's settings, in the order of plugin.yaml: each hides one kind of drawing
SETTINGS = ("show_inventory", "show_shops", "show_player_shops", "show_descriptions", "show_gain_messages", "show_read_areas", "show_recent_events")
# The setting of each area that has one of its own, also when it was not read; every other area is one of the read areas
AREA_SETTINGS = {"inventory": "show_inventory", "shop": "show_shops", "player_shop": "show_player_shops", "descriptions": "show_descriptions",
                 "gain_lines": "show_gain_messages"}


def setting_for(name: str) -> str:
    """The setting that shows the area of the reader `name`."""
    return AREA_SETTINGS.get(name, "show_read_areas")


def chosen(settings: Mapping[str, Any]) -> frozenset[str]:
    """The settings that are on. One that is missing counts as on, so that an older host, which sends none, gets everything."""
    return frozenset(name for name in SETTINGS if settings.get(name, True))


def items(state: State, *, shown: frozenset[str] = frozenset(SETTINGS)) -> Iterator[Box | Text | Row]:
    """An outline around each item, and what is known about it in the panel; only the kinds whose setting is in `shown`."""
    for name, show in ITEMS.items():
        if AREA_SETTINGS[name] in shown and name in state.areas and not state.areas[name].reason and name in state.values and state.time - state.values[name].read_at < OLD:
            if name == "player_shop":  # it tells the player's own shop by the character's name
                # the last name read, also while the status bar is hidden: it changes only with the character, and the core
                # forgets it then. The Market Analyzer takes it the same way, so the two agree.
                me = state.values.get("character_name_folded")
                yield from show(state.areas[name], state.values[name].value, me.value if me is not None else None)
            else:
                yield from show(state.areas[name], state.values[name].value)


def boxes(state: State, *, shown: frozenset[str] = frozenset(SETTINGS)) -> Iterator[Box | Text]:
    """A box around each area that is read, and what was read there; only the areas whose setting is in `shown`."""
    values = {name: v.value for name, v in state.values.items()}
    for name, area in state.areas.items():
        if (name in ITEMS and not area.reason) or name in SAME_PLACE:  # each item has an outline of its own
            continue
        if setting_for(name) not in shown:  # an item area that was not read goes with its item's setting
            continue
        yield Box(area.x, area.y, area.width, area.height, RED if area.reason else GREEN)
        label, fixed, lines = LABELS.get(name, (None, 0, 1))
        above, size = area.y - (fixed + 14 * lines * state.text_size) * area.scale, 10 * state.text_size * area.scale
        if area.reason:
            yield Text(area.x, above, area.reason, RED, size)
        elif label:
            try:
                yield Text(area.x, above, str(label(values)), GREEN, size)
            except KeyError:  # read, but not accepted yet
                pass
        elif name == "gain_lines":
            for place, line in enumerate(values.get("gain_lines") or ()):
                if line:
                    text = f"{line['kind']} {line['amount']}" + (f" {line['item']}" if line["item"] else "")
                    # beside the game's own lines, so these cannot grow much
                    yield Text(area.x - 4, area.y + area.height - (12 + 14 * place) * area.scale, text, GREEN, min(10 * state.text_size, 11) * area.scale, right=True)


def noticed(events: deque[Event], now: float) -> list[Row]:
    """The last events, newest first. Gains are not among them, since they are shown where the game writes them."""
    rows = []
    for event in reversed(events):
        data = ", ".join(f"{name} {value:.1f}" if isinstance(value, float) else f"{name} {value}" for name, value in event.data.items() if value not in (None, False))
        rows.append(Row(f"{max(0, now - event.time):4.0f} s ago  {event.kind}  {data}"[:60], colour=GREEN))
    return rows


plugin, last = Plugin(), deque(maxlen=5)
for kind in ("level_up", "died", "death_updated", "revived", "session_started", "session_ended", "identity_check_started", "identity_check_ended",
             "game_window_found", "game_window_lost", "capture_paused", "capture_resumed", "problem", "new_item"):
    plugin.on(kind)(last.append)


@plugin.draw
def draw(state: State) -> list[Box | Text | Row]:
    """Read where it is drawn, so that a changed setting shows at the next drawing. The events are kept also while their list is hidden."""
    shown = chosen(plugin.settings)
    return [*boxes(state, shown=shown), *(noticed(last, state.time) if "show_recent_events" in shown else ()), *items(state, shown=shown)]


if __name__ == "__main__":
    plugin.run()
