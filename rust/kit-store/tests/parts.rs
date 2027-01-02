//! The reader's file is SQLite's own, byte for byte and also in pages that are not used, whatever happened before and whatever the reader refused. Only between opening and the first change a few bytes of the first page differ
//! (`Filling::end` in `src/pages.rs`).
#![allow(clippy::unwrap_used, clippy::indexing_slicing)]

mod common;

use common::{Kit, Look, REFUSED, ROOM, Reader, V, made, rows};
use leafpeek_kit_store::PART;

/// A database with a large table, and a reader that has it.
fn both(many: usize) -> (Kit, Reader) {
    let file = made(4096, &rows(many));
    (Kit::open(&file, ROOM).unwrap(), Reader(file))
}

fn same(kit: &mut Kit, reader: &Reader, when: &str) {
    assert!(kit.whole() == reader.0, "{when}: the reader's file is another one");
}

#[test]
fn a_new_database_goes_over_whole() {
    let (mut kit, mut reader) = (Kit::new(), Reader(Vec::new()));
    assert_eq!(kit.look().unwrap(), Look { size: 0, numbers: Vec::new() });
    kit.run("create table a(b); insert into a values (1)").unwrap();
    assert_eq!(reader.hand_over(&mut kit, true), [0, 1]);
    same(&mut kit, &reader, "new");
}

#[test]
fn only_what_changed_goes_over() {
    let (mut kit, mut reader) = both(20_000);
    assert!(reader.0.len() > 4_000_000);
    kit.change("update a set b = 'other' where id = 10000", &[]).unwrap();
    assert_eq!(reader.hand_over(&mut kit, true).len(), 2, "the first page, and the one with the row");
    same(&mut kit, &reader, "one row");
    assert!(reader.hand_over(&mut kit, true).is_empty());
    kit.begin().unwrap();
    kit.change("delete from a", &[]).unwrap();
    kit.roll_back().unwrap();
    assert!(reader.hand_over(&mut kit, true).is_empty(), "after a whole that was taken back");
}

/// The reader has the file as it came, in which a few bytes of the first page are others. The first change has to bring them along.
#[test]
fn opening_alone_changes_nothing_and_the_first_change_brings_the_first_page() {
    for page in [512, 1024, 2048, 4096, 8192, 65_536] {
        let file = made(page, &rows(3001));
        let (mut kit, mut reader) = (Kit::open(&file, ROOM).unwrap(), Reader(file));
        assert_eq!(kit.look().unwrap().numbers, [0; 0], "pages of {page}");
        kit.change("update a set b = 'other' where id = 3000", &[]).unwrap();
        assert_eq!(reader.hand_over(&mut kit, true)[0], 0);
        same(&mut kit, &reader, &format!("pages of {page}"));
    }
}

/// With small pages the file's last part can be shorter than 4,096 bytes.
#[test]
fn pages_of_every_size_grow_and_shrink() {
    for page in [512, 1024, 8192, 65_536] {
        let file = made(page, &format!("pragma auto_vacuum = full; {}", rows(500)));
        let (mut kit, mut reader, mut short) = (Kit::open(&file, ROOM).unwrap(), Reader(file), 0);
        for step in 0..40 {
            kit.change("insert into a(b) select hex(zeroblob(?))", &[V::N(f64::from(step * 37))]).unwrap();
            if step % 5 == 4 {
                kit.change("delete from a where id % 7 = ?", &[V::N(f64::from(step % 7))]).unwrap();
            }
            reader.hand_over(&mut kit, true);
            same(&mut kit, &reader, &format!("pages of {page}, step {step}"));
            short += usize::from(!reader.0.len().is_multiple_of(PART));
        }
        assert_eq!(short > 0, page < PART, "pages of {page}: {short} times a short last part");
    }
}

#[test]
fn refused_and_then_a_change_elsewhere() {
    let (mut kit, mut reader) = both(20_000);
    kit.change("update a set b = 'first' where id = 15000", &[]).unwrap();
    let refused = reader.hand_over(&mut kit, false);
    kit.change("update a set b = 'second' where id = 20", &[]).unwrap();
    let taken = reader.hand_over(&mut kit, true);
    assert!(refused.iter().all(|number| taken.contains(number)) && taken.len() == refused.len() + 1, "{refused:?}, then {taken:?}");
    same(&mut kit, &reader, "refused, then a change elsewhere");
}

#[test]
fn refused_and_then_shorter_or_longer() {
    let file = made(4096, &format!("pragma auto_vacuum = full; {}", rows(5000)));
    let (mut kit, mut reader) = (Kit::open(&file, ROOM).unwrap(), Reader(file));
    kit.run("create table more as select * from a").unwrap();
    reader.hand_over(&mut kit, false);
    kit.run("drop table more; delete from a where id > 2000").unwrap();
    reader.hand_over(&mut kit, true);
    same(&mut kit, &reader, "refused, then shorter");
    kit.run("delete from a where id > 1000").unwrap();
    reader.hand_over(&mut kit, false);
    kit.run("create table more as select * from a").unwrap();
    reader.hand_over(&mut kit, true);
    same(&mut kit, &reader, "refused, then longer");
}

