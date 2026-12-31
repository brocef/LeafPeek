//! Where the Market Analyzer answers otherwise than Python on purpose:
//!
//! - since 30 December 2026 a price for a shop's spot counts for no figure, and a value needs 3 shops that are left after the leaving out (docs/design.md, "Spot
//!   prices")
//! - since 31 December 2026 gloves that differ in Weapon Attack or Magic Attack are in different price groups (docs/design.md, "Price groups of equipment")
//!
//! `otherwise.jsonl` names each such difference: the lines of the book, the place in the answer, what Python has there and what Rust gives now. Only exactly these are
//! let through, and each must be there. All else in these cases is compared as everywhere. A difference of hundreds of thousands of letters stands there by its
//! checksum, with a word on what it is.
//!
//! When the rule itself changes, `--show` prints the differences that are new, and this list is changed by hand after a look at each.

use std::collections::BTreeMap;

use python::sha256;
use types::Json;

/// Before the checksum of a difference, in place of what both have.
const SUM: &str = "sha256 ";

const LIST: &str = include_str!("otherwise.jsonl");

/// The place of a difference, and what both have there, as `visits::differences` words it.
type Difference = (String, String);

/// What is to differ in one book.
pub struct Otherwise {
    /// By the number of the line in the book.
    lines: BTreeMap<usize, Vec<Difference>>,
    /// How many are let through in all, and in how many cases.
    told: String,
}

impl Otherwise {
    pub fn of(book: &str) -> Result<Self, String> {
        Self::read(LIST, book)
    }

    fn read(list: &str, book: &str) -> Result<Self, String> {
        let (mut lines, mut cases, mut many, mut is_here) = (BTreeMap::<usize, Vec<Difference>>::new(), 0, 0, false);
        for (number, text) in (1..).zip(list.lines()) {
            let wrong = |what: &str| format!("otherwise.jsonl, line {number}: {what}");
            let line = Json::parse(text).map_err(|why| wrong(&why))?;
            if let Some(of) = line.get("book").and_then(Json::text) {
                is_here = of == book;
                cases += usize::from(is_here);
                continue;
            }
            if !is_here {
                continue;
            }
            let part = |name: &str| line.get(name).ok_or_else(|| wrong(&format!("no {name}")));
            let at = part("at")?.text().ok_or_else(|| wrong("the place is no text"))?;
            let why = match line.get("sha256").and_then(Json::text) {
                Some(sum) => format!("{SUM}{sum}"),
                None => format!("Python {}, Rust {}", part("python")?.written(), part("rust")?.written()),
            };
            for step in part("lines")?.list().unwrap_or_default() {
                let step = step.whole().and_then(|step| usize::try_from(step).ok()).ok_or_else(|| wrong("a line that is no number"))?;
                lines.entry(step).or_default().push((at.to_owned(), why.clone()));
                many += 1;
            }
        }
        Ok(Self { lines, told: format!("{many} differences in {cases} cases are there on purpose, each as otherwise.jsonl has it") })
    }

    /// Takes the differences that this line of the book is to have out of those found, and adds a word for each that is not there.
    pub fn taken_out(&mut self, line: usize, found: &mut Vec<Difference>) {
        for wanted in self.lines.remove(&line).unwrap_or_default() {
            let is_wanted = |(at, why): &Difference| *at == wanted.0 && wanted.1.strip_prefix(SUM).map_or_else(|| *why == wanted.1, |sum| sha256::of(why.as_bytes()) == sum);
            match found.iter().position(is_wanted) {
                Some(place) => drop(found.remove(place)),
                None => found.push((wanted.0, format!("this was to differ, and does not so: {}", wanted.1))),
            }
        }
    }

    /// After the whole book: says how many were let through, or which line never came.
    pub fn told(&self) -> Result<(), String> {
        if let Some(line) = self.lines.keys().next() {
            return Err(format!("line {line} was to differ from Python, and was not compared"));
        }
        println!("{}", self.told);
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const TWO: &str = r#"{"book": "a", "case": "one", "why": "so"}
{"at": "x.price", "lines": [5, 6], "python": 4558.0, "rust": null}
{"book": "b", "case": "two", "why": "so"}
{"at": "x.price", "lines": [7], "python": 1, "rust": 2}"#;

    fn found(all: &[(&str, &str)]) -> Vec<Difference> {
        all.iter().map(|(at, why)| ((*at).to_owned(), (*why).to_owned())).collect()
    }

    #[test]
    fn only_what_the_list_has_is_let_through() -> Result<(), String> {
        const RIGHT: (&str, &str) = ("x.price", "Python 4558.0, Rust null");
        let left = |line: usize, all: &[(&str, &str)]| -> Result<usize, String> {
            let mut found = found(all);
            Otherwise::read(TWO, "a")?.taken_out(line, &mut found);
            Ok(found.len())
        };
        assert_eq!(left(5, &[RIGHT])?, 0);
        assert_eq!(left(5, &[RIGHT, ("y.price", "Python 4558.0, Rust null")])?, 1, "another place");
        assert_eq!(left(5, &[("x.price", "Python 4558.0, Rust 4500.0")])?, 2, "another value");
        assert_eq!(left(5, &[])?, 1, "nothing differs");
        assert_eq!(left(4, &[RIGHT])?, 1, "another line");
        assert_eq!(left(7, &[("x.price", "Python 1, Rust 2")])?, 1, "another book");
        Ok(())
    }

    #[test]
    fn a_long_difference_is_known_by_its_checksum() -> Result<(), String> {
        const WHY: &str = "Python [1], Rust [1, 2]";
        let list = format!("{{\"book\": \"a\"}}\n{{\"at\": \"x\", \"lines\": [5], \"what\": \"a list\", \"sha256\": \"{}\"}}", sha256::of(WHY.as_bytes()));
        let left = |all: &[(&str, &str)]| -> Result<usize, String> {
            let mut found = found(all);
            Otherwise::read(&list, "a")?.taken_out(5, &mut found);
            Ok(found.len())
        };
        assert_eq!(left(&[("x", WHY)])?, 0);
        assert_eq!(left(&[("y", WHY)])?, 2, "another place");
        assert_eq!(left(&[("x", "Python [1], Rust [1, 3]")])?, 2, "another value");
        Ok(())
    }

    #[test]
    fn each_line_of_the_list_must_come() -> Result<(), String> {
        let mut list = Otherwise::read(TWO, "a")?;
        list.taken_out(5, &mut found(&[("x.price", "Python 4558.0, Rust null")]));
        assert_eq!(list.told(), Err("line 6 was to differ from Python, and was not compared".to_owned()));
        list.taken_out(6, &mut Vec::new());
        list.told()
    }

    #[test]
    fn the_list_has_something_for_each_book() -> Result<(), String> {
        for book in ["market", "market-store", "market-visits"] {
            assert!(!Otherwise::of(book)?.lines.is_empty(), "{book}");
        }
        Ok(())
    }
}
