"""Shows on the game everything that LeafPeek reads, and where. Its panel lists what it noticed last, and the items on screen. Each kind
of drawing (inventory, NPC shops, player shops, item descriptions, gain messages, the other read areas, the recent events) is a group that a
display can hide; the Debugger draws all of them always. A place that something covers is drawn as it was read before: a row of a player's shop by
`leafpeek.helpers.RememberedShop`, as the Market Analyzer's web page shows it, and an NPC shop's row or an inventory slot from the Debugger's own memory
(`leafpeek.helpers.covered`). A read area's label not read now is the game state's last accepted value. All of these are in violet with their age, never as
if read now. A part that does not read has an outline, and a line that says which part, why and how far the reading came (`unread`)."""

from __future__ import annotations

from collections import deque
from dataclasses import replace
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from typing import Any

from leafpeek.builtin.player_shop import PITCH, ROW_PLACE, ROWS
from leafpeek.helpers import RememberedRow, RememberedShop, ShopSlots, covered, whereabouts
from leafpeek.plugin import Area, Box, Event, Explains, Plugin, Row, State, Text, Unread, Value, When, same_name
from leafpeek.plugins.debugger import unread as parts

GREEN, RED, OWN = "#00ff00", "#ff5050", "#60c0ff"  # OWN: the player's own shop
# What is shown from the Debugger's memory of earlier pictures, never read in this one: a colour used for nothing else (not
# green, red or blue, nor the host's yellow for rows, #ffe060, nor the Market Analyzer's white). Not called "held", which is
# the game state's word for an unusual change waiting to be confirmed (design 7.2).
REMEMBERED = "#e080ff"
EMPTY = "#c0c0c0"  # a slot of a player's shop with no item
COLUMNS = 5  # the inventory's slots in a row: it scrolls by whole rows
OLD = 2.0  # seconds after which items are not shown; during an identity check, the core keeps the last ones it accepted
# What is printed above a reader's area: the values it uses, how it is made from them, and how far above: fixed pixels and lines of
# text. The name is below the job in the game, so both are printed above the job.
LABELS = {
    "level_badge": (("level",), lambda v: v["level"], 0, 1),
    "name_text": (("character_name",), lambda v: v["character_name"], 14, 1),
    "job_text": (("job",), lambda v: v["job"], 0, 2),
    "hp_text": (("hp", "hp_max"), lambda v: f"{v['hp']}/{v['hp_max']}", 0, 1),
    "mp_text": (("mp", "mp_max"), lambda v: f"{v['mp']}/{v['mp_max']}", 0, 1),
    "exp_text": (("exp", "exp_percent"), lambda v: f"{v['exp']} {v['exp_percent']}%", 0, 1),
    "change_channel": (("channel_window",), lambda v: f"channel {v['channel_window']['channel']}", 0, 1),
    # below the minimap, which is at the top of the picture
    "minimap": (("map",), lambda v: f"{v['map']['street']}: {v['map']['name']}" + (f" #{v['map']['id']}" if v["map"]["id"] else ""), -80, 0),
}

# Readers whose area is another's, already outlined and labelled: not drawn again. The folded name is shown by the name's label.
SAME_PLACE = {"name_folded_text", "inventory_part"}


