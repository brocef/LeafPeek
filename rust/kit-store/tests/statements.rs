//! What goes in, what comes out, what is refused, and what is left after an error.
#![allow(clippy::unwrap_used, clippy::indexing_slicing)]

mod common;

use std::sync::atomic::Ordering::Relaxed;

use common::{DAMAGED, FULL, Kit, OVER, REFUSED, TOO_LONG, TOO_MUCH, V, made, rows};
use rusqlite::Connection;
use serde_json::{Value, json};

const LARGEST: f64 = 9_007_199_254_740_991.0;

fn kind<T: std::fmt::Debug>(said: common::Said<T>) -> u32 {
    said.unwrap_err().0
}

/// Refused by the one that SQLite asks who may do what, and not for another reason that happens to have the same number.
fn forbidden<T: std::fmt::Debug>(said: common::Said<T>) -> bool {
    let (kind, why) = said.unwrap_err();
    kind == REFUSED && why.contains("not allowed")
}

#[test]
fn values_come_back_as_they_went_in() {
    let mut kit = Kit::new();
    kit.run("create table a(b)").unwrap();
    let values = [
        V::N(0.0),
        V::N(-0.0),
        V::N(1.0),
        V::N(-7.0),
        V::N(LARGEST),
        V::N(-LARGEST),
        V::N(1.5),
        V::N(0.1),
        V::N(-1.0e-300),
        V::T(""),
        V::T("Größe \u{1F600} \"quoted\"\n\0end"),
        V::Null,
    ];
    let wanted = [
        json!(0),
        json!(0),
        json!(1),
        json!(-7),
        json!(9_007_199_254_740_991_i64),
        json!(-9_007_199_254_740_991_i64),
        json!(1.5),
        json!(0.1),
        json!(-1.0e-300),
        json!(""),
        json!("Größe \u{1F600} \"quoted\"\n\0end"),
        Value::Null,
    ];
    for (value, wanted) in values.into_iter().zip(wanted) {
        kit.run("delete from a").unwrap();
        kit.change("insert into a values (?)", &[value]).unwrap();
        assert_eq!(kit.one("select b from a"), wanted);
    }
}

#[test]
fn whole_numbers_are_kept_as_whole_ones_and_others_as_real() {
    let mut kit = Kit::new();
    for (number, wanted) in [(3.0, "integer"), (LARGEST, "integer"), (3.5, "real")] {
        assert_eq!(kit.ask("select typeof(?)", &[V::N(number)]).unwrap(), [json!(wanted)]);
    }
}

#[test]
fn a_real_of_any_size_comes_out() {
    let mut kit = Kit::new();
    assert_eq!(kit.ask("select 1e300, 9007199254740993.0, 5.0, 4.9e-324", &[]).unwrap(), [json!(1e300), json!(9_007_199_254_740_992.0), json!(5.0), json!(4.9e-324)]);
}

#[test]
fn what_javascript_would_have_wrongly_is_refused_going_in() {
    let mut kit = Kit::new();
    kit.run("create table a(b)").unwrap();
    for value in
        [V::N(LARGEST + 1.0), V::N(-LARGEST - 1.0), V::N(1e300), V::N(f64::NAN), V::N(f64::INFINITY), V::N(f64::NEG_INFINITY), V::Broken(&[0xC3]), V::Broken(&[b'a', 0xFF])]
    {
        assert_eq!(kind(kit.change("insert into a values (?)", &[value])), REFUSED);
    }
    assert_eq!(kit.one("select count(*) from a"), json!(0));
}

#[test]
fn what_javascript_would_have_wrongly_is_refused_coming_out() {
    let mut kit = Kit::new();
    for sql in [
        "select 9007199254740992",
        "select -9007199254740992",
        "select -9223372036854775807 - 1",
        "select 9e999",
        "select -9e999",
        "select x'00'",
        "select zeroblob(3)",
        "select cast(x'c3' as text)",
    ] {
        assert_eq!(kind(kit.ask(sql, &[])), REFUSED, "{sql}");
    }
    assert_eq!(kit.one("select cast(9007199254740993 as text)"), json!("9007199254740993"));
}

