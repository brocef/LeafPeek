//! Calls the program as JavaScript does, and keeps a file as the reader does.
#![allow(dead_code)] // each file of tests uses a part of it

use std::sync::Arc;
use std::sync::atomic::{AtomicI64, Ordering::Relaxed};

use leafpeek_kit_store::{PART, Program, Store};
use rusqlite::Connection;
use serde_json::Value;

pub const REFUSED: u32 = 1;
pub const FULL: u32 = 2;
pub const TOO_LONG: u32 = 3;
pub const TOO_MUCH: u32 = 4;
pub const DAMAGED: u32 = 5;
pub const OVER: u32 = 6;

/// Room that no test fills.
pub const ROOM: usize = 100_000_000;

pub enum V<'a> {
    Null,
    N(f64),
    T(&'a str),
    /// Bytes that say they are a text.
    Broken(&'a [u8]),
}

pub type Said<T> = Result<T, (u32, String)>;

pub struct Kit {
    pub program: Program,
    /// Milliseconds by which the clock goes on each time that somebody looks at it.
    pub step: Arc<AtomicI64>,
}

fn four(number: usize) -> [u8; 4] {
    (number as u32).to_le_bytes()
}

pub fn number(bytes: &[u8], at: usize) -> usize {
    u32::from_le_bytes(bytes[at * 4..at * 4 + 4].try_into().unwrap()) as usize
}

pub fn question(sql: &str, values: &[V<'_>]) -> Vec<u8> {
    let mut to = [&four(sql.len()), sql.as_bytes(), &four(values.len())].concat();
    for value in values {
        match value {
            V::Null => to.push(0),
            V::N(number) => to.extend([&[1], &number.to_le_bytes()[..]].concat()),
            V::T(text) => to.extend([&[2], &four(text.len())[..], text.as_bytes()].concat()),
            V::Broken(text) => to.extend([&[2], &four(text.len())[..], text].concat()),
        }
    }
    to
}

impl Kit {
    pub fn closed() -> Self {
        let (now, step) = (AtomicI64::new(0), Arc::new(AtomicI64::new(0)));
        let its = step.clone();
        Self { program: Program::new(Store::new(Arc::new(move || now.fetch_add(its.load(Relaxed), Relaxed)))), step }
    }

    /// Opens a file, or a new database when it is empty.
    pub fn open(file: &[u8], most: usize) -> Said<Self> {
        let mut kit = Self::closed();
        kit.call(3, &[four(file.len()), four(most)].concat())?;
        for piece in file.chunks(1_048_576) {
            kit.call(4, piece)?;
        }
        kit.call(5, &[])?;
        kit.call(6, &[])?;
        Ok(kit)
    }

    pub fn new() -> Self {
        Self::open(&[], ROOM).unwrap()
    }

    pub fn call(&mut self, what: u32, given: &[u8]) -> Said<Vec<u8>> {
        self.program.called(what, given).map(<[u8]>::to_vec).map_err(|(kind, text)| (kind, text.to_owned()))
    }

    fn json(&mut self, what: u32, sql: &str, values: &[V<'_>]) -> Said<Value> {
        Ok(serde_json::from_slice(&self.call(what, &question(sql, values))?).unwrap())
    }

    /// The values of the answer, one behind the other.
    pub fn ask(&mut self, sql: &str, values: &[V<'_>]) -> Said<Vec<Value>> {
        Ok(self.json(7, sql, values)?["values"].as_array().unwrap().clone())
    }

    pub fn one(&mut self, sql: &str) -> Value {
        self.ask(sql, &[]).unwrap().remove(0)
    }

    pub fn change(&mut self, sql: &str, values: &[V<'_>]) -> Said<(u64, Option<i64>)> {
        let said = self.json(8, sql, values)?;
        Ok((said["changed"].as_u64().unwrap(), said["last"].as_i64()))
    }

    pub fn run(&mut self, sql: &str) -> Said<()> {
        self.call(9, sql.as_bytes()).map(|_| ())
    }

    pub fn begin(&mut self) -> Said<()> {
        self.call(10, &[]).map(|_| ())
    }

    pub fn commit(&mut self) -> Said<()> {
        self.call(11, &[]).map(|_| ())
    }

    pub fn roll_back(&mut self) -> Said<()> {
        self.call(12, &[]).map(|_| ())
    }

    pub fn may_become(&mut self, most: usize) {
        self.call(13, &four(most)).unwrap();
    }

    pub fn look(&mut self) -> Said<Look> {
        let said = self.call(14, &[])?;
        let count = number(&said, 1);
        assert_eq!(said.len(), 8 + count * 4);
        Ok(Look { size: number(&said, 0), numbers: (0..count).map(|at| number(&said, at + 2)).collect() })
    }

    pub fn bytes(&mut self, from: usize, many: usize) -> Said<Vec<u8>> {
        self.call(15, &[four(from), four(many)].concat())
    }

    /// The size, and whether a transaction is open.
    pub fn size(&mut self) -> (usize, bool) {
        let said = self.call(18, &[]).unwrap();
        (number(&said, 0), number(&said, 1) == 1)
    }

    pub fn whole(&mut self) -> Vec<u8> {
        self.program.whole_file().unwrap()
    }
}

#[derive(Debug, PartialEq, Eq)]
pub struct Look {
    pub size: usize,
    pub numbers: Vec<usize>,
}

/// The reader's file.
pub struct Reader(pub Vec<u8>);

impl Reader {
    /// One hand-over, as the kit makes it: the look, its bytes in pieces of 243 parts, and the reader's word. Gives the numbers of the parts.
    pub fn hand_over(&mut self, kit: &mut Kit, takes: bool) -> Vec<usize> {
        let Look { size, numbers } = kit.look().unwrap();
        let mut bytes = Vec::new();
        for from in (0..numbers.len()).step_by(243) {
            bytes.extend(kit.bytes(from, 243.min(numbers.len() - from)).unwrap());
        }
        if !takes {
            kit.call(17, &[]).unwrap();
            return numbers;
        }
        kit.call(16, &[]).unwrap();
        if !numbers.is_empty() {
            self.0.resize(size, 0);
        }
        let mut left = &bytes[..];
        for number in &numbers {
            let its = PART.min(size - number * PART);
            self.0[number * PART..number * PART + its].copy_from_slice(&left[..its]);
            left = &left[its..];
        }
        assert!(left.is_empty());
        numbers
    }
}

/// A file with pages of this size, made by SQLite alone.
pub fn made(page: usize, sql: &str) -> Vec<u8> {
    let mut db = Connection::open_in_memory().unwrap();
    db.execute_batch(&format!("pragma page_size = {page}; {sql}")).unwrap();
    db.serialize("main").unwrap().to_vec()
}

/// A table `a(id, b)` with so many rows of some 200 bytes.
pub fn rows(many: usize) -> String {
    format!(
        "create table a(id integer primary key, b text); with recursive m(x) as (select 1 union all select x + 1 from m limit {many}) insert into a(b) select hex(zeroblob(95)) || x from m;"
    )
}