class Remembered:
    """The Debugger's own memory of the lists it drew, one per list (`shop.stock`, `shop.own`, `inventory`), so that a place the mouse covers now can be drawn
    as it was read before (leafpeek.helpers.covered). It is the plugin's memory, not the game state's, which keeps whole values only. A player's shop has a
    helper of its own, which knows that its bar turns whole pages, and says by itself when the shop is closed."""

    def __init__(self) -> None:
        self.memories: dict[str, covered.Memory] = {}
        self.player_shop = RememberedShop()
        self.slots = ShopSlots()  # numbers the rows of a player's shop by their true place in it, as the Market Analyzer's checks do

    def follow(self, state: State) -> None:
        """Every state, also those without a shop."""
        self.player_shop.follow(state)
        self.slots.follow(state)

    def keep(self, name: str, tab: Any, others: tuple, picture: list, in_view: Sequence[bool], read_at: float, shifts: Iterable[int] | None = None) -> list[covered.Kept]:
        """The rule of `leafpeek.helpers.covered`, and four of the Debugger's own, since these lists have no title and change under the cover:

        - while the tab does not read, or no item does, nothing old is drawn: the memory waits, unless the picture speaks against it;
        - `others`, which say as well that the list is another one or has changed, count from when each was last read: one that is covered now and then reads otherwise is a change;
        - empty places that agree do not say that the list stood still;
        - a place in plain view (`in_view`) that does not read never shows what was there, which is forgotten."""
        memory, key = self.memories.pop(name, None), (tab, *others)
        if memory is not None:
            pairs = covered.pairs(memory.places, picture, 0)
            if (len(memory.places) != len(picture) or any(None not in (now, then) and now != then for now, then in zip(key, memory.key))
                    or not all(_same(now, then) for now, then in pairs)):
                memory = None
            else:
                key = tuple(then if now is None else now for now, then in zip(key, memory.key))
        waits = tab is None or memory is not None and not any(entry and not entry.get("empty") for entry, _ in picture)
        if waits:
            kept = [(entry, place, read_at, False) for entry, place in picture]
            if memory is None:
                return kept
            memory.key = key
        else:
            if memory is not None and all(now.get("empty") for now, _ in pairs):
                memory = None
            memory, kept = covered.remember(memory, key, picture, read_at, _same, _complete, shifts)
            kept = [(None, one[1], read_at, False) if seen and entry is None else one for (entry, _), one, seen in zip(picture, kept, in_view)]
        memory.places = [(None, *place[1:]) if seen and entry is None else place for (entry, _), place, seen in zip(picture, memory.places, in_view)]
        self.memories[name] = memory
        return kept

    def forget(self, value: str) -> None:
        """Drops the memories of one value, whenever it is not drawn: so that no other shop or inventory takes them."""
        for name in [n for n in self.memories if n == value or n.startswith(value + ".")]:
            del self.memories[name]

    def clear(self) -> None:
        self.__init__()


def _fields(entry: Mapping[str, Any]) -> dict[str, Any]:
    return {name: v for name, v in entry.items() if name != "place"}


def _same(a: Mapping[str, Any], b: Mapping[str, Any]) -> bool:
    """Two entries are the same where both are known: a field None on either side (a count the pointer hides) is no difference."""
    a, b = _fields(a), _fields(b)
    return a.keys() == b.keys() and all(a[n] is None or b[n] is None or a[n] == b[n] for n in a)


def _complete(now: Mapping[str, Any], then: Mapping[str, Any]) -> tuple[dict[str, Any], bool]:
    """An entry read now with the fields it lacks taken from the one remembered, and whether any was."""
    filled = {n: then.get(n) if v is None and n != "place" else v for n, v in now.items()}
    return filled, filled != dict(now)


def _age(now: float, read_at: float) -> str:
    return f"{max(0.0, now - read_at):.0f} s ago"


def _since(raw: Mapping[str, Any] | None, entry: Mapping[str, Any], now: float, read_at: float) -> str:
    """What is added to a remembered entry's row: its age, and which of its fields are remembered when it is read in part now."""
    fields = [n for n, v in entry.items() if n != "place" and raw is not None and raw.get(n) is None and v is not None]
    return f", {' and '.join(fields) + ' ' if fields else ''}from {_age(now, read_at)}"


def _as_read(raw: list) -> list[covered.Kept]:
    """A list's places as read now, with nothing remembered: how the drawing functions are called without a memory."""
    return [(entry, entry.get("place") if entry else None, 0.0, False) for entry in raw]


def _outline(area: Area, place: tuple[int, int, int, int], colour: str, number: int | str | None = None) -> Iterator[Box | Text]:
    x, y, width, height = (n * area.scale for n in place)
    yield Box(area.x + x, area.y + y, width, height, colour)
    if number is not None:
        yield Text(area.x + x + area.scale, area.y + y + area.scale, str(number), colour, 8 * area.scale)


def _item(item: Mapping[str, Any]) -> str:
    return (f"{item['count']} × " if item["count"] is not None else "") + item["name"] + (f" #{item['id']}" if item["id"] is not None else "")


def _mesos(value: Mapping[str, Any]) -> str:
    return "? mesos" if value["mesos"] is None else f"{value['mesos']:,} mesos"


