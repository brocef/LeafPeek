//! Texts for a player who is not at the computer that LeafPeek runs on (docs/design.md, section 12.5; docs/displays.md, "What a player's logs hide").
//! Follows `leafpeek/host/hide.py`.
//!
//! `leafpeek host-process` runs on a server. What a player can see of it, the logs and the texts in the views, must not say where the operator keeps
//! things. `Hide` turns a text into what a player may see, in two steps:
//!
//! 1. The folders that it was given are written by name (`<folder>/logs/core.log`). This is the promise. They are looked for in the text, and in copies of
//!    it with its codes decoded, those of web addresses and of JSON (`Hide::readings`). Not found: a folder right after a letter, or in any other code; the
//!    rest is in docs/displays.md.
//! 2. In LeafPeek's own lines, any other absolute path keeps only its last part (`…/prog`). This is a second net: a path with a space and no quotes round
//!    it, or right after a letter, cannot be told from ordinary words.
//!
//! A player's words can be quoted in a line. So only the start of a long text is read (`Hide::start`), and the time stays in proportion to what is read:
//! every search here ends within a fixed number of letters, or the reading goes on after what was searched.
//!
//! The patterns stand here word for word as in Python (`python::pattern`), so that they can be compared letter by letter.

mod patterns;
mod written;

use std::borrow::Cow;
use std::collections::BTreeSet;
use std::ops::Range;

use python::case_folded;
use python::pattern::{Match, Pattern, Unknown};

use patterns::{Patterns, known_folders};
use written::{letters_of_address, letters_of_json, longest};

/// Letters that are read of a text for a view, unless its caller says otherwise.
pub const LONGEST: usize = 2000;
/// Stands after a text of which only the start is left.
pub const CUT: &str = " … (cut)";
/// Python may be installed here, and so is much else: not called Python's.
const SHARED: [&[&str]; 2] = [&["usr"], &["usr", "local"]];
/// The name for the folder of Python's own files, and for a person's home.
const PYTHON: &str = "<python>";
const HOME: &str = "~";
/// Signs that divide an address: in a name they would be in code.
const DIVIDE: [char; 5] = ['&', '+', '#', ';', '='];

/// The letters of a text. Places in it are counted in letters, as in Python.
type Letters = [char];

/// A folder with the name that is written in its place. On Linux a folder's name can be bytes that are no text. Python finds such a folder in a text by its
/// bytes, and here it cannot be given: who starts LeafPeek has to refuse a folder like that, and not hand in a name with other letters in its place, since
/// the true one would then stay in what a player is shown.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Named {
    pub folder: String,
    pub name: String,
}

/// What `Hide::for_host` needs to know of the computer. In Python it asks for these itself.
#[derive(Debug, Clone, Default)]
pub struct Computer {
    /// Where LeafPeek itself lies.
    pub package: String,
    /// The folders and files of the program that runs it.
    pub program: Vec<String>,
    /// None when it cannot be told.
    pub home: Option<String>,
}

/// Turns a text into what a player may see of it.
pub struct Hide {
    given: Vec<Named>,
    patterns: Patterns,
    /// All folders as one pattern, whose groups after the first are the folders in the order of `names`; None when there are none.
    known: Option<Pattern>,
    names: Vec<String>,
    /// Letters that a known folder may take in a text, in the longest of its forms.
    longest: usize,
    /// The folders that hold a known one, by their parts: their last part is a name too.
    above: BTreeSet<Vec<String>>,
}

/// A known folder: its parts, the place itself, and its name.
struct Folder {
    parts: Vec<String>,
    place: String,
    name: String,
}

/// A folder that was found in a text.
type Hidden = (usize, std::cmp::Reverse<usize>, String);

