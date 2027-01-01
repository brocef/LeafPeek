//! Which parts of the file the reader does not have yet.
//!
//! SQLite's own table `sqlite_dbpage` has a row for each page. The reader takes parts of 4,096 bytes, whatever size the pages have. Of each part that the reader has, a checksum is kept here.
//!
//! **The checksums describe what the reader has,** and not what was last looked at. A look keeps the new ones aside. They count only once the reader has taken the parts (`taken`), and are dropped when it has not (`not_taken`). So a look that
//! fails, or parts that were refused, need no rule of their own: the next look finds them again.

use rusqlite::{Connection, OptionalExtension};

use crate::answers::Answer;
use crate::sums::sum;
use crate::trouble::{Answered, Kind, Trouble};

/// Bytes of one part, but for the last one of a file, which can be shorter.
pub const PART: usize = 4096;
/// Parts that are given out at once: 1,048,576 bytes.
const AT_ONCE: usize = 256;

#[derive(Debug, Default)]
pub struct Parts {
    /// Of each part that the reader has.
    sums: Vec<u64>,
    aside: Option<Aside>,
}

/// What a look has found, until it is known whether the reader takes it.
#[derive(Debug)]
struct Aside {
    /// Bytes of the whole file.
    size: usize,
    /// The number and the new checksum of each part that the reader does not have, in order.
    changed: Vec<(usize, u64)>,
}

/// Cuts pages of any size into parts.
struct Cutter {
    begun: [u8; PART],
    filled: usize,
    number: usize,
}

impl Cutter {
    const fn new() -> Self {
        Self { begun: [0; PART], filled: 0, number: 0 }
    }

    fn add(&mut self, mut bytes: &[u8], each: &mut impl FnMut(usize, u64) -> Answered<()>) -> Answered<()> {
        while !bytes.is_empty() {
            // A whole part is not copied
            if let Some((whole, rest)) = bytes.split_first_chunk::<PART>().filter(|_| self.filled == 0) {
                bytes = rest;
                self.tell(sum(whole), each)?;
                continue;
            }
            let room = self.begun.get_mut(self.filled..).unwrap_or_default();
            let many = room.len().min(bytes.len());
            let (now, rest) = bytes.split_at(many);
            room.iter_mut().zip(now).for_each(|(to, from)| *to = *from);
            bytes = rest;
            self.filled += many;
            if self.filled == PART {
                self.end(each)?;
            }
        }
        Ok(())
    }

    /// The last part, where it is shorter.
    fn end(&mut self, each: &mut impl FnMut(usize, u64) -> Answered<()>) -> Answered<()> {
        let begun = sum(self.begun.get(..self.filled).unwrap_or_default());
        if std::mem::take(&mut self.filled) == 0 { Ok(()) } else { self.tell(begun, each) }
    }

    fn tell(&mut self, sum: u64, each: &mut impl FnMut(usize, u64) -> Answered<()>) -> Answered<()> {
        self.number += 1;
        each(self.number - 1, sum)
    }
}

/// Adds one without ending the program when there is no memory.
fn push<T>(to: &mut Vec<T>, one: T) -> Answered<()> {
    to.try_reserve(1).map_err(|_| Trouble::no_memory())?;
    to.push(one);
    Ok(())
}

/// The file that comes in, page by page.
pub struct Filling {
    cutter: Cutter,
    parts: Parts,
}

impl Filling {
    pub const fn new() -> Self {
        Self { cutter: Cutter::new(), parts: Parts { sums: Vec::new(), aside: None } }
    }

    pub fn add(&mut self, bytes: &[u8]) -> Answered<()> {
        let sums = &mut self.parts.sums;
        self.cutter.add(bytes, &mut |_, sum| push(sums, sum))
    }