#[test]
fn a_text_has_a_million_bytes_at_most() {
    let mut kit = Kit::new();
    let (most, more) = ("x".repeat(999_990), "x".repeat(1_000_001));
    assert_eq!(kit.ask("select length(?)", &[V::T(&most)]).unwrap(), [json!(999_990)]);
    assert_eq!(kind(kit.ask("select length(?)", &[V::T(&more)])), REFUSED);
    assert_eq!(kind(kit.ask("select length(replace(hex(zeroblob(400000)), '0', '000'))", &[])), TOO_MUCH);
    // A row whose texts are each short enough. The answer names the limit and a way out, where SQLite says "string or blob too big"
    kit.run("create table a(b, c)").unwrap();
    let (kind_of_it, says) = kit.change("insert into a values (hex(zeroblob(260000)), hex(zeroblob(260000)))", &[]).unwrap_err();
    assert_eq!((kind_of_it, says.as_str()), (TOO_MUCH, "a text or a row would have more than 1,000,000 bytes. Divide it into several rows."));
    assert_eq!(kind(kit.run(&format!("select 1 -- {more}"))), REFUSED);
}

#[test]
fn columns_have_their_names() {
    let mut kit = Kit::new();
    let said = kit.call(7, &common::question("select 1 as \"a \"\"b\"\"\", 'x' as c union all select 2, null", &[])).unwrap();
    assert_eq!(serde_json::from_slice::<Value>(&said).unwrap(), json!({ "columns": ["a \"b\"", "c"], "values": [1, "x", 2, null] }));
    assert_eq!(kit.ask("select 1 as a where 0", &[]).unwrap(), Vec::<Value>::new());
    assert_eq!(kind(kit.ask("select 1 as a, 2 as a", &[])), REFUSED);
}

/// The same question before and after a change to the table. A statement that was kept from before has the old names, and SQLite puts the new values behind them.
#[test]
fn a_table_that_has_changed_is_answered_as_it_is_now() {
    const ALL: &str = "select * from visits";
    let all = |kit: &mut Kit| serde_json::from_slice::<Value>(&kit.call(7, &common::question(ALL, &[])).unwrap()).unwrap();
    let mut kit = Kit::new();
    kit.run("create table visits(world, start); insert into visits values ('Windia', 12)").unwrap();
    for (change, wanted) in [
        ("select 1", json!({ "columns": ["world", "start"], "values": ["Windia", 12] })),
        ("drop table visits; create table visits(start, world); insert into visits values (12, 'Windia')", json!({ "columns": ["start", "world"], "values": [12, "Windia"] })),
        ("alter table visits add column seen default 3", json!({ "columns": ["start", "world", "seen"], "values": [12, "Windia", 3] })),
        ("alter table visits rename column seen to found", json!({ "columns": ["start", "world", "found"], "values": [12, "Windia", 3] })),
        ("alter table visits drop column start", json!({ "columns": ["world", "found"], "values": ["Windia", 3] })),
    ] {
        kit.run(change).unwrap();
        assert_eq!(all(&mut kit), wanted, "after {change}");
    }
    let before = all(&mut kit);
    kit.begin().unwrap();
    kit.change("alter table visits add column more", &[]).unwrap();
    assert_eq!(all(&mut kit)["columns"], json!(["world", "found", "more"]));
    kit.roll_back().unwrap();
    assert_eq!(all(&mut kit), before, "after a whole that was taken back");
    // A change too
    kit.run("create table few(a); create table more(a, b); insert into more values (1, 2)").unwrap();
    kit.change("insert into few select * from visits where 0", &[]).unwrap_err();
    kit.run("alter table visits drop column found").unwrap();
    assert_eq!(kit.change("insert into few select * from visits", &[]).unwrap().0, 1);
}

