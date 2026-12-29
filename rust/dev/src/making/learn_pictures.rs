//! `leafpeek-dev learn-pictures`: adds the pictures of items to `leafpeek/tables/pictures.json`, from the names beside them in recorded NPC shops. It is needed
//! when a patch of the game brings new items. Follows `tools/learn_pictures.py`.
//!
//! It prints what it added, and the pictures in the inventory that are still unknown, which have to be named by eye (docs/items.md). It also keeps the picture of
//! every item in the table in `leafpeek/tables/item-pictures`, named by its fingerprint, for reading browser pictures, whose colours are near the game's but not
//! exact. A picture with the mouse pointer's hand over it is not kept: the hand can lie over the item's corner and leave its fingerprint the same.

use std::cell::Cell;
use std::collections::{BTreeMap, BTreeSet, HashMap};
use std::path::Path;

use commands::arguments::Given;
use commands::around::Around;
use files::Disk;
use picture::{Area, LetterSet, Pixels, View, any};
use reader::inventory::{self, InventoryWindow};
use reader::panels::{Context, Fault, Panel, PanelPlace};
use reader::pointer;
use reader::shop::{ShopWindow, rows_with_slots};
use reader::slots;
use reader::tables::item_pictures::{Fingerprint, SIZE};
use reader::tables::items::scroll_picture;
use reader::tables::straight;
use types::Json;

use super::game_frames::{at_normal_size, files, name};
use super::repository::Repository;
use super::{Done, sources};

/// Pictures in which a fingerprint must be seen, since the mouse may cover it in one.
const OFTEN: usize = 3;
/// The height and the width of the shop's window and of the inventory's, as far as the slots go.
const SHOP: (usize, usize) = (376, 461);
const INVENTORY: (usize, usize) = (276, 184);

/// Whether a shop row's name, whole or shortened, is this known one. One of them can have a curly apostrophe and the other a straight one: the known names are
/// partly typed by hand. Follows `one_item`.
fn one_item(shown: &str, known: &str) -> bool {
    let (shown, known) = (straight(shown), straight(known));
    shown == known || shown.strip_suffix("...").is_some_and(|start| known.starts_with(start))
}

/// How often each fingerprint was seen with a name, in the order in which they were seen first.
#[derive(Default)]
struct Prints(Vec<(Fingerprint, usize)>);

impl Prints {
    fn count(&mut self, print: Fingerprint) {
        match self.0.iter_mut().find(|(one, _)| *one == print) {
            Some((_, times)) => *times += 1,
            None => self.0.push((print, 1)),
        }
    }

    /// The one seen most often, of equal ones the first.
    fn most(&self) -> Option<(Fingerprint, usize)> {
        self.0.iter().copied().reduce(|best, one| if one.1 > best.1 { one } else { best })
    }
}

/// Where a picture of the inventory that nothing names was seen first, and how often it was seen at all.
struct Unknown {
    print: Fingerprint,
    first: String,
    times: usize,
}

/// What all the recordings showed.
#[derive(Default)]
struct Seen {
    named: BTreeMap<String, Prints>,
    unknown: Vec<Unknown>,
    unknown_at: HashMap<Fingerprint, usize>,
    /// The first picture of each fingerprint without the pointer's hand over it, in the order in which they were seen.
    pictures: Vec<(Fingerprint, Pixels)>,
    kept: HashMap<Fingerprint, usize>,
    /// The fingerprints seen with the hand over the picture.
    under_hand: BTreeSet<Fingerprint>,
}

impl Seen {
    fn picture(&self, print: Fingerprint) -> Option<&Pixels> {
        self.pictures.get(*self.kept.get(&print)?).map(|(_, picture)| picture)
    }