    /// All are in, and the database is open. SQLite counts its writes in the first page, so a few bytes of that one are others than in the file that came. They mean nothing for what is in the tables, so nothing counts as changed yet. The
    /// first change writes this page again, and brings it along.
    pub fn end(mut self, db: &Connection) -> Answered<Parts> {
        let sums = &mut self.parts.sums;
        self.cutter.end(&mut |_, sum| push(sums, sum))?;
        let page = page_size(db)?;
        let (mut cutter, mut first) = (Cutter::new(), None);
        let mut keep = |_, sum| {
            first = first.or(Some(sum));
            Ok(())
        };
        for number in 1..=PART.div_ceil(page) {
            with_page(db, number, |bytes| cutter.add(bytes, &mut keep))?;
        }
        cutter.end(&mut keep)?;
        if let (Some(kept), Some(now)) = (self.parts.sums.first_mut(), first) {
            *kept = now;
        }
        Ok(self.parts)
    }
}

/// Bytes of a page.
pub fn page_size(db: &Connection) -> Answered<usize> {
    Ok(db.prepare_cached("pragma page_size")?.query_row([], |row| row.get::<_, u32>(0))? as usize)
}

/// Bytes of the whole file.
pub fn size(db: &Connection) -> Answered<usize> {
    let pages = db.prepare_cached("pragma page_count")?.query_row([], |row| row.get::<_, u32>(0))?;
    Ok(pages as usize * page_size(db)?)
}

/// Shows the bytes of one page, where there is such a page.
fn with_page(db: &Connection, number: usize, show: impl FnOnce(&[u8]) -> Answered<()>) -> Answered<()> {
    let mut statement = db.prepare_cached("select data from sqlite_dbpage where pgno = ?")?;
    statement.query_row([number as i64], |row| Ok(row.get_ref(0)?.as_blob().map_err(Trouble::from).and_then(show))).optional()?.unwrap_or(Ok(()))
}

/// Shows the bytes of every page, in order.
fn with_all(db: &Connection, show: &mut dyn FnMut(&[u8]) -> Answered<()>) -> Answered<()> {
    let mut statement = db.prepare_cached("select data from sqlite_dbpage")?;
    let mut rows = statement.query([])?;
    while let Some(row) = rows.next()? {
        show(row.get_ref(0)?.as_blob()?)?;
    }
    Ok(())
}

impl Parts {
    /// Finds what the reader does not have, and answers with the size, how many parts, and their numbers. With none, nothing waits for `taken`.
    pub fn look(&mut self, db: &Connection, answer: &mut Answer) -> Answered<()> {
        // SQLite does not write a page whose content nobody needs any more, such as one that a deletion has emptied, but its cache goes on having it. So the look would see another content than `bytes` after it, and than the file has
        db.release_memory()?;
        let size = size(db)?;
        self.look_through(size, |show| with_all(db, show), answer)
    }

    fn look_through(&mut self, size: usize, pages: impl FnOnce(&mut dyn FnMut(&[u8]) -> Answered<()>) -> Answered<()>, answer: &mut Answer) -> Answered<()> {
        if self.aside.is_some() {
            return Err(Trouble::refused("The look before this one still waits for its answer."));
        }
        let (mut cutter, mut changed, sums) = (Cutter::new(), Vec::new(), &self.sums);
        let mut each = |number: usize, sum: u64| if sums.get(number) == Some(&sum) { Ok(()) } else { push(&mut changed, (number, sum)) };
        pages(&mut |bytes| cutter.add(bytes, &mut each))?;
        cutter.end(&mut each)?;
        let count = size.div_ceil(PART);
        if cutter.number != count {
            return Err(Trouble::new(Kind::Damaged, "SQLite did not show every page."));
        }
        // Asked for now, so that `taken` needs none
        self.sums.try_reserve(count.saturating_sub(self.sums.len())).map_err(|_| Trouble::no_memory())?;
        answer.add_number(size)?;
        answer.add_number(changed.len())?;
        for (number, _) in &changed {
            answer.add_number(*number)?;
        }
        if !changed.is_empty() {
            self.aside = Some(Aside { size, changed });
        }
        Ok(())
    }