#[test]
fn a_change_says_how_many_rows_and_the_last_new_one() {
    let mut kit = Kit::new();
    kit.run("create table a(id integer primary key, b)").unwrap();
    assert_eq!(kit.change("insert into a(b) values (1), (2), (3)", &[]).unwrap(), (3, Some(3)));
    assert_eq!(kit.change("update a set b = 0 where id > 1", &[]).unwrap(), (2, Some(3)));
    assert_eq!(kit.change("create table c(d)", &[]).unwrap(), (0, None), "not the two of the statement before");
    assert_eq!(kit.change("create table if not exists c(d)", &[]).unwrap(), (0, None));
    assert_eq!(kit.change("insert or ignore into a(id, b) values (1, 9)", &[]).unwrap(), (0, None), "not the number of another row");
    assert_eq!(kit.change("insert into a(b) select b from a where 0", &[]).unwrap(), (0, None));
    kit.run("create view v as select b from a; create trigger t instead of insert on v begin insert into a(b) values (new.b); end").unwrap();
    assert_eq!(kit.change("insert into v values (8)", &[]).unwrap(), (0, None), "SQLite counts no row that a trigger adds");
    assert_eq!(kit.one("select count(*) from a where b = 8"), json!(1));
    assert_eq!(kit.change("insert into a(id) values (9007199254740992)", &[]).unwrap(), (1, None), "a number that JavaScript does not have");
}

#[test]
fn each_call_takes_only_its_own_kind_of_statement() {
    let mut kit = Kit::new();
    kit.run("create table a(b); insert into a values (1)").unwrap();
    for sql in [
        "insert into a values (2)",
        "insert into a values (2) returning b",
        "pragma user_version = 3",
        "delete from a",
        "",
        "  -- nothing",
        "select 1; select 2",
        "select 1; delete from a",
        "select ?",
        "select 1\0; select 2",
    ] {
        assert_eq!(kind(kit.ask(sql, &[])), REFUSED, "ask {sql:?}");
    }
    for sql in ["select 1", "insert into a values (2) returning b", "insert into a values (2); insert into a values (3)", "", "insert into a values (?)"] {
        assert_eq!(kind(kit.change(sql, &[])), REFUSED, "change {sql:?}");
    }
    assert_eq!(kind(kit.change("insert into a values (?)", &[V::N(1.0), V::N(2.0)])), REFUSED);
    assert_eq!(kind(kit.run("insert into a values (5); insert into a values (?)")), REFUSED);
    assert_eq!(kit.ask("select b from a", &[]).unwrap(), [json!(1)]);
    assert_eq!(kit.ask("select 1; -- and a word on it", &[]).unwrap(), [json!(1)]);
}

#[test]
fn what_sql_may_not_do_is_refused_and_changes_nothing() {
    let mut kit = Kit::new();
    kit.run("create table a(b); insert into a values (1)").unwrap();
    let before = kit.whole();
    for sql in [
        "attach 'other' as other",
        "detach main",
        "vacuum",
        "vacuum into 'other'",
        "begin",
        "commit",
        "end",
        "rollback",
        "savepoint mine",
        "release kit",
        "rollback to kit",
        "pragma journal_mode = wal",
        "pragma journal_mode",
        "pragma foreign_keys = on",
        "pragma writable_schema = on",
        "pragma page_size = 512",
        "pragma max_page_count = 1000000",
        "pragma hard_heap_limit = 1",
        "pragma locking_mode = normal",
        "pragma auto_vacuum = full",
        "pragma secure_delete = off",
        "select * from pragma_journal_mode",
        "create virtual table mine using sqlite_dbpage",
        "create virtual table mine using fts5(b)",
        "create virtual table mine using dbstat",
        "create virtual table mine using no_such_module",
        "update sqlite_schema set sql = ''",
    ] {
        assert_eq!(kind(kit.run(sql)), REFUSED, "{sql}");
        assert!(!kit.size().1, "{sql} left a transaction open");
    }
    assert!(kit.whole() == before);
}