    /// `hand`: where the pointer's hand is over this picture, or None when it is not in the window.
    fn keep(&mut self, print: Fingerprint, picture: View, hand: Option<View<1>>) {
        if hand.is_some_and(any) {
            self.under_hand.insert(print);
        } else if !self.kept.contains_key(&print) {
            self.kept.insert(print, self.pictures.len());
            self.pictures.push((print, picture.copied()));
        }
    }

    fn not_named(&mut self, print: Fingerprint, place: impl FnOnce() -> String) {
        let at = *self.unknown_at.entry(print).or_insert(self.unknown.len());
        match self.unknown.get_mut(at) {
            Some(unknown) => unknown.times += 1,
            None => self.unknown.push(Unknown { print, first: place(), times: 1 }),
        }
    }

    /// Looks at one picture, whose interface has its normal size. `at`: the recording and the picture's file.
    fn look(&mut self, pixels: &Pixels, at: &str) -> Result<(), Fault> {
        let context = Context {
            browser: false,
            letters: LetterSet::Crossover,
            whole: pixels.view(),
            start: None,
            kept: None,
            pointer: &Cell::new(None),
            refused: &Cell::new(None),
            shop: &Cell::default(),
        };
        if let Ok(place) = ShopWindow.locate(&context) {
            self.look_at_shop(pixels.view().cut(part(pixels, place, SHOP)), &context)?;
        }
        if let Ok(place) = InventoryWindow.locate(&context) {
            self.look_at_inventory(part(pixels, place, INVENTORY), &context, at)?;
        }
        Ok(())
    }

    fn look_at_shop(&mut self, window: View, context: &Context) -> Result<(), Fault> {
        let over = pointer::hand_over_alone(window, context)?;
        for own in [false, true] {
            // Without the hand, as Python's tool reads the rows: it matters to a count alone
            for (item, area, slot) in rows_with_slots(window, own, None, context)? {
                let Some(item) = item else { continue };
                let print = Fingerprint::of_slot(slot);
                self.named.entry(item.name).or_default().count(print);
                self.keep(print, slot, over.as_ref().map(|over| over.view().cut(area)));
            }
        }
        Ok(())
    }

    fn look_at_inventory(&mut self, area: Area, context: &Context, at: &str) -> Result<(), Fault> {
        let window = context.whole.cut(area);
        let row = Area { top: inventory::TAB_ROW, left: 0, height: 1, width: window.width() };
        let Some(tab) = inventory::tab(window.cut(row), false) else { return Ok(()) };
        let over = pointer::hand_dragging_alone(context.whole, area, pointer::BESIDE, 0, context)?;
        for number in 0..inventory::COLUMNS * inventory::ROWS {
            let (row, column) = (number / inventory::COLUMNS, number % inventory::COLUMNS);
            let (left, top) = (inventory::FIRST.0 + column * inventory::PITCH.0, inventory::FIRST.1 + row * inventory::PITCH.1);
            let place = Area { top, left, height: SIZE, width: SIZE };
            let slot = window.cut(place);
            if (slot.height(), slot.width()) != (SIZE, SIZE) || slots::is_empty(slot, false) {
                continue;
            }
            let print = Fingerprint::of_slot(slot);
            self.not_named(print, || format!("{at} {tab} {number}"));
            self.keep(print, slot, over.as_ref().map(|over| over.view().cut(place)));
        }
        Ok(())
    }
}

/// The part of a picture from this place on, as far as the picture goes. A place outside the picture counts from the other end, as in Python's slices.
fn part(pixels: &Pixels, place: PanelPlace, (height, width): (usize, usize)) -> Area {
    let along = |start: i64, size: usize, length: usize| {
        let length = length as i64;
        let inside = |at: i64| if at < 0 { (at + length).max(0) } else { at.min(length) };
        let (first, end) = (inside(start), inside(start + size as i64));
        (first as usize, (end - first).max(0) as usize)
    };
    let ((top, height), (left, width)) = (along(place.y, height, pixels.height()), along(place.x, width, pixels.width()));
    Area { top, left, height, width }
}