#[test]
fn refused_twice() {
    let (mut kit, mut reader) = both(20_000);
    kit.change("update a set b = 'first' where id = 15000", &[]).unwrap();
    let first = reader.hand_over(&mut kit, false);
    assert_eq!(reader.hand_over(&mut kit, false), first);
    kit.run("create table more as select * from a limit 3000").unwrap();
    reader.hand_over(&mut kit, false);
    reader.hand_over(&mut kit, true);
    same(&mut kit, &reader, "refused again and again");
}

#[test]
fn no_look_within_a_transaction() {
    let (mut kit, mut reader) = both(2000);
    kit.begin().unwrap();
    kit.change("update a set b = 'never kept'", &[]).unwrap();
    assert_eq!(kit.look().unwrap_err().0, REFUSED);
    kit.roll_back().unwrap();
    assert!(reader.hand_over(&mut kit, true).is_empty());
    kit.change("update a set b = 'kept' where id = 1000", &[]).unwrap();
    assert_eq!(reader.hand_over(&mut kit, true).len(), 2);
    same(&mut kit, &reader, "after the rollback");
}

#[test]
fn one_look_at_a_time_and_none_of_its_bytes_afterwards() {
    let (mut kit, _) = both(2000);
    assert!(kit.bytes(0, 1).is_err());
    kit.change("update a set b = 'x'", &[]).unwrap();
    let count = kit.look().unwrap().numbers.len();
    assert!(count > 2 && kit.look().is_err());
    assert!(kit.bytes(count - 1, 1).is_ok());
    assert!(kit.bytes(count, 1).is_err() && kit.bytes(0, count + 1).is_err() && kit.bytes(usize::MAX, 2).is_err());
    kit.call(17, &[]).unwrap();
    assert!(kit.bytes(0, 1).is_err());
}

/// SQLite does not write a page whose content nobody needs any more, but its cache still has it. The look has to see what the file has, which is also what its bytes are taken from.
#[test]
fn after_a_deletion_the_bytes_are_those_of_the_look() {
    let (mut kit, mut reader) = both(12_000);
    kit.change("delete from a where id % 5 <> 0", &[]).unwrap();
    reader.hand_over(&mut kit, true);
    same(&mut kit, &reader, "after a deletion");
    kit.run("create table h as select * from a; drop table h").unwrap();
    reader.hand_over(&mut kit, true);
    same(&mut kit, &reader, "after a table that came and went");
}

#[test]
fn bytes_that_changed_since_the_look_are_not_given_out() {
    let (mut kit, mut reader) = both(20_000);
    kit.change("update a set b = 'first' where id = 15000", &[]).unwrap();
    assert_eq!(kit.look().unwrap().numbers.len(), 2);
    kit.change("update a set b = 'other' where id = 15000", &[]).unwrap();
    assert_eq!(kit.bytes(1, 1).unwrap_err().0, REFUSED);
    kit.call(17, &[]).unwrap();
    reader.hand_over(&mut kit, true);
    same(&mut kit, &reader, "after a change between the look and its bytes");
}

/// A name that stands nowhere else in a file.
const NAME: &str = "Quillwhistle";

fn has_the_name(reader: &Reader) -> bool {
    reader.0.windows(NAME.len()).any(|its| its == NAME.as_bytes())
}

/// SQLite by itself only notes that the room of a deleted row is free, and what stood there stays until something else comes. Looked at is the file as the reader has it, put together from what was handed over, and not SQLite's own memory.
#[test]
fn what_is_deleted_is_overwritten_in_the_readers_file() {
    // The numbers go through the table in another order than they come, so that SQLite divides pages and moves rows between them
    let fills = format!(
        "create table a(id integer primary key, b text); create index i on a(b); create table stays(c); insert into stays values ('stays');
        with recursive m(x) as (select 1 union all select x + 1 from m limit 500) insert into a select x * 211 % 503, '{NAME}' || x from m;
        insert into a select 1000, '{NAME}' || group_concat(b) from a"
    );
    for (goes, sql) in [("delete", "delete from a"), ("update", "update a set b = 'x'"), ("drop table", "drop table a"), ("one by one", "")] {
        let (mut kit, mut reader) = (Kit::new(), Reader(Vec::new()));
        kit.run(&fills).unwrap();
        assert!(kit.one("select max(length(b)) from a").as_u64().unwrap() > 4096, "one row is longer than a page");
        reader.hand_over(&mut kit, true);
        assert!(has_the_name(&reader), "{goes}: it was there before");
        kit.run(sql).unwrap();
        if sql.is_empty() {
            (0..=1000).for_each(|id| _ = kit.change("delete from a where id = ?", &[V::N(f64::from(id * 211 % 1001))]).unwrap());
        }
        reader.hand_over(&mut kit, true);
        assert!(!has_the_name(&reader), "{goes}: the name is still in the file");
        same(&mut kit, &reader, goes);
    }
}