impl Hide {
    /// Of two names for one folder, the first counts. The one named `~` is the home folder: every other is also looked for as it is written from there. A
    /// folder that is a whole disk is left out. `resolve` gives a folder with its links followed, or None where that fails; it is asked only for places of
    /// this kind of system.
    ///
    /// The error says that a pattern has something that the matcher does not know. That would be a mistake in this file: no text of a folder can lead to it.
    pub fn new(folders: &[Named], resolve: &dyn Fn(&str) -> Option<String>) -> Result<Self, Unknown> {
        let mut known: Vec<Folder> = Vec::new();
        let add = |known: &mut Vec<Folder>, parts: Vec<String>, place: &str, name: &str| {
            if !known.iter().any(|one| one.parts == parts) {
                known.push(Folder { parts, place: place.to_string(), name: name.to_string() });
            }
        };
        for Named { folder, name } in folders {
            for place in places(folder, resolve) {
                let parts = parts(&place);
                let whole_disk = parts.len() == 1 && is_windows(&place);
                let shared = name == PYTHON && SHARED.iter().any(|shared| parts == *shared);
                if !parts.is_empty() && !whole_disk && !shared {
                    add(&mut known, parts, &place, name);
                }
            }
        }
        for at in 0..known.len() {
            // The operator's home, also when the computer says another.
            if let Some((home, place)) = known.get(at).and_then(|one| Some((person(&one.parts)?.to_vec(), one.place.clone()))) {
                add(&mut known, home, &place, HOME);
            }
        }
        let homes: Vec<Vec<String>> = known.iter().filter(|one| one.name == HOME).map(|one| one.parts.clone()).collect();
        // The longest first. Those of one length stay in their order.
        let length = |folder: &Folder| (folder.parts.len(), folder.parts.iter().map(|part| python::count(part)).sum::<usize>());
        known.sort_by_key(|folder| std::cmp::Reverse(length(folder)));
        let mut above = BTreeSet::new();
        let folded = |parts: &[String]| parts.iter().map(|part| case_folded(part)).collect::<Vec<_>>();
        for Folder { parts, .. } in &known {
            above.extend((1..parts.len()).filter_map(|count| parts.get(..count)).map(folded));
            for rest in homes.iter().filter_map(|home| within(parts, home)) {
                above.extend((1..rest.len()).filter_map(|count| rest.get(..count)).map(|some| [vec![HOME.to_string()], folded(some)].concat()));
            }
        }
        let patterns = Patterns::new()?;
        let pattern = known_folders(&known, &homes, &patterns)?;
        let longest = known.iter().map(|folder| longest(&folder.parts)).max().unwrap_or(0);
        Ok(Self { given: folders.to_vec(), patterns, known: pattern, names: known.into_iter().map(|folder| folder.name).collect(), longest, above })
    }

    /// For the host whose files are in `folder`, with the operator's folders of plugins.
    pub fn for_host(folder: &str, plugins: &[String], computer: &Computer, resolve: &dyn Fn(&str) -> Option<String>) -> Result<Self, Unknown> {
        let named = |folder: &str, name: &str| Named { folder: folder.to_string(), name: name.to_string() };
        let mut folders = vec![named(folder, "<folder>")];
        folders.extend((1..).zip(plugins).map(|(number, place)| named(place, &if number == 1 { "<plugins>".to_string() } else { format!("<plugins {number}>") })));
        folders.push(named(&computer.package, "leafpeek"));
        let mut program: Vec<&String> = Vec::new();
        for place in &computer.program {
            if !place.is_empty() && !program.contains(&place) {
                program.push(place);
            }
        }
        folders.extend(program.into_iter().map(|place| named(place, PYTHON)));
        folders.extend(computer.home.as_ref().map(|home| named(home, HOME)));
        Self::new(&folders, resolve)
    }

    /// Which folder each name stands for, for the operator.
    pub fn legend(&self) -> String {
        let names: Vec<String> = self.given.iter().map(|Named { folder, name }| format!("{name} is {folder}")).collect();
        format!("in the player's logs, {}", names.join(", "))
    }

    /// Every search pattern under Python's name for it, for the comparison with Python.
    pub fn patterns(&self) -> Vec<(String, &Pattern)> {
        let mut found = self.patterns.by_name();
        found.extend(self.known.iter().map(|known| ("known".to_string(), known)));
        found
    }

