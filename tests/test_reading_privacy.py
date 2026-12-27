"""Every reading's value, sorted field by field into the player's own (or the game's own, such as item names) and other players'
words, which a report's `readings.json` withholds (leafpeek/host/readings_file.py, design 14.5).

`VALUES` names every value the built-in readers produce. A value's shape is OWN or WITHHELD when it is plain (a number, a text),
and otherwise the dataclasses it can hold, directly or in a tuple, each with every field sorted the same way. The tests fail when
a reader, a value or a field appears that `VALUES` does not name, or one it names is gone, so that whoever adds one must choose.
`WITHHELD` must be exactly the fields marked WITHHELD here.
"""

from __future__ import annotations

import dataclasses
import types
import typing

from leafpeek.builtin.change_channel import ChannelWindow
from leafpeek.builtin.descriptions import LABELS, Description, Equipment, EquipmentNumbers, Stat
from leafpeek.builtin.gain_messages import GainLine
from leafpeek.builtin.inventory import Inventory, Slot
from leafpeek.builtin.minimap import MapTitle
from leafpeek.builtin.player_shop import PlayerShop, PlayerShopRow
from leafpeek.builtin.shop import Shop, ShopItem
from leafpeek.engine.loop import BUILT_IN_EXTENSIONS
from leafpeek.host.readings_file import WITHHELD
from leafpeek.tables import equipment
from leafpeek.tables.maps import Map

OWN = "the player's own, or the game's"
WITHHELD_HERE = "another player's words: withheld"

SHOP_ITEM = {ShopItem: {"name": OWN, "price": OWN, "count": OWN, "id": OWN, "place": OWN}}
VALUES = {
    "level": OWN, "exp": OWN, "exp_percent": OWN, "exp_format": OWN, "hp": OWN, "hp_max": OWN, "mp": OWN, "mp_max": OWN,
    "character_name": OWN, "character_name_folded": OWN, "job": OWN,
    "gain_lines": {GainLine: {"kind": OWN, "amount": OWN, "item": OWN, "category": OWN, "strength": OWN, "drawn": OWN}},
    "gain_unread": OWN,
    "shop": {Shop: {"stock": SHOP_ITEM, "own": SHOP_ITEM, "own_tab": OWN, "buy_back": OWN, "mesos": OWN, "covered": OWN}},
    "player_shop": {PlayerShop: {
        "title": WITHHELD_HERE, "seller": WITHHELD_HERE,
        "rows": {PlayerShopRow: {"name": OWN, "id": OWN, "category": OWN, "count": OWN, "per_bundle": OWN, "price": OWN,
                                 "sold": OWN, "place": OWN}},
        "first_row_visible": OWN, "last_row_visible": OWN, "scroll_position": OWN, "covered": OWN, "price_end_covered": OWN, "text_in_view": OWN,
        "own_open": OWN}},
    "inventory": {Inventory: {"tab": OWN, "mesos": OWN, "slots": {Slot: {"name": OWN, "count": OWN, "id": OWN, "empty": OWN, "could_be": OWN,
                                                                          "place": OWN, "covered": OWN}}}},
    "inventory_part": OWN,
    "descriptions": {Description: {
        "name": OWN, "improved": OWN, "gender": OWN, "id": OWN, "place": OWN, "at_edge": OWN,
        "equipment": {Equipment: {"type": OWN, "attack_speed": OWN, "requirements": OWN, "jobs": OWN, "enhancements": OWN,
                                  "stats": {Stat: {"name": OWN, "total": OWN, "added": OWN}}}}}},
    "equipment_numbers": {EquipmentNumbers: {
        "stats": {Stat: {"name": OWN, "total": OWN, "added": OWN}}, "enhancements": OWN, "type": OWN, "name": OWN, "improved": OWN,
        "gender": OWN, "place": OWN, "at_edge": OWN, "mouse": OWN}},
    "map": {Map: {"id": OWN, "name": OWN, "street": OWN, "region": OWN, "town": OWN},
            MapTitle: {"street": OWN, "name": OWN, "ids": OWN, "id": OWN}},
    "minimap_edge": OWN,
    "minimap_bottom": OWN,
    "channel_window": {ChannelWindow: {"server": OWN, "channel": OWN}},
}


def _held(hint: object) -> set[type]:
    """The dataclasses a field's type can hold, directly or inside a tuple, an optional or a union."""
    if dataclasses.is_dataclass(hint) and isinstance(hint, type):
        return {hint}
    if typing.get_origin(hint) in (tuple, typing.Union, types.UnionType):
        return set().union(*(_held(argument) for argument in typing.get_args(hint) if argument is not Ellipsis))
    return set()