#[test]
fn what_is_not_allowed_is_named() {
    let mut kit = Kit::new();
    kit.run("create table a(b)").unwrap();
    for (sql, says) in [
        ("begin", "`whole`"),
        ("commit", "`whole`"),
        ("rollback", "`whole`"),
        ("savepoint mine", "`whole`"),
        ("release mine", "`whole`"),
        ("attach 'x' as x", "`attach`"),
        ("detach main", "`attach`"),
        ("vacuum", "`vacuum`"),
        ("pragma foreign_keys = on", "only these pragmas: table_info, "),
        ("pragma journal_mode", "only these pragmas: table_info, "),
        ("create virtual table mine using fts5(b)", "virtual table"),
        ("select * from sqlite_dbpage", "sqlite_dbpage"),
    ] {
        let run = kit.run(sql).unwrap_err();
        assert!(run.0 == REFUSED && run.1.contains("not allowed") && run.1.contains(says), "run {sql}: {run:?}");
        let change = kit.change(sql, &[]).unwrap_err();
        assert!(change.0 == REFUSED && (change.1 == run.1 || change.1.contains("gives no rows")), "change {sql}: {change:?}");
    }
    // What was refused before is no reason for another error
    assert!(kit.run("insert into nowhere values (1)").unwrap_err().1.contains("no such table"));
    assert!(kit.ask("selct 1", &[]).unwrap_err().1.contains("syntax error"));
}

#[test]
fn the_pragmas_that_are_allowed_answer() {
    let mut kit = Kit::new();
    kit.run("create table a(b text); create index i on a(b); pragma user_version = 7").unwrap();
    assert_eq!(kit.one("pragma user_version"), json!(7));
    assert_eq!(kit.one("pragma quick_check"), json!("ok"));
    assert_eq!(kit.one("pragma page_count"), json!(3));
    assert_eq!(kit.one("pragma freelist_count"), json!(0));
    assert_eq!(kit.ask("select name from pragma_table_info('a')", &[]).unwrap(), [json!("b")]);
    assert_eq!(kit.ask("pragma index_list(a)", &[]).unwrap()[1], json!("i"));
    assert_eq!(kit.ask("pragma index_info(i)", &[]).unwrap()[2], json!("b"));
}

#[test]
fn nobody_but_the_kit_gets_at_the_pages() {
    let mut kit = Kit::new();
    kit.run("create table a(b); insert into a values (1)").unwrap();
    for sql in [
        "select * from sqlite_dbpage",
        "select count(data) from SQLITE_DBPAGE",
        "select count(data) from sqlite_dbpage('main')",
        "select (select pgno from sqlite_dbpage)",
        "select count(*) from sqlite_dbpage",
    ] {
        assert_eq!(kind(kit.ask(sql, &[])), REFUSED, "{sql}");
    }
    let before = kit.whole();
    for sql in ["insert into sqlite_dbpage(pgno, data) values (2, zeroblob(4096))", "update sqlite_dbpage set data = zeroblob(4096) where pgno = 2", "delete from sqlite_dbpage"] {
        assert_eq!(kind(kit.run(sql)), REFUSED, "{sql}");
        assert_eq!(kind(kit.change(sql, &[])), REFUSED, "{sql}");
    }
    assert!(kit.whole() == before);
    // Through a view or a trigger, also right after the kit itself has looked and the statement is known
    let _ = kit.run("create view v as select data from sqlite_dbpage");
    assert_eq!(kind(kit.ask("select count(data) from v", &[])), REFUSED);
    let _ = kit.run("create trigger t after insert on a begin insert into sqlite_dbpage(pgno, data) values (2, zeroblob(4096)); end");
    let _ = kit.change("insert into a values (2)", &[]);
    kit.look().unwrap();
    kit.bytes(0, 1).unwrap();
    // Through a view SQLite itself shows the table to nobody
    assert!(kit.ask("select count(data) from v", &[]).unwrap_err().1.contains("unsafe use of virtual table"));
    assert_eq!(kit.one("pragma quick_check"), json!("ok"));
}