/// The table's file, and the folder of the items' pictures beside it.
struct Tables<'a> {
    file: &'a Path,
    pictures: &'a Path,
}

impl Tables<'_> {
    /// Puts what was seen into the table and the folder, and tells of it, a line each.
    fn learn(&self, seen: &Seen, say: &mut dyn FnMut(String)) -> Result<(), String> {
        let bytes = std::fs::read(self.file).map_err(|error| ::files::said(&error, self.file))?;
        let mut table = Json::parse_bytes(&bytes)?.object().cloned().ok_or("pictures.json holds no table")?;
        let mut known = table.get("pictures").and_then(Json::object).cloned().ok_or("pictures.json holds no pictures")?;
        for (name, prints) in &seen.named {
            let Some((print, times)) = prints.most() else { continue };
            let (picture, key) = (seen.picture(print), print.to_string()); // no picture when the hand is in every one
            // Every scroll of one tier shares a picture
            if times < OFTEN || name.contains("Scroll: ") || picture.is_some_and(|picture| scroll_picture(picture.view())) {
                say(format!("left out: {name} {times}"));
                continue;
            }
            match known.get(&key) {
                // The hand may lie over the part that the fingerprint covers
                None if picture.is_none() => say(format!("left out, the pointer's hand is in every picture: {name} {times}")),
                None => {
                    known.set(key, name.as_str());
                    say(format!("added: {name}"));
                }
                Some(Json::Text(other)) if !one_item(name, other) => {
                    say(format!("SAME PICTURE, so neither is named: {name} and {other}"));
                    known.set(key, Json::Null);
                }
                Some(_) => {}
            }
        }
        let called = |print: &str| known.get(print).and_then(Json::text).filter(|name| !name.is_empty()).unwrap_or(print).to_owned();
        table.set("pictures", known.clone());
        let mut text = String::new();
        engine::seen::indented(&table.into(), Json::written_in_letters, 0, &mut text);
        std::fs::write(self.file, text + "\n").map_err(|error| ::files::said(&error, self.file))?;
        std::fs::create_dir_all(self.pictures).map_err(|error| ::files::said(&error, self.pictures))?;
        for (print, picture) in &seen.pictures {
            let (print, file) = (print.to_string(), self.pictures.join(format!("{print}.png")));
            if known.has(&print) && !file.exists() {
                frames::pictures::write(&Disk, &file, picture).map_err(|problem| problem.to_string())?;
                say(format!("picture kept: {}", called(&print)));
            }
        }
        for print in seen.under_hand.iter().filter(|print| !seen.kept.contains_key(print)).map(ToString::to_string) {
            if known.has(&print) && !self.pictures.join(format!("{print}.png")).exists() {
                say(format!("picture left out, the pointer's hand is in every one: {}", called(&print)));
            }
        }
        let mut unknown: Vec<&Unknown> = seen.unknown.iter().filter(|one| one.times >= OFTEN && !known.has(&one.print.to_string())).collect();
        unknown.sort_by_key(|one| std::cmp::Reverse(one.times));
        unknown.into_iter().for_each(|one| say(format!("unknown: {} {} {}", one.print, one.times, one.first)));
        Ok(())
    }
}

pub fn run(given: &Given, around: &Around) -> Done {
    let tables = Repository::new(given).map_err(|refusal| format!("learn-pictures: {refusal}"))?.tables();
    let mut seen = Seen::default();
    for recording in given.texts("recordings").unwrap_or_default() {
        for file in files(recording, around)? {
            let Some(pixels) = sources::picture(&file) else { continue };
            seen.look(&at_normal_size(pixels).0, &format!("{recording} {}", name(&file))).map_err(|fault| fault.0.to_owned())?;
        }
    }
    let tables = Tables { file: &tables.join("pictures.json"), pictures: &tables.join("item-pictures") };
    tables.learn(&seen, &mut |line| println!("{line}"))?;
    Ok(0)
}