def _problems(shape: object, where: str) -> list[str]:
    """What `shape` says wrongly about the dataclasses it names: a field missing or extra, or a field whose type holds other
    dataclasses than its shape names (a plain shape names none)."""
    if shape in (OWN, WITHHELD_HERE):
        return []
    found = []
    for cls, fields in shape.items():
        hints = typing.get_type_hints(cls)
        names = [f.name for f in dataclasses.fields(cls)]
        found += [f"{where} {cls.__name__}.{name}: not sorted" for name in names if name not in fields]
        found += [f"{where} {cls.__name__}.{name}: no such field" for name in fields if name not in names]
        for name in set(names) & set(fields):
            named = set() if fields[name] in (OWN, WITHHELD_HERE) else set(fields[name])
            if _held(hints[name]) != named:
                found.append(f"{where} {cls.__name__}.{name}: holds {sorted(c.__name__ for c in _held(hints[name]))}, "
                             f"sorted as {sorted(c.__name__ for c in named)}")
            found += _problems(fields[name], f"{where} {cls.__name__}.{name}")
    return found


def test_every_value_of_every_built_in_reader_is_sorted():
    produced = {name for extension in BUILT_IN_EXTENSIONS for reader in extension.readers for name in reader.produces}
    assert sorted(produced - set(VALUES)) == [], "values no list sorts: add them to VALUES"
    assert sorted(set(VALUES) - produced) == [], "VALUES names values no reader produces"


def test_every_field_of_every_value_is_sorted():
    assert [problem for name, shape in VALUES.items() for problem in _problems(shape, name)] == []


def test_withheld_is_exactly_the_fields_sorted_as_another_player_s_words():
    """`readings_file._withhold` withholds fields of a value's top level only, so a nested field of another player's words,
    or a plain value of them, would need it changed first: this fails then."""
    nested = []

    def walk(shape: object, where: str) -> None:
        if isinstance(shape, dict):
            for cls, fields in shape.items():
                for name, inner in fields.items():
                    if inner == WITHHELD_HERE:
                        nested.append(f"{where}.{name}")
                    walk(inner, f"{where}.{name}")

    top: dict[str, tuple[str, ...]] = {}
    for value, shape in VALUES.items():
        assert shape != WITHHELD_HERE, f"{value}: a plain value cannot be withheld by readings_file today"
        if isinstance(shape, dict):
            for cls, fields in shape.items():
                top.setdefault(value, ())
                top[value] += tuple(name for name, inner in fields.items() if inner == WITHHELD_HERE and name not in top[value])
                for name, inner in fields.items():
                    walk(inner, f"{value}.{name}")
    assert nested == [], "readings_file withholds top-level fields only"
    assert {value: fields for value, fields in top.items() if fields} == {value: tuple(fields) for value, fields in WITHHELD.items()}


# Everything that a built-in reader may say of a part it could not read (`leafpeek.extend.Unread`). It goes to every plugin, so none of it may be text read from
# the game: a fact is a whole number, or one of these words of LeafPeek's own. Whoever adds one must choose here too.
NUMBER = "a whole number: a place in a list, or how many"
UNREAD = {
    "descriptions": ({
        "box": {"covered", "no_dot", "gave_up", "normal_size"},
        "name": {"covered", "no_ink", "letters_unread", "several_texts", "no_such_item", "wrong_colour", "end_hidden"},
        "stat": {"label_unread", "no_value", "value_unread", "change_unread", "sum_differs", "word_unread"},
        "stats": {"no_type", "no_last_line"}, "requirement": {"unread"}, "jobs": {"unread"},
    }, {
        "box": NUMBER, "line": NUMBER, "lines": NUMBER, "read": NUMBER, "need": {"level", "str", "dex", "int", "luk", "fame"},
        "stat": {"Accuracy", "Critical Damage", "Critical Rate", "DEX", "Evasion", "INT", "Jump", "LUK", "Magic Attack", "Magic Def.", "MaxHP", "MaxMP", "STR", "Speed",
                 "Weapon Attack", "Weapon Def.", "Type", "Attack Speed", "Knockback Chance", "Remaining Enhancements"},
    }),
    "player_shop": ({"row": {"covered", "in_view", "perhaps_covered"}},
                    {"row": NUMBER, "name": {"read", "not_read", "not_known"}, "price": {"read", "not_read"}, "count": {"not_read"}}),
    "status_bar": ({"bar": {"another_scale"}}, {}),
}


def test_every_word_that_may_be_said_of_an_unread_part_is_sorted():
    said = {extension.name: ({part: set(codes) for part, codes in extension.reasons.parts.items()},
                             {fact: NUMBER if words is None else set(words) for fact, words in extension.reasons.facts.items()})
            for extension in BUILT_IN_EXTENSIONS if extension.reasons.parts or extension.reasons.facts}
    assert said == UNREAD


def test_the_names_of_stats_are_those_of_the_tables():
    """And of the four lines that the tables do not have."""
    assert LABELS == equipment.stat_names() | {"Type", "Attack Speed", "Knockback Chance", "Remaining Enhancements"}