    /// Letters that a known folder may take in a text, in the longest of its forms.
    pub fn longest(&self) -> usize {
        self.longest
    }

    /// The text, or the start of a long one with a mark that says so. `theirs`: a plugin wrote it, so only step 1 is done.
    pub fn hide(&self, text: &str, theirs: bool, longest: usize) -> String {
        let (text, cut) = self.start(text, theirs, longest, false);
        if cut { text + CUT } else { text }
    }

    /// What is left of the first `longest` letters, and whether there were more. `cut`: the text itself is the start of a longer one.
    ///
    /// Names are shorter than folders, so what stood at the end can come into view, where a folder may be cut in half. So a little more is read, enough to
    /// see a folder that begins before the end whole, and one that goes past the end is left out.
    pub fn start(&self, text: &str, theirs: bool, longest: usize, cut: bool) -> (String, bool) {
        // One letter more than can be read says whether there are more.
        let mut letters: Vec<char> = text.chars().take(longest.saturating_add(self.longest).saturating_add(1)).collect();
        let (mut end, mut cut) = (letters.len(), cut);
        if end > longest.saturating_add(self.longest) {
            letters.truncate(longest + self.longest);
            (end, cut) = (longest, true);
        } else if cut {
            end = end.saturating_sub(self.longest);
        }
        let mut found = self.by_name(&letters, end);
        if !theirs {
            found = self.shortened(&self.patterns.opencv.replace(&found, |_| "OpenCV".chars().collect()));
        }
        (found.into_iter().collect(), cut)
    }

    /// Step 1, for the text up to `end`.
    fn by_name(&self, text: &Letters, mut end: usize) -> Vec<char> {
        let Some(known) = self.known.as_ref().filter(|_| text.iter().any(|letter| matches!(letter, '/' | '\\' | '%' | '~'))) else {
            return slice(text, 0..end).to_vec();
        };
        let mut hidden = self.found(known, text);
        hidden.sort(); // of those that start together, the longest first
        let (mut done, mut at): (Vec<char>, usize) = (Vec::new(), 0);
        for (start, std::cmp::Reverse(stop), name) in hidden {
            if start < at {
                at = at.max(stop); // it overlaps the last one: what is left of it goes too
                continue;
            }
            if stop > end {
                end = end.min(start);
                break;
            }
            done.extend_from_slice(slice(text, at..start));
            done.extend(name.chars());
            at = stop;
        }
        done.extend_from_slice(slice(text, at..end));
        self.patterns.named.replace(&done, |found| self.without_version(slice(&done, found.start()..found.end())))
    }

    /// Each known folder in the text, or in a copy: where it starts and stops, and its name.
    fn found(&self, known: &Pattern, text: &Letters) -> Vec<Hidden> {
        let mut hidden = Vec::new();
        for Reading { copy, places, divided } in self.readings(text) {
            for found in known.all(&copy) {
                let (mut start, mut stop) = (found.named("sign").map_or(found.start(), |sign| sign.end), found.end());
                if let Some(places) = &places {
                    let place = |at: usize| places.get(at).copied().unwrap_or(text.len());
                    let plain = place(stop) - place(start) == stop - start;
                    (start, stop) = (place(start), place(stop));
                    // `/data/17+1`: in plain letters, the sign can be a part of the name.
                    if divided && plain && self.patterns.after.match_at(text, stop).is_none() {
                        continue;
                    }
                }
                // The first group is the sign before the folder.
                if let Some(name) = self.names.iter().enumerate().find(|&(number, _)| found.group(number + 2).is_some()).map(|(_, name)| name) {
                    hidden.push((start, std::cmp::Reverse(stop), name.clone()));
                }
            }
        }
        hidden
    }