/// The kit keeps its own statements ready. In its very words a plugin must not get at one of them: SQLite does not ask again who wants it.
#[test]
fn the_kits_own_statements_are_out_of_reach() {
    let mut kit = Kit::new();
    kit.run("create table a(b); insert into a values (1)").unwrap();
    kit.look().unwrap();
    kit.bytes(0, 1).unwrap();
    for (sql, values) in [
        ("select data from sqlite_dbpage", &[][..]),
        ("select data from sqlite_dbpage where pgno = ?", &[V::N(1.0)]),
        ("select data from sqlite_dbpage where pgno = ?", &[V::N(99.0)]),
        ("pragma page_size", &[]),
    ] {
        assert!(forbidden(kit.ask(sql, values)), "{sql}");
        assert!(forbidden(kit.change(sql, values)), "{sql} as a change");
    }
    assert!(forbidden(kit.change("insert into sqlite_dbpage(pgno, data) values (?, ?)", &[V::N(2.0), V::T("x")])));
    assert_eq!(kit.one("pragma quick_check"), json!("ok"));
}

#[test]
fn an_error_holds_no_value_that_was_given() {
    let mut kit = Kit::new();
    kit.run("create table a(b text unique check (b <> 'never'), c integer) strict; insert into a values ('a secret', 1)").unwrap();
    for (sql, value) in [
        ("insert into a values (?, 2)", V::T("a secret")),
        ("insert into a values ('x', ?)", V::T("a secret")),
        ("insert into nowhere values (?)", V::T("a secret")),
        ("insert into a values (?, 1, 'a literal secret')", V::T("a secret")),
        ("insert into a values (?, no_such_column || 'a literal secret')", V::T("a secret")),
        ("select cast(x'c3' as text) || ?", V::T("a secret")),
    ] {
        let (_, text) = if sql.starts_with("select") { kit.ask(sql, &[value]).map(|_| ()) } else { kit.change(sql, &[value]).map(|_| ()) }.unwrap_err();
        assert!(!text.is_empty() && !text.contains("secret"), "{sql}: {text}");
    }
}

#[test]
fn broken_text_is_found_and_mended() {
    let file = made(4096, "create table visits(id integer primary key, server text); insert into visits(server) values ('Windia'), (cast(x'57c3' as text)), (null), ('Bera')");
    let mut kit = Kit::open(&file, common::ROOM).unwrap();
    assert_eq!(kind(kit.ask("select server from visits", &[])), REFUSED);
    assert_eq!(kit.ask("select distinct hex(server) from visits where server is not null order by id", &[]).unwrap(), [json!("57696E646961"), json!("57C3"), json!("42657261")]);
    assert_eq!(kit.change("update visits set server = null where hex(server) = ?", &[V::T("57C3")]).unwrap().0, 1);
    assert_eq!(kit.ask("select server from visits order by id", &[]).unwrap(), [json!("Windia"), Value::Null, Value::Null, json!("Bera")]);
}

#[test]
fn a_row_may_refer_to_a_missing_one() {
    let mut kit = Kit::new();
    kit.run("create table a(id integer primary key); create table b(a integer references a(id)); insert into b values (77)").unwrap();
    assert_eq!(kit.one("select a from b"), json!(77));
}

#[test]
fn several_statements_are_all_done_or_none() {
    let mut kit = Kit::new();
    assert_eq!(kind(kit.run("create table a(b); insert into a values (1); insert into nowhere values (1)")), REFUSED);
    assert_eq!(kit.one("select count(*) from sqlite_schema"), json!(0));
    kit.run("create table a(b unique)").unwrap();
    assert_eq!(kind(kit.run("insert into a values (1); insert or rollback into a values (1); insert into a values (2)")), REFUSED);
    assert_eq!(kit.one("select count(*) from a"), json!(0));
}

