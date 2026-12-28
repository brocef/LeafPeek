//! The source with every fault in it beside the right code, each behind its number. Follows `Rewritten` and `blamed` of `tools/rust_faults.py`.

use std::collections::{BTreeMap, BTreeSet};

use types::Json;

use super::source::{Place, Plan, Planted};
use super::tokens::part;

/// A part of the rewritten text that belongs to these faults.
struct Region {
    start: usize,
    end: usize,
    numbers: Vec<u32>,
}

/// The text of a file with every fault that is not in `dropped` planted, and where in it each stands.
pub struct Rewritten {
    pub text: String,
    regions: Vec<Region>,
}

struct Writer<'a> {
    own: &'a str,
    dropped: &'a BTreeMap<u32, String>,
    done: Rewritten,
}

impl Rewritten {
    pub fn new(file: &Planted, dropped: &BTreeMap<u32, String>) -> Self {
        let mut writer = Writer { own: &file.text, dropped, done: Self { text: String::new(), regions: Vec::new() } };
        writer.part(0, file.text.len(), &file.places.iter().collect::<Vec<_>>());
        writer.done
    }

    /// The faults that an error at this part of the text comes from: of the smallest place around it, or of all inside it.
    fn blamed(&self, start: usize, end: usize) -> BTreeSet<u32> {
        let around = self.regions.iter().filter(|one| one.start <= start && end <= one.end);
        if let Some(smallest) = around.min_by_key(|one| one.end - one.start) {
            return smallest.numbers.iter().copied().collect();
        }
        self.regions.iter().filter(|one| start <= one.start && one.end <= end).flat_map(|one| &one.numbers).copied().collect()
    }

    fn on_lines(&self, start: usize, end: usize) -> BTreeSet<u32> {
        let first = part(&self.text, 0, start).rfind('\n').map_or(0, |line| line + 1);
        let last = self.text.get(end..).and_then(|rest| rest.find('\n')).map_or(self.text.len(), |line| end + line);
        self.regions.iter().filter(|one| one.start < last && one.end > first).flat_map(|one| &one.numbers).copied().collect()
    }
}

impl Writer<'_> {
    fn add(&mut self, text: &str) {
        self.done.text.push_str(text);
    }

    fn mark(&mut self, start: usize, numbers: Vec<u32>) {
        self.done.regions.push(Region { start, end: self.done.text.len(), numbers });
    }

    fn part(&mut self, mut start: usize, end: usize, places: &[&Place]) {
        for place in places {
            self.add(part(self.own, start, place.start));
            self.place(place);
            start = place.end;
        }
        self.add(part(self.own, start, end));
    }

    fn place(&mut self, place: &Place) {
        let live: Vec<(u32, &str)> =
            place.numbers.iter().zip(&place.others).filter(|(number, _)| !self.dropped.contains_key(number)).map(|(number, (code, _))| (*number, code.as_str())).collect();
        let (begin, inner) = (self.done.text.len(), place.inner.iter().collect::<Vec<_>>());
        let Some((number, code)) = live.first().copied() else { return self.part(place.start, place.end, &inner) };
        match (place.kind, place.sign) {
            ("comparison", Some(sign)) => {
                self.add(&format!("(if crate::faults::on({number}) {{ "));
                self.compared(place, sign, code);
                self.add(" } else { ");
                self.compared(place, sign, part(self.own, sign.0, sign.1));
                self.add(" })");
            }
            ("condition", _) => {
                self.add(&if code == "&&" { format!("(crate::faults::on({number}) || (") } else { format!("(!crate::faults::on({number}) && (") });
                self.part(place.start, place.end, &inner);
                self.add("))");
            }
            _ => {
                live.iter().rev().for_each(|(number, _)| self.add(&format!("crate::faults::either({number}, ")));
                self.part(place.start, place.end, &inner);
                for (number, code) in &live {
                    self.add(", ");
                    let start = self.done.text.len();
                    self.add(code);
                    self.mark(start, vec![*number]);
                    self.add(")");
                }
            }
        }
        self.mark(begin, live.into_iter().map(|(number, _)| number).collect());
    }

    fn compared(&mut self, place: &Place, (start, end): (usize, usize), sign: &str) {
        self.part(place.start, start, &place.inner.iter().filter(|one| one.end <= start).collect::<Vec<_>>());
        self.add(sign);
        self.part(end, place.end, &place.inner.iter().filter(|one| one.start >= end).collect::<Vec<_>>());
    }
}

/// Every file as it is with these faults left out, by its name.
pub fn rewritten(plan: &Plan, dropped: &BTreeMap<u32, String>) -> BTreeMap<String, Rewritten> {
    plan.files.iter().map(|file| (file.name.clone(), Rewritten::new(file, dropped))).collect()
}

fn list<'a>(json: &'a Json, name: &str) -> &'a [Json] {
    json.get(name).and_then(Json::list).unwrap_or_default()
}

/// Where one of the compiler's errors is, the likeliest place first.
fn spans<'a>(error: &'a Json, found: &mut Vec<&'a Json>) {
    let is_primary = |span: &&Json| span.get("is_primary").and_then(Json::truth) == Some(true);
    let all = list(error, "spans");
    for span in all.iter().filter(is_primary).chain(all.iter().filter(|span| !is_primary(span))) {
        let mut span = Some(span);
        while let Some(one) = span {
            found.push(one);
            span = one.get("expansion").and_then(|expansion| expansion.get("span"));
        }
    }
    list(error, "children").iter().for_each(|child| spans(child, found));
}

/// The faults that one of the compiler's errors comes from.
pub fn blamed(error: &Json, texts: &BTreeMap<String, Rewritten>) -> BTreeSet<u32> {
    let mut all = Vec::new();
    spans(error, &mut all);
    let place = |span: &&Json| {
        let at = |name: &str| span.get(name).and_then(Json::whole).and_then(|at| usize::try_from(at).ok());
        Some((texts.get(&span.get("file_name")?.text()?.replace('\\', "/"))?, at("byte_start")?, at("byte_end")?))
    };
    let all: Vec<(&Rewritten, usize, usize)> = all.iter().filter_map(place).collect();
    let near = all.iter().map(|(text, start, end)| text.blamed(*start, *end));
    let beside = all.iter().map(|(text, start, end)| text.on_lines(*start, *end));
    near.chain(beside).find(|found| !found.is_empty()).unwrap_or_default()
}