# What is said of a slot without a name, by its `covered`: whether the pointer's hand is over it, or neither can be told
UNNAMED = {True: "covered", False: "unknown", None: "unknown or covered"}

# The same of a shop's row that was not read, by its entry in the shop's `covered`
UNREAD = {True: "covered", False: "unreadable", None: "unreadable or covered"}
PAST_THE_END = "the list ended before it when last seen"  # said of a place of a player's shop that was seen empty before
LEFT = ", page perhaps left since"  # of a remembered row that `RememberedRow.left` says it of: it can have changed, or be another shop's with the same title


def _slot_read(slot: Mapping[str, Any]) -> bool:
    return bool(slot["empty"] or slot["name"])


def inventory(area: Area, value: Mapping[str, Any], kept: list[covered.Kept] | None = None, now: float = 0.0,
              part: str | int | None = None) -> Iterator[Box | Text | Row]:
    """`kept`: each slot as the memory gives it (`Remembered.keep`); a slot neither empty nor named is not read. `part`: which part of the tab is in
    sight (`inventory_part`), None when that is not read now."""
    yield Row(f"inventory: {value['tab'] or '?'}, {_mesos(value)}" + (f", part {part}" if part is not None else ""), colour=GREEN)
    for number, slot in enumerate(value["slots"], 1):
        entry, _, read_at, remembered = kept[number - 1] if kept else (slot, None, 0.0, False)
        if remembered:
            if not entry["empty"]:  # an empty slot is not drawn, remembered or not
                yield from _outline(area, slot["place"], REMEMBERED, number)
                yield Row(f"{number:3}. {_item(entry)}{_since(slot if _slot_read(slot) else None, entry, now, read_at)}", colour=REMEMBERED)
        elif not slot["empty"]:
            colour = GREEN if slot["name"] else RED
            yield from _outline(area, slot["place"], colour, number)
            yield Row(f"{number:3}. {_item(slot) if slot['name'] else UNNAMED[slot.get('covered')]}", colour=colour)


def _covered(value: Mapping[str, Any], rows: int) -> list[bool | None]:
    """What a shop's value says of each of its rows; nothing is known of them in a value without it, from an older LeafPeek."""
    said = list(value.get("covered") or ())
    return said if len(said) == rows else [None] * rows


def shop(area: Area, value: Mapping[str, Any], kept_stock: list[covered.Kept] | None = None, kept_own: list[covered.Kept] | None = None,
         now: float = 0.0) -> Iterator[Box | Text | Row]:
    """Rows that cannot be read have a number and no outline. `kept_stock` and `kept_own`: each list's rows as the memory gives
    them, remembered ones drawn as such."""
    stock = {True: "buy back", False: "stock", None: "?"}[value["buy_back"]]
    yield Row(f"shop: {stock} and own {value['own_tab'] or '?'}, {_mesos(value)}", colour=GREEN)
    raw = [*value["stock"], *value["own"]]
    kept = [*(kept_stock or _as_read(value["stock"])), *(kept_own or _as_read(value["own"]))]
    for number, (item, (entry, place, read_at, remembered), over) in enumerate(zip(raw, kept, _covered(value, len(raw))), 1):
        if entry is None:
            yield Row(f"{number:3}. {UNREAD[over]}", colour=RED)
        else:
            colour = REMEMBERED if remembered else GREEN
            yield from _outline(area, place, colour, number)
            yield Row(f"{number:3}. {_item(entry)}, {entry['price']:,} mesos" + (_since(item, entry, now, read_at) if remembered else ""), colour=colour)


# Which part of a player shop's list is shown, by whether its first row and its last row are visible
PART_SHOWN = {(True, True): "start and end of the list shown", (True, False): "start of the list shown",
              (False, True): "end of the list shown", (False, False): "middle of the list shown"}