/// From one moment: what changes while a hand-over is on its way goes with the next one.
#[test]
fn a_change_while_the_parts_are_on_their_way_goes_with_the_next() {
    let (mut kit, mut reader) = both(2000);
    kit.change("update a set b = 'first' where id = 1000", &[]).unwrap();
    let look = kit.look().unwrap();
    let bytes = kit.bytes(0, look.numbers.len()).unwrap();
    kit.change("update a set b = 'second' where id = 1000", &[]).unwrap();
    kit.call(16, &[]).unwrap();
    for (number, its) in look.numbers.iter().zip(bytes.chunks(PART)) {
        reader.0[number * PART..][..PART].copy_from_slice(its);
    }
    assert!(kit.whole() != reader.0);
    reader.hand_over(&mut kit, true);
    same(&mut kit, &reader, "the next one");
}

/// 400 changes from a fixed seed, with tables that go, what is taken back, and indexes that come and go. One in four hand-overs is refused, and some changes wait for the next.
#[test]
fn four_hundred_changes_by_chance() {
    let file = made(4096, "pragma auto_vacuum = full; create table a(id integer primary key, b text); create table c(d)");
    let (mut kit, mut reader, mut chance) = (Kit::open(&file, ROOM).unwrap(), Reader(file), 1_u64);
    let (mut shorter, mut refused) = (0, 0);
    kit.run("insert into c values (1)").unwrap(); // from the first change on the files are equal in every byte
    reader.hand_over(&mut kit, true);
    for round in 0..400 {
        chance = chance.wrapping_mul(6_364_136_223_846_793_005).wrapping_add(1_442_695_040_888_963_407);
        let some = chance >> 40;
        match (chance >> 33) % 9 {
            0..=3 => kit
                .run(&format!(
                    "with recursive m(x) as (select 1 union all select x + 1 from m limit {}) insert into a(b) select hex(zeroblob({})) || x from m",
                    1 + some % 60,
                    some % 900
                ))
                .unwrap(),
            4 => kit.run(&format!("delete from a where id % {} = 0", 2 + some % 5)).unwrap(),
            5 => kit.run(&format!("update a set b = b || 'x' where id % 17 = {}", some % 17)).unwrap(),
            6 => {
                kit.begin().unwrap();
                kit.run("delete from a; insert into c values (hex(zeroblob(20000)))").unwrap();
                kit.roll_back().unwrap();
            }
            7 => kit.run("create index if not exists i on a(b)").unwrap(),
            _ => kit.run("drop index if exists i; delete from c; insert into c values (hex(zeroblob(9000)))").unwrap(),
        }
        let before = reader.0.len();
        match (chance >> 20) % 4 {
            0 => {
                reader.hand_over(&mut kit, false);
                refused += 1;
            }
            1 => {}
            _ => {
                reader.hand_over(&mut kit, true);
                same(&mut kit, &reader, &format!("round {round}"));
            }
        }
        shorter += usize::from(reader.0.len() < before);
    }
    assert!(shorter > 15 && refused > 60, "{shorter} times shorter, {refused} times refused");
}

/// As above with a database larger than SQLite's cache, and with what leaves pages unused: many rows deleted, tables that come and go, and wholes that are taken back in both ways. Every byte has to be right, also in the unused ones.
#[test]
fn changes_by_chance_in_a_database_larger_than_the_cache() {
    let (mut kit, mut reader) = both(12_000);
    kit.run("create table u(k unique); insert into u values (1)").unwrap();
    reader.hand_over(&mut kit, true);
    let mut chance = 7_u64;
    for round in 0..600 {
        chance = chance.wrapping_mul(6_364_136_223_846_793_005).wrapping_add(1_442_695_040_888_963_407);
        let some = chance >> 40;
        let back = (chance >> 24).is_multiple_of(3);
        if back {
            kit.begin().unwrap();
        }
        match (chance >> 33) % 6 {
            0 | 1 => kit.run(&format!("insert into a(b) select b || 'x' from a limit {}", some % 4000)).unwrap(),
            2 => kit.run(&format!("delete from a where id % {} <> 0", 2 + some % 4)).unwrap(),
            3 => kit.run(&format!("update a set b = hex(zeroblob({})) where id % {} = 0", some % 300, 1 + some % 9)).unwrap(),
            4 => kit.run("create table h as select * from a; drop table h").unwrap(),
            _ => kit.run("create index i on a(b); drop index i").unwrap(),
        }
        if back {
            if some.is_multiple_of(2) {
                kit.change("insert or rollback into u values (1)", &[]).unwrap_err();
            }
            kit.roll_back().unwrap();
        }
        let takes = (chance >> 20) % 4 != 0;
        reader.hand_over(&mut kit, takes);
        if takes {
            same(&mut kit, &reader, &format!("round {round}"));
        }
    }
}