    /// The text; a copy with the codes of an address decoded, and the same with the signs that divide an address as spaces; and one with the codes of JSON
    /// and Python decoded too. A sign beside a folder is seen there as what it is, so no pattern has to know its codes.
    fn readings<'a>(&self, text: &'a Letters) -> Vec<Reading<'a>> {
        let address = |text: &Letters| decoded(text, &self.patterns.in_address, &|found| letters_of_address(slice(text, found.start()..found.end())));
        let mut readings = vec![Reading { copy: Cow::Borrowed(text), places: None, divided: false }];
        let mut inner = None;
        if self.patterns.in_address.search(text, 0).is_some() {
            let (copy, places) = address(text);
            let divided: Vec<char> = text.iter().map(|&letter| if DIVIDE.contains(&letter) { ' ' } else { letter }).collect();
            readings.push(Reading { copy: Cow::Owned(copy.clone()), places: Some(places.clone()), divided: false });
            if divided != text {
                let (copy, places) = address(&divided);
                readings.push(Reading { copy: Cow::Owned(copy), places: Some(places), divided: true });
            }
            inner = Some((copy, places));
        }
        let from: &Letters = inner.as_ref().map_or(text, |(copy, _)| copy);
        if self.patterns.in_json.search(from, 0).is_some() {
            let (copy, inside) = decoded(from, &self.patterns.in_json, &|found| letters_of_json(from, found));
            let places = match &inner {
                Some((_, places)) => inside.into_iter().map(|place| places.get(place).copied().unwrap_or(text.len())).collect(),
                None => inside,
            };
            readings.push(Reading { copy: Cow::Owned(copy), places: Some(places), divided: false });
        }
        readings
    }

    /// Step 2, in one reading from left to right.
    fn shortened(&self, text: &Letters) -> Vec<char> {
        let (mut done, mut at) = (Vec::new(), 0);
        while let Some(found) = self.patterns.next.search(text, at) {
            let kept = found.named("kept");
            let start = kept.clone().or_else(|| found.named("path")).map_or(found.start(), |place| place.start);
            done.extend(self.without_version(slice(text, at..start)));
            if let Some(kept) = kept {
                at = found.end();
                done.extend_from_slice(slice(text, kept));
            } else {
                at = self.end(text, start, at);
                done.extend(self.without_version(&self.last(slice(text, start..at))));
            }
        }
        done.extend(self.without_version(slice(text, at..text.len())));
        done
    }

    /// Where the path that starts at `start` ends. With a quote before it (since `after`, where the last path ended, and with no space between:
    /// '--config=/opt/x'), it ends at the next one that closes it, or with the line. A quote before a space says nothing: an apostrophe is one too.
    fn end(&self, text: &Letters, start: usize, after: usize) -> usize {
        let before = slice(text, after..start);
        let opened = self.patterns.opened.search(before, 0).and_then(|found| before.get(found.group(1)?.start));
        match opened.and_then(|quote| self.patterns.closed.iter().find(|(opening, _)| opening == quote)) {
            Some((_, closed)) => closed.search(text, start).map_or(text.len(), |found| found.start()),
            None => self.patterns.bare.match_at(text, start).map_or(start, |found| found.end()),
        }
    }

    /// `…/` and the last part, with whatever follows it (`:98:`). One part alone (`/10`) stays. Only `…` for a folder that holds a known one, and for a
    /// person's own folder.
    fn last(&self, path: &Letters) -> Vec<char> {
        let whole: String = path.iter().collect();
        let parts: Vec<&str> = whole.split(['\\', '/']).filter(|part| !part.is_empty()).collect();
        let Some((name, before)) = parts.split_last().filter(|(_, before)| !before.is_empty()) else { return path.to_vec() };
        let last = name.trim_end_matches(['.', ',', ':', ';']);
        let key: Vec<String> = before.iter().chain([&last]).map(|part| case_folded(part)).collect();
        if self.above.contains(&key) || person(&key).is_some_and(|its| its.len() == key.len()) {
            return format!("…{}", name.strip_prefix(last).unwrap_or_default()).chars().collect();
        }
        format!("…/{name}").chars().collect()
    }

    /// Without Python's version, and the system's name that stands after it in the name of a compiled file.
    fn without_version(&self, text: &Letters) -> Vec<char> {
        self.patterns.python.replace(text, |found| [1, 2].into_iter().filter_map(|group| found.group(group)).flat_map(|place| slice(text, place).to_vec()).collect())
    }
}