def player_shop(area: Area, value: Mapping[str, Any], player: str | None = None, kept: Sequence[RememberedRow] | None = None,
                now: float = 0.0, slots: ShopSlots | None = None, current: bool = True) -> Iterator[Box | Text | Row]:
    """Rows that cannot be read have a number here, and their outline and reason from `unread_rows`. `kept`: the rows as `RememberedShop` gives them, fewer than the value's where the list is known
    to end before the last ones. Each row's number is its slot in the shop (`slots.text`). The player's own shop (its seller is `player`, the character's
    name as `character_name_folded` gives it, every capital I written as a lowercase l) says so, and its rows are in another
    colour. An empty slot is grey, and drawn only from a picture that is `current`. The seller and `player` are compared by `same_name`, the rule the Market Analyzer uses."""
    part = PART_SHOWN.get((value.get("first_row_visible"), value.get("last_row_visible")), "part of the list unknown")
    if (position := value.get("scroll_position")) is not None:  # the thumb's pixels down its track, 0 to 186
        part += f", scroll bar at {position} of 186"
    if slots is None:
        slots = ShopSlots()
        slots.take(value)
    mine = same_name(value["seller"], player) is True
    colour = OWN if mine else GREEN
    yield Row(f"{'your shop' if mine else 'player shop'}: {value['title'] or '?'} by {value['seller'] or '?'}, {slots.page_text()}, {part}", colour=colour)
    rows = value["rows"]
    known = [RememberedRow(row) for row in rows] if kept is None else kept
    for k, over in enumerate(_covered(value, len(rows))):
        number, one = slots.text(k), known[k] if k < len(known) else None
        if one is None or one.entry is None:
            yield Row(f"{number:>3}. {UNREAD[over]}{f'; {PAST_THE_END}' if one is None else ''}", colour=RED)
        else:
            row, shown = one.entry, REMEMBERED if one.remembered else colour
            yield from _outline(area, row["place"], shown, number)
            state = "sold" if row["sold"] else f"{row['count']} left"
            yield Row(f"{number:>3}. {row['name']}" + (f" #{row['id']}" if row["id"] is not None else "")
                      + f", {row['per_bundle']} for {row['price']:,} mesos, {state}" + (f", from {_age(now, one.read_at)}{LEFT if one.left else ''}" if one.remembered else ""), colour=shown)
    if current and (empty := range(len(rows), ROWS)):  # the reader gives no row for a slot that it saw to be empty, nor for those after it
        x, y, width, height = ROW_PLACE
        for k in empty:
            yield from _outline(area, (x, y + k * PITCH, width, height), EMPTY, f"{slots.text(k)} empty")
        yield Row(f"{parts.listed([slots.text(k) for k in empty])}: empty", colour=EMPTY)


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

# The group of each area that has one of its own, also when it was not read; every other area is one of the read areas. plugin.yaml declares the groups
AREA_GROUPS = {"inventory": "inventory", "shop": "shops", "player_shop": "player_shops", "descriptions": "descriptions", "gain_lines": "gain_messages"}


def group_of(name: str) -> str:
    """The group of the area of the reader `name`."""
    return AREA_GROUPS.get(name, "read_areas")


def _picture(raw: list, read: Callable[[Mapping[str, Any]], bool] = bool) -> list[tuple[Any, Any]]:
    """A list's places for the memory: each entry read (or None), and where it is."""
    return [(entry if entry and read(entry) else None, entry.get("place") if entry else None) for entry in raw]


def _remembered(name: str, value: Mapping[str, Any], read_at: float, memory: Remembered, part: str | int | None = None) -> dict[str, Sequence[Any]]:
    """What each list of a value keeps from the memory, as the drawing function of `name` takes it. `part`: as `inventory` takes it."""
    if name == "player_shop":
        return {"kept": memory.player_shop.rows}
    if name == "shop":  # its two lists scroll separately; these keys are weak, and forgetting a shop not drawn separates shops
        stock, own = _picture(value["stock"]), _picture(value["own"])
        in_view = [over is False for over in _covered(value, len(stock) + len(own))]
        # what is sold leaves its row to the one below; nothing else says so while both are covered
        return {"kept_stock": memory.keep("shop.stock", value["buy_back"], (), stock, in_view[:len(stock)], read_at),
                "kept_own": memory.keep("shop.own", value["own_tab"], (value["mesos"],), own, in_view[len(stock):], read_at)}
    if name == "inventory":
        n = len(value["slots"])
        return {"kept": memory.keep("inventory", value["tab"], (part,), _picture(value["slots"], _slot_read), [slot.get("covered") is False for slot in value["slots"]], read_at,
                                    [k for k in range(-(n - 1), n) if k % COLUMNS == 0])}
    return {}