/// With `fail` SQLite keeps what a statement had done before its error. The kit would not hear of it, and so the reader neither.
#[test]
fn a_statement_that_fails_halfway_keeps_nothing() {
    let make = "create table a(b unique); create table strict_one(b unique on conflict fail); insert into a values (3), (11); insert into strict_one values (3);
        create table started(b); create trigger t before insert on started when new.b = 3 begin insert into a values (100); select raise(fail, 'no three'); end;
        create table ends(b); create trigger u before insert on ends when new.b = 3 begin select raise(rollback, 'no three at all'); end";
    let count = "select (select count(*) from a) || ' ' || (select count(*) from strict_one) || ' ' || (select count(*) from started) || ' ' || (select count(*) from ends)";
    for (sql, ends_the_whole) in [
        ("insert or fail into a values (1), (2), (3), (4)", false),
        ("update or fail a set b = b + 8", false),
        ("insert into strict_one values (1), (2), (3)", false),
        ("insert into started values (1), (2), (3)", false),
        ("insert into a values (1), (2), (3)", false),
        ("insert or rollback into a values (1), (2), (3)", true),
        ("insert into ends values (1), (2), (3)", true),
    ] {
        let mut kit = Kit::new();
        kit.run(make).unwrap();
        let before = kit.whole();
        assert_eq!(kind(kit.change(sql, &[])), REFUSED, "{sql}");
        assert!(!kit.size().1, "{sql} left a transaction open");
        assert_eq!(kind(kit.run(sql)), REFUSED, "{sql}");
        assert!(kit.whole() == before, "{sql} left something behind");
        // Within a whole that catches the error, and goes on
        kit.begin().unwrap();
        kit.change("insert into a values (50)", &[]).unwrap();
        assert_eq!(kind(kit.change(sql, &[])), REFUSED, "{sql}");
        assert_eq!(kit.change("insert into a values (51)", &[]).is_err(), ends_the_whole, "{sql}");
        assert_eq!(kit.commit().is_err(), ends_the_whole, "{sql}");
        assert_eq!(kit.one(count), json!(if ends_the_whole { "2 1 0 0" } else { "4 1 0 0" }), "{sql}");
    }
}

#[test]
fn a_whole_is_kept_or_taken_back() {
    let mut kit = Kit::new();
    kit.run("create table a(b unique)").unwrap();
    kit.begin().unwrap();
    assert_eq!(kind(kit.begin()), REFUSED);
    kit.change("insert into a values (1)", &[]).unwrap();
    // An error that the function catches costs that call alone
    assert_eq!(kind(kit.run("insert into a values (2); insert into a values (1)")), REFUSED);
    assert!(kit.size().1);
    kit.commit().unwrap();
    assert_eq!(kit.ask("select b from a", &[]).unwrap(), [json!(1)]);
    kit.begin().unwrap();
    kit.change("insert into a values (3)", &[]).unwrap();
    kit.roll_back().unwrap();
    assert_eq!(kit.one("select count(*) from a"), json!(1));
    assert_eq!(kind(kit.commit()), REFUSED);
}

/// Otherwise the changes after that would be kept one by one.
#[test]
fn after_sqlite_has_taken_a_whole_back_nothing_more_is_done_within_it() {
    let mut kit = Kit::new();
    kit.run("create table a(b unique); insert into a values (1)").unwrap();
    kit.begin().unwrap();
    assert_eq!(kind(kit.change("insert or rollback into a values (1)", &[])), REFUSED);
    assert_eq!(kind(kit.change("insert into a values (2)", &[])), REFUSED);
    assert_eq!(kind(kit.run("insert into a values (3)")), REFUSED);
    assert_eq!(kind(kit.look()), REFUSED);
    assert_eq!(kind(kit.commit()), REFUSED);
    kit.change("insert into a values (4)", &[]).unwrap();
    assert_eq!(kit.ask("select b from a", &[]).unwrap(), [json!(1), json!(4)]);
}

const ENDLESS: &str = "with recursive m(x) as (select 1 union all select x + 1 from m) select count(*) from m";

#[test]
fn a_statement_that_takes_too_long_ends_and_the_next_is_answered() {
    let mut kit = Kit::new();
    kit.run("create table a(b)").unwrap();
    kit.step.store(100, Relaxed);
    assert_eq!(kind(kit.ask(ENDLESS, &[])), TOO_LONG);
    assert_eq!(kit.one("select 1"), json!(1));
    assert_eq!(kind(kit.change(&format!("insert into a {ENDLESS}"), &[])), TOO_LONG);
    assert_eq!(kind(kit.run(&format!("insert into a values (1); insert into a {ENDLESS}"))), TOO_LONG);
    assert_eq!(kit.one("select count(*) from a"), json!(0));
    // Within a whole all of it is taken back, also what came before
    kit.begin().unwrap();
    kit.change("insert into a values (1)", &[]).unwrap();
    assert_eq!(kind(kit.ask(ENDLESS, &[])), TOO_LONG);
    assert!(!kit.size().1);
    assert_eq!(kind(kit.change("insert into a values (2)", &[])), REFUSED);
    kit.roll_back().unwrap();
    assert_eq!(kit.one("select count(*) from a"), json!(0));
}