    /// The bytes of `many` of the parts that the last look found, from the one at `from` on. They have to be what they were at the look.
    pub fn bytes(&self, db: &Connection, from: usize, many: usize, answer: &mut Answer) -> Answered<()> {
        const NONE: Trouble = Trouble::refused("The last look found no such parts.");
        let aside = self.aside.as_ref().ok_or(NONE)?;
        let wanted = from.checked_add(many).and_then(|to| aside.changed.get(from..to)).filter(|_| many <= AT_ONCE).ok_or(NONE)?;
        let page = page_size(db)?;
        for (number, its) in wanted {
            let (begin, before) = (number * PART, answer.bytes().len());
            let end = aside.size.min(begin + PART);
            for at in begin / page..end.div_ceil(page) {
                let (left, right) = (begin.saturating_sub(at * page), page.min(end.saturating_sub(at * page)));
                with_page(db, at + 1, |bytes| answer.add(bytes.get(left..right).unwrap_or_default()))?;
            }
            if answer.bytes().get(before..).map(sum) != Some(*its) {
                return Err(Trouble::refused("The database has changed since the look."));
            }
        }
        Ok(())
    }

    /// The reader has what the last look found. This needs no memory and cannot fail.
    pub fn taken(&mut self) {
        let Some(Aside { size, changed }) = self.aside.take() else { return };
        self.sums.truncate(size.div_ceil(PART));
        for (number, sum) in changed {
            match self.sums.get_mut(number) {
                Some(kept) => *kept = sum,
                None => self.sums.push(sum), // all new ones are among them, in order
            }
        }
    }

    /// The reader does not have it.
    pub fn not_taken(&mut self) {
        self.aside = None;
    }
}

#[cfg(test)]
mod tests {
    #![allow(clippy::unwrap_used)]

    use super::*;

    const PAGES: [[u8; PART]; 3] = [[1; PART], [2; PART], [3; PART]];

    fn look(parts: &mut Parts, pages: &[[u8; PART]], then: Answered<()>) -> Answered<Vec<u8>> {
        let mut answer = Answer::default();
        let all = |show: &mut dyn FnMut(&[u8]) -> Answered<()>| pages.iter().try_for_each(|page| show(page)).and(then);
        parts.look_through(pages.len() * PART, all, &mut answer)?;
        Ok(answer.bytes().iter().step_by(4).copied().collect())
    }

    /// The size is 12,288, whose lowest byte is 0. Then how many, and which.
    #[test]
    fn a_look_that_breaks_off_changes_nothing() {
        let mut parts = Parts::default();
        assert!(look(&mut parts, &PAGES, Err(Trouble::no_memory())).is_err());
        assert!(parts.sums.is_empty() && parts.aside.is_none());
        assert_eq!(look(&mut parts, &PAGES, Ok(())).unwrap(), [0, 3, 0, 1, 2]);
        parts.taken();
        let other = [PAGES[0], [7; PART], [8; PART]];
        assert!(look(&mut parts, &other, Err(Trouble::no_memory())).is_err());
        assert_eq!(look(&mut parts, &other, Ok(())).unwrap(), [0, 2, 1, 2]);
    }

    #[test]
    fn a_page_that_does_not_come_is_an_error() {
        let mut answer = Answer::default();
        let found = Parts::default().look_through(3 * PART, |show| show(&PAGES[0]), &mut answer);
        assert_eq!(found.unwrap_err().kind, Kind::Damaged);
    }

    #[test]
    fn one_look_at_a_time() {
        let mut parts = Parts::default();
        look(&mut parts, &PAGES, Ok(())).unwrap();
        assert!(look(&mut parts, &PAGES, Ok(())).is_err());
        parts.not_taken();
        assert_eq!(look(&mut parts, &PAGES, Ok(())).unwrap(), [0, 3, 0, 1, 2]);
    }
}