def _drawn(state: State, name: str) -> bool:
    """Whether a value of `ITEMS` is drawn: read in the newest picture, or not long before."""
    return (name in state.areas and not state.areas[name].reason and name in state.values
            and state.time - state.values[name].read_at < OLD)


def _shown_since(state: State, memory: Remembered | None) -> Mapping[int, str]:
    """The rows of the player's shop that are drawn though they do not read now, from 0, and how old each is."""
    if not _drawn(state, "player_shop"):
        return {}
    found = state.values["player_shop"]
    if not found.visible:
        return {k: f"from {_age(state.time, found.read_at)}" for k, row in enumerate(found.value["rows"]) if row is not None}
    return {} if memory is None else {k: f"from {_age(state.time, row.read_at)}{LEFT if row.left else ''}" for k, row in enumerate(memory.player_shop.rows) if row.remembered}


def _a_row(one: Unread) -> bool:
    """Whether this is a row of the player's shop that can be drawn. Anything else its reader says is told as the parts of other readers are."""
    return (one.reader, one.part) == ("player_shop", "row") and parts.drawable(one.place) and type(one.facts.get("row")) is int and 1 <= one.facts["row"] <= ROWS


def unread_rows(state: State, memory: Remembered | None = None, taken: Iterable[parts.Edges] = ()) -> Iterator[Box | Text | Explains]:
    """Why each row of the player's shop that does not read does not: on the game a line for each row, in the panel one for all rows with the same reason.
    A row that is remembered keeps its violet outline, and its line says how old it is. `taken`: where other texts are, over which these lines may not lie."""
    rows = [one for one in state.unread if _a_row(one)]
    if not rows:
        return
    slots, since, area = ShopSlots() if memory is None else memory.slots, _shown_since(state, memory), state.areas.get("player_shop")
    places = min(len(memory.player_shop.rows) if memory is not None and _drawn(state, "player_shop") and state.values["player_shop"].visible else ROWS, ROWS)
    lines, together = [], {}
    for one in rows:
        k = one.facts["row"] - 1
        number, words, place = slots.text(k), parts.row_words(one), parts.edges(one.place)
        past = PAST_THE_END if k >= places else ""
        together.setdefault((f"{words}; {past}" if past else words, one.code), []).append((number, since.get(k, ""), one))
        lines.append(parts.ShopRow(place, number, one, words, REMEMBERED if k in since else RED, since.get(k, ""), past))
        if k not in since:
            yield Box(place[0], place[1], place[2] - place[0], place[3] - place[1], RED)
    window = parts.edges((area.x, area.y, area.width, area.height)) if area is not None else lines[0].place
    yield from parts.rows_beside(lines, window, state, [*parts.details(parts.boxes(state), state.scale), *taken])
    for (words, code), its in together.items():
        numbers, old = [number for number, _, _ in its], {}
        for number, how, _ in its:
            if how:
                old.setdefault(how, []).append(number)
        ages = "".join(f"; {parts.listed(of) + ' ' if of != numbers else ''}{how}" for how, of in old.items())
        yield Explains(Row(f"row{'s' * (len(numbers) > 1)} {parts.listed(numbers)}: {words}{ages} [player_shop row {code}]", tone="bad", mark="none", mono=True, wrap=True),
                       [one for _, _, one in its])


def unread(state: State, taken: Iterable[parts.Edges] = ()) -> Iterator[When]:
    """Why each other part does not read, each reader's in its group: LeafPeek's own item details first, and the others as far as there is room.
    `taken`: where other texts are, over which no line may lie."""
    readers: dict[str, list[Unread]] = {}
    for one in state.unread:
        if not _a_row(one):
            readers.setdefault(one.reader, []).append(one)
    if not readers:
        return
    around, letters, outlines, left = parts.boxes(state), parts.MOST_LETTERS, parts.MOST_DRAWN, {}
    others, taken = parts.details(around, state.scale), [*taken]
    for reader, its in sorted(readers.items(), key=lambda one: one[0] != "descriptions"):
        every = parts.said(its, outlines, parts.picture_end(state))
        lines, letters = parts.within(every, letters)
        outlines -= sum(len(line.places) for line in lines)
        if len(lines) < len(every):
            left[group_of(reader)] = left.get(group_of(reader), 0) + sum(len(line.parts) for line in every[len(lines):])
        if lines:
            drawn = list(parts.beside(lines, around if reader == "descriptions" else [], state, RED, others, taken))
            taken += parts.texts(drawn)
            yield When([*drawn, *(Explains(row, line.parts) for row, line in zip(parts.panel(lines), lines, strict=True))], **{group_of(reader): True})
    for group, count in left.items():
        yield When([Row(f"{count} more parts do not read: too many to show", tone="bad", mark="none", mono=True, wrap=True)], **{group: True})