/// The kit's own check and its look go on for as long as they need.
#[test]
fn what_the_kit_asks_has_no_limit_of_time() {
    let file = made(4096, &rows(200_000));
    let mut kit = Kit::closed();
    kit.step.store(1_000_000, Relaxed);
    kit.call(3, &[(file.len() as u32).to_le_bytes(), (file.len() as u32 * 2).to_le_bytes()].concat()).unwrap();
    for piece in file.chunks(1_048_576) {
        kit.call(4, piece).unwrap();
    }
    kit.call(5, &[]).unwrap();
    kit.call(6, &[]).unwrap();
    assert_eq!(kind(kit.ask("select count(*) from a, a as b", &[])), TOO_LONG, "the same clock ends a plugin's");
    kit.call(6, &[]).unwrap(); // also after a statement that had a limit
    kit.change("update a set b = 'x' where id = 7", &[]).unwrap();
    assert_eq!(kit.look().unwrap().numbers.len(), 2);
}

#[test]
fn a_pattern_has_a_hundred_letters_at_most() {
    let mut kit = Kit::new();
    assert_eq!(kit.ask("select 'abc' like ?", &[V::T(&"%".repeat(100))]).unwrap(), [json!(1)]);
    assert_eq!(kind(kit.ask("select 'abc' like ?", &[V::T(&"%".repeat(101))])), REFUSED);
}

#[test]
fn an_answer_has_sixteen_megabytes_at_most() {
    let mut kit = Kit::new();
    let many = |rows: usize| format!("with recursive m(x) as (select 1 union all select x + 1 from m limit {rows}) select hex(zeroblob(50000)) from m");
    assert_eq!(kit.ask(&many(150), &[]).unwrap().len(), 150);
    assert_eq!(kind(kit.ask(&many(170), &[])), TOO_MUCH);
    assert_eq!(kit.one("select 1"), json!(1));
    kit.begin().unwrap();
    kit.run("create table a(b)").unwrap();
    assert_eq!(kind(kit.ask(&many(170), &[])), TOO_MUCH);
    kit.roll_back().unwrap();
    assert_eq!(kit.one("select count(*) from sqlite_schema"), json!(0));
}

#[test]
fn a_full_database_takes_no_more_until_something_goes() {
    const MOST: usize = 200_000;
    let mut kit = Kit::open(&[], MOST).unwrap();
    kit.run("create table a(id integer primary key, b text)").unwrap();
    let insert = "insert into a(b) select hex(zeroblob(1000))";
    let mut many = 0;
    let said = loop {
        match kit.change(insert, &[]) {
            Ok(_) => many += 1,
            Err((kind, _)) => break kind,
        }
        assert!(many < 1000);
    };
    assert_eq!(said, FULL);
    assert!(kit.size().0 <= MOST && kit.size().0 > MOST - 8192);
    assert_eq!(kit.one("select count(*) from a"), json!(many));
    kit.begin().unwrap();
    kit.change("delete from a where id = 1", &[]).unwrap();
    assert_eq!(kind(kit.run(&format!("{insert}; {insert}; {insert}; {insert}"))), FULL);
    kit.roll_back().unwrap();
    assert_eq!(kit.one("select count(*) from a"), json!(many), "the whole was taken back, the deletion too");
    kit.change("delete from a where id <= 10", &[]).unwrap();
    kit.change(insert, &[]).unwrap();
    // More room
    kit.may_become(MOST * 2);
    for _ in 0..50 {
        kit.change(insert, &[]).unwrap();
    }
}

