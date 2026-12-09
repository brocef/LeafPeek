"""Where the Market Analyzer keeps its visits, listings and sales: an SQLite database on a file in the plugin's data
folder, or in memory for a run only (`Store(":memory:")`). Seller names and shop titles are other players' words, so
they stay here, never in the repository or the plugin's log."""

from __future__ import annotations

import sqlite3
from collections import Counter
from pathlib import Path
from typing import Any

from leafpeek.plugins.market_analyzer.visits import Row, Sale, Visit

SCHEMA = """
create table if not exists visits (id integer primary key, seller text not null, server text, channel integer, map text,
    title text, started real not null, seen real not null, finished integer not null, own integer);
create table if not exists listings (visit integer not null references visits(id), name text not null, item_id integer,
    category text, price integer not null, per_bundle integer not null, count integer not null, sold integer not null,
    rows integer not null, was real);
create table if not exists sales (visit integer not null references visits(id), name text not null, item_id integer,
    category text, each real not null, items integer not null, time real not null);
create index if not exists listings_by_name on listings(name);
create index if not exists sales_by_name on sales(name);
create index if not exists visits_by_shop on visits(seller, server, finished);
"""
# Columns added after the first databases were made, with their type: added to an older database when it is opened
ADDED = {"visits": {"own": "integer"}}  # 1 the player's own shop, 0 another's, null not known
LISTING = """select l.name, l.item_id, l.category, l.price, l.per_bundle, l.count, l.sold, l.rows, l.was, v.id, v.seller, v.title,
    v.server, v.channel, v.map, v.seen, v.own from listings l join visits v on v.id = l.visit"""


def _columns(db: sqlite3.Connection, table: str) -> set[str]:
    return {row[1] for row in db.execute(f"pragma table_info({table})")}


class Store:
    def __init__(self, path: Path | str) -> None:
        self._db = sqlite3.connect(str(path), check_same_thread=False)
        self._db.executescript(SCHEMA)
        with self._db:
            for table, columns in ADDED.items():
                for name, kind in columns.items():
                    if name not in _columns(self._db, table):
                        try:
                            self._db.execute(f"alter table {table} add column {name} {kind}")
                        except sqlite3.OperationalError as error:  # another program opening the same database added it first
                            if "duplicate column name" not in str(error):
                                raise
        with self._db:  # a visit left open by a crash has its sales already, so the next visit is compared with it
            self._db.execute("update visits set finished = 1 where finished = 0")
        self.changes = 0  # counts writes, so that what is built from the store can tell when to build it again

    def close(self) -> None:
        self._db.close()

    def write(self, visit: Visit, finished: bool, sales: list[Sale], was: dict[tuple[str, float], float]) -> None:
        """Writes a visit with its listings and sales, replacing what was written of it before. A sale's time is when the
        visit began, the first sight of the shop since the visit it is compared with."""
        with self._db:
            mine = None if visit.own is None else int(visit.own)
            fields = (visit.seller, visit.server, visit.channel, visit.map, visit.title, visit.started, visit.seen, int(finished), mine)
            if visit.number is None:
                visit.number = self._db.execute("insert into visits (seller, server, channel, map, title, started, seen, finished, own) values (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                                                fields).lastrowid
            else:
                self._db.execute("update visits set seller = ?, server = ?, channel = ?, map = ?, title = ?, started = ?, seen = ?, finished = ?, own = ? where id = ?",
                                 (*fields, visit.number))
                self._db.execute("delete from listings where visit = ?", (visit.number,))
                self._db.execute("delete from sales where visit = ?", (visit.number,))
            self._db.executemany("insert into listings values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                                 [(visit.number, r.name, r.id, r.category, r.price, r.per_bundle, r.count, int(r.sold), n, was.get((r.name, r.each)))
                                  for r, n in visit.rows.items()])
            self._db.executemany("insert into sales values (?, ?, ?, ?, ?, ?, ?)",
                                 [(visit.number, s.name, s.id, s.category, s.each, s.items, visit.started) for s in sales])
        self.changes += 1

    def previous(self, visit: Visit) -> Counter | None:
        """The rows of the same shop's newest finished visit before this one, or None when there is none."""
        found = self._db.execute("select id from visits where seller = ? and server is ? and finished = 1 and id is not ? order by seen desc limit 1",
                                 (visit.seller, visit.server, visit.number)).fetchone()
        if found is None:
            return None
        rows = self._db.execute("select name, item_id, category, price, per_bundle, count, sold, rows from listings where visit = ?", found)
        return Counter({Row(n, i, c, p, b, k, bool(s)): times for n, i, c, p, b, k, s, times in rows})

    def counts(self) -> tuple[int, int]:
        return (self._db.execute("select count(*) from visits").fetchone()[0], self._db.execute("select coalesce(sum(rows), 0) from listings").fetchone()[0])

    def listings(self, name: str | None = None, since: float = 0.0, newest: int | None = None) -> list[dict[str, Any]]:
        """Listings with their visit, newest first: of one item, or of all."""
        query = LISTING + " where v.seen >= ?" + (" and l.name = ?" if name is not None else "") + " order by v.seen desc, l.rowid"
        query += f" limit {int(newest)}" if newest is not None else ""
        given = (since, name) if name is not None else (since,)
        keys = ("name", "id", "category", "price", "per_bundle", "count", "sold", "rows", "was", "visit", "seller", "title", "server", "channel", "map", "time", "own")
        return [{**dict(zip(keys, row)), "sold": bool(row[6]), "each": row[3] / row[4], "own": None if row[16] is None else bool(row[16])}
                for row in self._db.execute(query, given)]

    def sales(self, name: str, since: float = 0.0) -> list[dict[str, Any]]:
        query = "select s.each, s.items, s.time, v.seller from sales s join visits v on v.id = s.visit where s.name = ? and s.time >= ? order by s.time"
        return [dict(zip(("each", "items", "time", "seller"), row)) for row in self._db.execute(query, (name, since))]

    def names(self) -> list[str]:
        return [n for (n,) in self._db.execute("select distinct name from listings order by name")]

    def identity(self, name: str) -> tuple[int | None, str]:
        found = self._db.execute("select item_id, category from listings where name = ? limit 1", (name,)).fetchone()
        return found if found else (None, "")