def items(state: State, memory: Remembered | None = None) -> Iterator[When]:
    """An outline around each item, and what is known about it in the panel, each kind in its group. With `memory`, a place that something covers is drawn as it was read before, in `REMEMBERED` with its age:
    in a player's shop as long as `RememberedShop` says that the shop shows its page, elsewhere while the list has surely not moved, and there a value not drawn is forgotten.
    The rows that do not read are `unread_rows`."""
    if memory is not None:
        memory.follow(state)
    for name, show in ITEMS.items():
        if not _drawn(state, name):
            if memory is not None:
                memory.forget(name)
            continue
        found = state.values[name]
        part = state.values.get("inventory_part") if name == "inventory" else None
        part = part.value if part is not None and _current(state, part) else None
        # A value not read in the last picture (during an identity check) leaves the memory as it is
        given = {} if memory is None or not found.visible else _remembered(name, found.value, found.read_at, memory, part)
        if given:
            given["now"] = state.time
        if part is not None:
            given["part"] = part
        if name == "player_shop":  # it tells the player's own shop by the character's name
            # the last name read, also while the status bar is hidden: it changes only with the character, and the core
            # forgets it then. The Market Analyzer takes it the same way, so the two agree.
            me = state.values.get("character_name_folded")
            given["current"] = found.visible
            if memory is not None:
                given["slots"] = memory.slots
            drawn = show(state.areas[name], found.value, me.value if me is not None else None, **given)
        else:
            drawn = show(state.areas[name], found.value, **given)
        yield When(drawn if found.visible else _all_remembered(drawn, _age(state.time, found.read_at)), **{group_of(name): True})


def placed(state: State, memory: Remembered | None = None, taken: Iterable[parts.Edges] = ()) -> tuple[list[When], list[When]]:
    """The items with the lines of the shop's rows that do not read, and the lines of all other parts that do not. The Debugger's own texts have their fixed places, so they come
    first; then the lines of the other parts, clear of them; then those of the rows, clear of both. `taken`: where still other texts are."""
    found = [*items(state, memory)]
    if not state.unread:
        return found, []
    taken = [*taken, *parts.texts(shape for one in found for shape in one.items)]
    others = [*unread(state, taken)]
    if rows := [*unread_rows(state, memory, [*taken, *parts.texts(shape for one in others for shape in one.items)])]:
        at = max((n for n, one in enumerate(found, 1) if "player_shops" in one.groups), default=len(found))
        found.insert(at, When(rows, player_shops=True))  # in the panel they follow the shop's other rows
    return found, others


def numbers(state: State) -> Iterator[Row]:
    """The stats and slots of equipment that `descriptions` gives without them, since a name or a word did not read
    (`equipment_numbers`). Only what was read in the newest picture."""
    found, whole = state.values.get("equipment_numbers"), state.values.get("descriptions")
    if found is None or not found.visible or not _current(state, found):
        return
    told = whole.value if whole is not None and whole.visible and _current(state, whole) else ()
    for place, item in enumerate(found.value):
        if item["stats"] is None or (place < len(told) and told[place]["equipment"]):
            continue
        yield Row(f"{'worn' if place else 'under the mouse'}: {item['name'] or 'name not read'}, {item['type'] or 'Type not read'}, "
                  f"{item['enhancements']} enhancements left", colour=GREEN)
        for stat in item["stats"]:
            yield Row(f"     {stat['name']} {stat['total']}" + (f" ({stat['added']:+})" if stat["added"] else ""), colour=GREEN)


def _all_remembered(drawn: Iterable[Box | Text | Row], age: str) -> Iterator[Box | Text | Row]:
    """A whole value that was not read in the last picture: everything known of it in `REMEMBERED`, each row with its age. What
    was not known stays red."""
    for item in drawn:
        if item.colour == RED:
            yield item
        elif isinstance(item, Row):
            yield Row(*item.parts[:-1], f"{item.parts[-1]}, from {age}", colour=REMEMBERED)
        else:
            yield replace(item, colour=REMEMBERED)