#[test]
fn a_file_above_its_limit_opens_and_does_not_grow() {
    let file = made(4096, &rows(2000));
    let mut kit = Kit::open(&file, 8192).unwrap();
    assert_eq!(kit.one("select count(*) from a"), json!(2000));
    assert_eq!(kind(kit.run("create table more as select * from a")), FULL);
    assert_eq!(kit.size().0, file.len());
}

#[test]
fn what_is_no_whole_database_is_not_opened() {
    let file = made(4096, &rows(500));
    let opened = |file: &[u8]| Kit::open(file, common::ROOM).map(|_| ());
    opened(&file).unwrap();
    assert_eq!(kind(opened(&[b'x'; 8192])), DAMAGED);
    assert_eq!(kind(opened(b"short")), DAMAGED);
    assert_eq!(kind(opened(&file[..file.len() - 100])), REFUSED, "no whole pages");
    let mut wrong = file.clone();
    wrong[4096 * 3..4096 * 4].fill(0xAB);
    assert_eq!(kind(opened(&wrong)), DAMAGED);
    assert_eq!(kind(opened(&file[..file.len() - 4096])), DAMAGED, "a page is missing");
}

/// rusqlite ends the program at such a name. No statement of a plugin's can make one, since a statement is valid text, but a file from elsewhere can have one.
#[test]
fn a_name_that_is_no_valid_text_is_not_opened() {
    let broken = |sql: &str| {
        let mut file = made(4096, sql);
        let at = file.windows(4).position(|four| four == b"NAME").unwrap();
        file[at] = 0xC3;
        Kit::open(&file, common::ROOM).map(|_| ())
    };
    for sql in [
        "create table a(\"NAME\")",
        "create table \"NAME\"(b)",
        "create table a(b); create view v as select b as \"NAME\" from a",
        "create table a(b); create index \"NAME\" on a(b)",
        "create table a(b default 'NAME')",
        "create table a(b); create trigger t after insert on a begin select 'NAME'; end",
    ] {
        assert_eq!(kind(broken(sql)), DAMAGED, "{sql}");
    }
    broken("create table a(b); insert into a values ('NAME')").unwrap(); // such a text in a row is found and mended
}

#[test]
fn calls_out_of_their_order_are_refused() {
    let mut kit = Kit::closed();
    for what in [4, 5, 6, 10, 11, 12, 14, 16, 17, 18] {
        assert_eq!(kind(kit.call(what, &[])), OVER, "call {what}");
    }
    assert_eq!(kind(kit.ask("select 1", &[])), OVER);
    assert_eq!(kind(kit.call(99, &[])), REFUSED);
    assert_eq!(kind(kit.call(3, &[1, 2, 3])), REFUSED);
    for broken in [&[][..], &[200, 0, 0, 0, b'x'], &[1, 0, 0, 0, b'x', 9, 0, 0, 0]] {
        assert_eq!(kind(Kit::new().call(7, broken)), REFUSED);
    }
    // Fewer bytes than were said
    let file = made(4096, &rows(10));
    kit.call(3, &[(file.len() as u32 + 4096).to_le_bytes(), 1_000_000_u32.to_le_bytes()].concat()).unwrap();
    kit.call(4, &file).unwrap();
    assert_eq!(kind(kit.call(5, &[])), DAMAGED);
    assert_eq!(kind(kit.ask("select 1", &[])), OVER);
}

#[test]
fn the_store_of_0_4_0_opens() {
    let path = concat!(env!("CARGO_MANIFEST_DIR"), "/../../tests/from_0_4_0/folder/plugin-data/market_analyzer/scans.sqlite3");
    let file = std::fs::read(path).unwrap();
    let mut kit = Kit::open(&file, common::ROOM).unwrap();
    let mut db = Connection::open_in_memory().unwrap();
    db.deserialize_read_exact("main", &file[..], file.len(), true).unwrap();
    for table in kit.ask("select name from sqlite_schema where type = 'table' order by name", &[]).unwrap() {
        let sql = format!("select count(*) from \"{}\"", table.as_str().unwrap());
        assert_eq!(kit.one(&sql), json!(db.query_row(&sql, [], |row| row.get::<_, i64>(0)).unwrap()), "{table}");
    }
}