/// The text or a copy of it.
struct Reading<'a> {
    copy: Cow<'a, Letters>,
    /// With a copy, the place in the text of each of its letters, and the text's end after them.
    places: Option<Vec<usize>>,
    /// Whether the signs that divide an address were taken for spaces.
    divided: bool,
}

/// As `text[start:end]`: nothing where it ends before it begins.
fn slice(text: &Letters, place: Range<usize>) -> &Letters {
    let end = place.end.min(text.len());
    text.get(place.start.min(end)..end).unwrap_or(&[])
}

/// A letter that a code stands for, and how much of the text the code took.
type Decoded = (char, usize);

/// A copy with those codes decoded, and where in the text each of its letters begins, with the text's end after them.
fn decoded(text: &Letters, codes: &Pattern, letters: &dyn Fn(&Match) -> Vec<Decoded>) -> (Vec<char>, Vec<usize>) {
    let (mut copy, mut places, mut at): (Vec<char>, Vec<usize>, usize) = (Vec::new(), Vec::new(), 0);
    for found in codes.all(text) {
        copy.extend_from_slice(slice(text, at..found.start()));
        places.extend(at..found.start());
        at = found.start();
        for (letter, length) in letters(&found) {
            copy.push(letter);
            places.push(at);
            at += length;
        }
    }
    copy.extend_from_slice(slice(text, at..text.len()));
    places.extend(at..=text.len());
    (copy, places)
}

/// `/` divides every path; `\` only a Windows one, since it can be a letter of a name elsewhere.
fn parts(path: &str) -> Vec<String> {
    let windows = is_windows(path);
    path.split(|letter| letter == '/' || windows && letter == '\\').filter(|part| !part.is_empty()).map(str::to_string).collect()
}

fn is_windows(path: &str) -> bool {
    let mut letters = path.chars();
    path.starts_with("\\\\") || letters.next().is_some_and(|first| first.is_ascii_alphabetic()) && letters.next() == Some(':')
}

/// The person's own folder that this one is in: `/Users/x`, `/home/x`, `C:\Users\x`.
fn person(parts: &[String]) -> Option<&[String]> {
    let disk = usize::from(parts.first()?.ends_with(':'));
    let holds_people = matches!(case_folded(parts.get(disk)?).as_str(), "users" | "home");
    parts.get(..disk + 2).filter(|_| holds_people)
}

/// The parts of a folder after those of the home that it is in, when it is not that home itself.
fn within<'a>(parts: &'a [String], home: &[String]) -> Option<&'a [String]> {
    parts.strip_prefix(home).filter(|rest| !rest.is_empty())
}

/// The folder as given and with its links resolved, both also without the `/private` that a Mac puts before some.
fn places(folder: &str, resolve: &dyn Fn(&str) -> Option<String>) -> Vec<String> {
    let mut found = vec![folder.to_string()];
    if cfg!(windows) || !is_windows(folder) {
        found.extend(resolve(folder));
    }
    let plain: Vec<String> = found.iter().filter(|place| place.starts_with("/private/")).filter_map(|place| Some(place.strip_prefix("/private")?.to_string())).collect();
    for place in std::mem::take(&mut found).into_iter().chain(plain) {
        if !found.contains(&place) {
            found.push(place);
        }
    }
    found
}

#[cfg(test)]
mod tests {
    use super::*;

    /// The book cannot ask for this, since it is the same for every system.
    #[test]
    fn the_links_of_a_folder_on_a_disk_are_followed_only_on_windows() {
        let real = |folder: &str| Some(format!("{folder} in truth"));
        let there: &[&str] = if cfg!(windows) { &["C:\\lp", "C:\\lp in truth"] } else { &["C:\\lp"] };
        assert_eq!(places("C:\\lp", &real), there);
        assert_eq!(places("/srv/lp", &real), ["/srv/lp", "/srv/lp in truth"]);
    }
}