def _current(state: State, value: Value) -> bool:
    """Whether a value was accepted from the newest picture, the rule the web pages use too (design 7.3). `visible` says only that it
    was read: an EXP can be read and refused, and a level accepted without being read. It is what is left without `picture_time`:
    when no picture arrives, where nothing is visible, or with an older host."""
    return value.visible if state.picture_time is None else value.read_at >= state.picture_time


def boxes(state: State) -> Iterator[When]:
    """A box around each area that is read, and what was read there, each area in its group. A label is the
    game state's accepted value (design 7.3): when its area is not read now, or a value it uses was not accepted from the newest picture
    (an EXP that was read but refused, or any value during an identity check), it is drawn in `REMEMBERED` with its age, and the reason when there is one; the box keeps its
    colour, which says whether the area was read now."""
    values = {name: v.value for name, v in state.values.items()}
    named = {one.reader for one in state.unread if parts.drawable(one.place) and one.reader in ITEMS}
    for name, area in state.areas.items():
        if area.reason == "not_needed":  # LeafPeek did not read it: only before the first picture after the Debugger was turned on
            continue
        if (name in ITEMS and not area.reason) or name in SAME_PLACE or name in named:  # each item, and each part that does not read, has an outline of its own
            continue
        yield When(_box(state, name, area, values), **{group_of(name): True})  # an item area that was not read goes with its item's group


def _box(state: State, name: str, area: Area, values: Mapping[str, Any]) -> Iterator[Box | Text]:
    """One area's box and label (`boxes`)."""
    yield Box(area.x, area.y, area.width, area.height, RED if area.reason else GREEN)
    names, label, fixed, lines = LABELS.get(name, ((), None, 0, 1))
    above, size = area.y - (fixed + 14 * lines * state.text_size) * area.scale, 10 * state.text_size * area.scale
    known = bool(label) and all(n in state.values for n in names)
    age = _age(state.time, min(state.values[n].read_at for n in names)) if known else ""
    if area.reason:
        if known:  # the last value accepted, from the game state
            yield Text(area.x, above, f"{label(values)}, {age} ({area.reason})", REMEMBERED, size)
        else:
            yield Text(area.x, above, area.reason, RED, size)
    elif known:
        if all(_current(state, state.values[n]) for n in names):
            yield Text(area.x, above, str(label(values)), GREEN, size)
        else:
            yield Text(area.x, above, f"{label(values)}, {age}", REMEMBERED, size)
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
        if event.kind == "whereabouts_changed":  # in words, since the loss of the world would leave nothing to list
            rows.append(Row(f"{max(0, now - event.time):4.0f} s ago  {event.data['said']}"[:60], colour=GREEN))
            continue
        data = ", ".join(f"{name} {value:.1f}" if isinstance(value, float) else f"{name} {value}" for name, value in event.data.items() if value not in (None, False))
        rows.append(Row(f"{max(0, now - event.time):4.0f} s ago  {event.kind}  {data}"[:60], colour=GREEN))
    return rows


plugin, last, seen = Plugin(), deque(maxlen=5), Remembered()
for kind in ("level_up", "died", "death_updated", "revived", "stint_started", "stint_ended", "identity_check_started", "identity_check_ended",
             "game_window_found", "game_window_lost", "capture_paused", "capture_resumed", "problem", "new_item"):
    plugin.on(kind)(last.append)
world: str | None = None  # the one that the last event `whereabouts_changed` named


@plugin.on("whereabouts_changed")
def moved(event: Event) -> None:
    """Kept in words at once, since it names only what changed, and the event before it can have left the list."""
    global world
    last.append(replace(event, data={"said": whereabouts.said(event.data, world)}))
    world = event.data["server"]


@plugin.draw
def draw(state: State) -> list[When]:
    areas = [*boxes(state)]
    found, others = placed(state, seen, parts.texts(shape for one in areas for shape in one.items) if state.unread else ())
    return [*areas, When(noticed(last, state.time), recent_events=True), *found, When(numbers(state), descriptions=True), *others]


if __name__ == "__main__":
    plugin.run()
