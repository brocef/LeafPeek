//! Which of two slots, one above the other, the mouse is on, told by the pointer's hand and by the description's box in the game's own pictures
//! (docs/items.md, "Pictures that several items share"). A description alone leaves two places for the mouse, one for a box with a line naming the item's maker.
#![allow(clippy::unwrap_used, clippy::panic, clippy::indexing_slicing)]

use std::path::Path;
use std::sync::Arc;

use files::Memory;
use leafpeek_engine::inputs::{FrameInput, Stopped};
use leafpeek_engine::learning::{Areas, Learner, Readings};
use leafpeek_engine::seen::{Around, SeenItems};
use leafpeek_engine::{Engine, GameWindow, Log, Look, Observation, Options, Picture, png_files};
use picture::{Area, LetterSet, Pixels, View};
use reader::analysis::{Asked, analyse_in_steps};
use reader::descriptions::{DescriptionPanel, hovered_points};
use reader::inventory::{InventoryWindow, TAB_ROW};
use reader::panels::Panel;
use reader::slots::FRAME;
use reader::tables::item_pictures::{EMPTY, Fingerprint, SIZE};
use reader::tables::templates::{INVENTORY, POINTER_HANDS};
use system::{Rect, Size};
use types::{Reading, Value};

static PANELS: &[&dyn Panel] = &[&InventoryWindow, &DescriptionPanel];

/// Where the inventory is in the made pictures.
const AT: (i64, i64) = (100, 50);
/// The slots that the tests are about, one above the other.
const UPPER: usize = 7;
const LOWER: usize = 12;
const NAME: &str = "Bone Helm";
/// Another item that looks the same.
const ALIKE: &str = "Odd Helm";
const TINT: [u8; 3] = [90, 45, 45];
const ORANGE: [u8; 3] = [0, 170, 255];
/// How much lower a name is below a line with the item's maker.
const LINE_HIGH: i64 = 24;
/// A world that no description's box looks like, and one as dark as they are.
const BRIGHT: [u8; 3] = [180, 170, 150];
const DARK: [u8; 3] = [90, 60, 50];
const CHOSEN: [u8; 3] = [129, 101, 234];
const TABS: [(&str, i64); 2] = [("equip", 5), ("setup", 71)];
/// Where the mouse points in each form of the hand.
const TIPS: [(&str, i64, i64); 4] = [("pointing", 5, 3), ("open", 8, 6), ("closed", 12, 9), ("closed-thumb-out", 10, 8)];
/// In a slot: the description leaves two slots for the mouse, and the hand leaves enough of this one free to know its item without having seen it before.
const WHERE: (i64, i64) = (31, 20);

type Point = (i64, i64);
type Names = (Option<String>, Option<String>);

/// Looks at a list after which it counts as one that has not changed just now.
const SEEN: usize = 3;

/// Numbers that look like chance, the same in each run (xorshift).
struct Chance(u64);

impl Chance {
    fn below(&mut self, end: u64) -> u64 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        (self.0 >> 11) % end
    }

    fn once_in(&mut self, times: u64) -> bool {
        self.below(times) == 0
    }
}

// The made pictures

fn paint(pixels: &mut Pixels, (x, y): Point, (height, width): (usize, usize), colour: impl Fn(usize, usize) -> Option<[u8; 3]>) {
    for (row, column) in (0..height).flat_map(|row| (0..width).map(move |column| (row, column))) {
        let (Ok(top), Ok(left)) = (usize::try_from(y + row as i64), usize::try_from(x + column as i64)) else { continue };
        if let (Some(colour), true) = (colour(row, column), top < pixels.height() && left < pixels.width()) {
            pixels.row_mut(top)[left] = colour;
        }
    }
}

fn lay(pixels: &mut Pixels, at: Point, laid: View) {
    paint(pixels, at, (laid.height(), laid.width()), |row, column| laid.pixel(row, column));
}

fn fixture(path: &str) -> Pixels {
    let data = std::fs::read(Path::new(env!("CARGO_MANIFEST_DIR")).join("../../tests/fixtures").join(path)).unwrap();
    png_files::decoded(&data).unwrap()
}

/// An item that no game has, in areas of 4 x 4 pixels of one colour.
fn made(seed: u64) -> Pixels {
    let mut chance = Chance(seed.wrapping_mul(0x9E37_79B9_7F4A_7C15));
    let colours: Vec<[u8; 3]> = (0..25).map(|_| std::array::from_fn(|_| chance.below(200) as u8)).collect();
    let mut art = Pixels::by_rows(SIZE, SIZE, |_, row| row.fill(EMPTY));
    paint(&mut art, (8, 4), (20, 20), |row, column| Some(colours[row / 4 * 5 + column / 4]));
    art
}

/// The same item without one of its spots: another item, all of whose picture the first one's has too.
fn without_a_spot(art: &Pixels) -> Pixels {
    let mut art = art.clone();
    paint(&mut art, (16, 8), (4, 4), |_, _| Some(EMPTY));
    art
}

fn slot_at(number: usize) -> Point {
    (AT.0 + 36 * (number % 5) as i64, AT.1 + 44 + 34 * (number / 5) as i64)
}

fn inside(number: usize, (across, down): Point) -> Point {
    let (x, y) = slot_at(number);
    (x + across, y + down)
}

/// What the tests' pictures are put together from.
struct Kit {
    helm: Pixels,
    other: Pixels,
    empty: Pixels,
    /// The recorded description of a Bone Helm, from its corner.
    description: Pixels,
}

/// What lies in the inventory: its open tab, its scroll bar by the name of a picture of it, and pictures in some slots.
#[derive(Clone)]
struct Bag<'a> {
    tab: &'static str,
    bar: &'static str,
    things: Vec<(usize, &'a Pixels)>,
    /// The colour of the game behind the window.
    world: [u8; 3],
}

#[derive(Clone, Copy)]
struct Box<'a> {
    mouse: Point,
    maker: bool,
    art: &'a Pixels,
}

impl Kit {
    fn new() -> Self {
        let crop = fixture("windows/bold12/descriptions/02.png");
        let dot = (0..crop.height()).find_map(|row| crop.view().row(row).iter().position(|pixel| *pixel == [255, 204, 85]).map(|column| (row, column)));
        let (top, left) = dot.unwrap(); // the upper corner of the dot, which stands 5 pixels right of the box's text and 2 below it
        let part = crop.view().cut(Area { top: top - 2, left: left - 5, height: 260, width: 224 });
        // The crops are black round their ink. Round the name the box's own colour stands instead, as in the game.
        let description = Pixels::by_rows(260, 224, |row, into| {
            for (column, to) in into.iter_mut().enumerate() {
                let its = part.pixel(row, column).unwrap_or_default();
                *to = if its == [0; 3] && row < 17 { [90, 40, 40] } else { its };
            }
        });
        Self { helm: made(3), other: made(4), empty: Pixels::by_rows(SIZE, SIZE, |_, row| row.fill(EMPTY)), description }
    }

    fn both(&self) -> Bag<'_> {
        Bag::of(vec![(UPPER, &self.helm), (LOWER, &self.helm)])
    }

    /// The picture with a description, which shows `art` as the item, where the game puts it for a mouse that points here.
    fn described(&self, mut pixels: Pixels, Box { mouse, maker, art }: Box) -> Pixels {
        let [(x, y), _] = hovered_points((0, 0, 0, 0));
        let above = if maker { LINE_HIGH } else { 0 };
        let (left, top) = (mouse.0 - x, mouse.1 - y + above);
        paint(&mut pixels, (left, top - 13 - above), (at(13 + above), 224), |_, _| Some(TINT));
        if maker {
            // Something like five letters in the maker's colour; nobody's name
            paint(&mut pixels, (left + 88, top - LINE_HIGH), (8, 40), |row, column| (column % 8 < 2 || row == 5 && column % 8 < 6).then_some(ORANGE));
        }
        lay(&mut pixels, (left, top), self.description.view());
        paint(&mut pixels, (left + 4, top + 20), (2 * SIZE, 2 * SIZE), |row, column| art.view().pixel(row / 2, column / 2).map(|its| if its == EMPTY { TINT } else { its }));
        pixels
    }

    fn pointed_at(&self, bag: &Bag, one: Box, form: &str) -> Pixels {
        with_hand(self.described(bag.drawn(), one), one.mouse, form)
    }
}

impl<'a> Bag<'a> {
    fn of(things: Vec<(usize, &'a Pixels)>) -> Self {
        Self { tab: "equip", bar: "whole", things, world: BRIGHT }
    }

    fn with(mut self, number: usize, art: &'a Pixels) -> Self {
        self.things.push((number, art));
        self
    }

    fn drawn(&self) -> Pixels {
        self.drawn_at(AT)
    }

    fn drawn_at(&self, (x, y): Point) -> Pixels {
        let mut pixels = Pixels::by_rows(720, 1280, |row, into| into.iter_mut().take(if row < 360 { 420 } else { 0 }).for_each(|pixel| *pixel = self.world));
        paint(&mut pixels, (x, y), (276, 184), |_, _| Some(FRAME));
        lay(&mut pixels, (x, y), INVENTORY.colours().view());
        let moved = |number: usize| (slot_at(number).0 - AT.0 + x, slot_at(number).1 - AT.1 + y);
        (0..30).for_each(|number| paint(&mut pixels, moved(number), (SIZE, SIZE), |_, _| Some(EMPTY)));
        lay(&mut pixels, (x + 180, y + 44), fixture(&format!("inventory-bar/{}.png", self.bar)).view());
        let tab = TABS.iter().find(|(name, _)| *name == self.tab).unwrap().1;
        paint(&mut pixels, (x + tab - 10, y + TAB_ROW as i64 - 5), (11, 30), |_, _| Some(CHOSEN));
        self.things.iter().for_each(|(number, art)| lay(&mut pixels, moved(*number), art.view()));
        pixels
    }
}

fn at(number: i64) -> usize {
    usize::try_from(number).unwrap()
}

fn with_hand(mut pixels: Pixels, mouse: Point, form: &str) -> Pixels {
    let hand = POINTER_HANDS.iter().find(|(name, _)| *name == form).unwrap().1.with_see_through();
    let (_, right, down) = TIPS.iter().find(|(name, ..)| *name == form).unwrap();
    paint(&mut pixels, (mouse.0 - right, mouse.1 - down), (hand.height(), hand.width()), |row, column| match hand.view().pixel(row, column) {
        Some([blue, green, red, solid]) if solid > 0 => Some([blue, green, red]),
        _ => None,
    });
    pixels
}

// Playing them

fn around(files: Arc<Memory>) -> Around {
    let read = files.clone();
    Around { files, read: Arc::new(move |path| files::Files::read(&*read, path)), now: Arc::new(String::new), log: Log::default() }
}

/// What was learned before: two items have this picture, so it gives no name by itself, and only the mouse does.
fn taught(files: Arc<Memory>, arts: &[&Pixels]) -> SeenItems {
    let mut seen = SeenItems::new(Path::new("/learned"), around(files)).unwrap();
    for (art, name) in arts.iter().flat_map(|art| [(art, NAME), (art, ALIKE)]) {
        seen.picture(Fingerprint::of_slot(art.view()), Some(art.view()), Some(name), false);
    }
    seen
}

fn names_in(inventory: Option<&Reading>, [upper, lower]: [usize; 2]) -> Names {
    let Some(Value::Inventory(inventory)) = inventory.and_then(|reading| reading.value.as_ref()) else { return (None, None) };
    (inventory.slots[upper].name.clone(), inventory.slots[lower].name.clone())
}

fn read(pixels: &Pixels) -> (Readings, Areas) {
    let analysis = analyse_in_steps(pixels, &Asked { browser: false, letters: LetterSet::Windows, kept: None, panels: PANELS }, &mut |_| ());
    (analysis.readings, analysis.areas)
}

fn mouse_in(readings: &Readings) -> Option<Point> {
    let Some(Value::EquipmentNumbers(numbers)) = &readings["equipment_numbers"].value else { return None };
    numbers[0].mouse
}

struct Play {
    learner: Learner,
    /// The slots whose names are asked for.
    pair: [usize; 2],
    number: u16,
    shown: Pixels,
    readings: Readings,
    areas: Areas,
}

impl Play {
    fn new(arts: &[&Pixels]) -> Self {
        let learner = Learner::new(taught(Arc::new(Memory::new(|| 0.0)), arts));
        Self { learner, pair: [UPPER, LOWER], number: 0, shown: Pixels::default(), readings: Readings::new(), areas: Areas::new() }
    }

    fn complete(&mut self, readings: &Readings, again: bool) -> Names {
        let (named, _) = self.learner.complete(&Arc::new(self.shown.clone()), readings, &self.areas, again).map_err(|fault| fault.0).unwrap();
        names_in(named.as_ref().or(readings.get("inventory")), self.pair)
    }

    /// One pixel of the game's world changes: it never stands still.
    fn go_on(&mut self) {
        self.number += 1;
        let [low, high] = self.number.to_le_bytes();
        *self.shown.row_mut(719).last_mut().unwrap() = [low, high, 0];
    }

    /// The names in the upper and the lower slot after so many pictures of this.
    fn look(&mut self, pixels: Pixels, times: usize) -> Names {
        (self.readings, self.areas) = read(&pixels);
        self.shown = pixels;
        self.more(times)
    }

    fn more(&mut self, times: usize) -> Names {
        self.said(&self.readings.clone(), times)
    }

    fn said(&mut self, readings: &Readings, times: usize) -> Names {
        let mut found = (None, None);
        for _ in 0..times {
            self.go_on();
            found = self.complete(readings, false);
        }
        found
    }

    /// The names after the last picture once more: only the same, or said to be `again` by its sender, whose word counts for itself.
    fn repeat(&mut self, again: bool) -> Names {
        if again {
            self.go_on();
        }
        self.complete(&self.readings.clone(), again)
    }
}

/// The names when this slot alone has one.
fn only(on: usize) -> Names {
    let name = Some(NAME.to_owned());
    if on == UPPER { (name, None) } else { (None, name) }
}

const NONE: Names = (None, None);
/// The mouse is on the upper slot below a maker's line, or on the lower one without it: the description leaves the same two slots.
const BOTH_WAYS: [(usize, bool); 2] = [(UPPER, true), (LOWER, false)];

#[test]
fn with_a_maker_s_line_the_upper_slot_is_named_above_another_item() {
    let kit = Kit::new();
    let bag = Bag::of(vec![(UPPER, &kit.helm), (LOWER, &kit.other)]);
    for ((form, ..), down) in TIPS.iter().flat_map(|form| [6, 16, 26].map(|down| (form, down))) {
        for hand_first in [false, true] {
            let (mut play, mouse) = (Play::new(&[&kit.helm]), inside(UPPER, (8, down)));
            play.look(bag.drawn(), SEEN);
            if hand_first {
                play.look(with_hand(bag.drawn(), mouse, form), 1);
            }
            let found = play.look(kit.pointed_at(&bag, Box { mouse, maker: true, art: &kit.helm }, form), 3);
            assert_eq!(found, only(UPPER), "{form} {down} {hand_first}");
        }
    }
}

#[test]
fn of_two_that_look_the_same_the_one_under_the_mouse_is_named_with_the_third_picture() {
    let kit = Kit::new();
    for (on, maker) in BOTH_WAYS {
        let mut play = Play::new(&[&kit.helm]);
        play.look(kit.both().drawn(), SEEN);
        let pixels = kit.pointed_at(&kit.both(), Box { mouse: inside(on, (8, 12)), maker, art: &kit.helm }, "open");
        assert_eq!((play.look(pixels, 2), play.more(1)), (NONE, only(on)));
    }
}

/// Over a world of the box's own colours nobody knows whether the box is as high as with a maker's line, and nothing is named by the hand.
#[test]
fn a_box_whose_height_is_not_certain_gives_no_name_by_the_hand() {
    let (kit, mut play) = (Kit::new(), Play::new(&[&made(3)]));
    let dark = Bag { world: DARK, ..kit.both() };
    // The slot at the right of the list, so that the world lies above the name
    let bag = Bag { things: vec![(9, &kit.helm), (14, &kit.helm)], ..dark };
    play.look(bag.drawn(), SEEN);
    let one = Box { mouse: inside(14, WHERE), maker: false, art: &kit.helm };
    play.look(kit.pointed_at(&bag, one, "open"), 5);
    let named = |play: &mut Play| {
        play.go_on();
        let (named, _) = play.learner.complete(&Arc::new(play.shown.clone()), &play.readings, &play.areas, false).map_err(|fault| fault.0).unwrap();
        let Some(Value::Inventory(inventory)) = named.and_then(|reading| reading.value) else { panic!("it is open") };
        [9, 14].map(|number: usize| inventory.slots[number].name.clone())
    };
    assert_eq!(named(&mut play), [None, None]);
    let bright = Bag { world: BRIGHT, ..bag };
    let mut play = Play::new(&[&kit.helm]);
    play.look(bright.drawn(), SEEN);
    play.look(kit.pointed_at(&bright, one, "open"), 5);
    assert_eq!(named(&mut play), [None, Some(NAME.to_owned())]);
}

/// The lower slot shows the item only from under the hand, and the upper one looks the same.
#[test]
fn one_that_came_to_the_lower_slot_under_the_hand_does_not_name_the_upper() {
    let kit = Kit::new();
    for ((form, ..), before) in TIPS.iter().flat_map(|form| [&kit.empty, &kit.other].map(|before| (form, before))) {
        let (mut play, mouse) = (Play::new(&[&kit.helm]), inside(LOWER, (16, 12)));
        play.look(Bag::of(vec![(UPPER, &kit.helm), (LOWER, before)]).drawn(), SEEN);
        play.look(with_hand(kit.both().drawn(), mouse, form), 1);
        assert_eq!(play.look(kit.pointed_at(&kit.both(), Box { mouse, maker: false, art: &kit.helm }, form), 5), NONE, "{form}");
    }
}

#[test]
fn what_something_else_than_the_hand_covers_is_not_named() {
    let (kit, mut play, mouse) = (Kit::new(), Play::new(&[&made(3)]), inside(UPPER, (8, 12)));
    play.look(kit.both().drawn(), SEEN);
    // Another window can lie over the slot, and the description belong to an item in that one.
    let mut pixels = kit.both().drawn();
    paint(&mut pixels, inside(UPPER, (24, 0)), (SIZE, 16), |_, _| Some([90; 3]));
    play.look(with_hand(pixels.clone(), mouse, "open"), 1); // it came with the hand, before the description
    let pixels = with_hand(kit.described(pixels, Box { mouse, maker: true, art: &kit.helm }), mouse, "open");
    assert_eq!(play.look(pixels, 5), NONE);
}

/// Then nothing says that the item in it is the one described, and not one in a window over it, which has a pixel like the item's by chance.
#[test]
fn a_slot_of_which_the_hand_leaves_too_little_in_sight_is_not_named() {
    let kit = Kit::new();
    let mut small = kit.empty.clone();
    paint(&mut small, (14, 10), (8, 8), |row, column| kit.helm.view().pixel(row + 10, column + 14));
    let bag = Bag::of(vec![(UPPER, &small), (LOWER, &small)]);
    for (place, enough) in [((12, 10), false), ((5, 12), false), ((4, 12), true)] {
        let mut play = Play::new(&[&kit.helm, &small]);
        play.look(bag.drawn(), SEEN);
        let found = play.look(kit.pointed_at(&bag, Box { mouse: inside(UPPER, place), maker: true, art: &small }, "open"), 5);
        assert_eq!(found, if enough { only(UPPER) } else { NONE }, "{place:?}");
    }
}

/// Part of another window can lie over the item, in the colour of an empty slot. What is left of the item is in the description too.
#[test]
fn a_slot_that_shows_less_than_before_the_hand_came_is_not_named() {
    let (kit, mouse) = (Kit::new(), inside(UPPER, (16, 24)));
    let part = without_a_spot(&kit.helm);
    for (now, named) in [(&kit.helm, only(UPPER)), (&part, NONE)] {
        let mut play = Play::new(&[&kit.helm]);
        play.look(kit.both().drawn(), SEEN);
        // It came with the hand, before the description.
        let bag = Bag::of(vec![(UPPER, now), (LOWER, &kit.helm)]);
        play.look(with_hand(bag.drawn(), mouse, "open"), SEEN);
        assert_eq!(play.look(kit.pointed_at(&bag, Box { mouse, maker: true, art: &kit.helm }, "open"), 5), named);
    }
}

// What stays when the mouse goes away

/// The slot showed another item before the hand came, whose picture is the described one's without a spot. That picture must not get its name for good.
#[test]
fn a_name_by_the_hand_is_given_to_no_picture_for_good() {
    let kit = Kit::new();
    let part = without_a_spot(&kit.helm);
    let before = Bag::of(vec![(UPPER, &part), (LOWER, &kit.helm)]);
    let mut named = 0;
    for place in (8..26).step_by(3).flat_map(|across| [10, 13].map(|down| (across, down))) {
        let (mut play, mouse) = (Play::new(&[&kit.helm]), inside(UPPER, place));
        play.look(before.drawn(), 4); // so often that its picture is kept
        assert!(play.learner.seen.pictures().any(|(its, _)| its == Fingerprint::of_slot(part.view())));
        play.look(with_hand(kit.both().drawn(), mouse, "open"), SEEN);
        let found = play.look(kit.pointed_at(&kit.both(), Box { mouse, maker: true, art: &kit.helm }, "open"), 6);
        assert!(found == NONE || found == only(UPPER), "{place:?}");
        named += usize::from(found != NONE);
        assert_eq!(play.learner.seen.named(Fingerprint::of_slot(part.view())).filter(|name| !name.is_empty()), None, "{place:?}");
        assert_eq!(play.look(before.drawn(), 2), NONE);
    }
    assert!(named > 0, "the hand hides the spot at some of these places");
}

/// The hand names only while the mouse rests there. A picture that no other item has gets its name by the description alone, as ever, and keeps it.
#[test]
fn the_name_stays_only_where_the_picture_alone_tells_the_item() {
    let (kit, mouse) = (Kit::new(), inside(UPPER, (8, 20)));
    let name = Some(NAME.to_owned());
    for (arts, after) in [(vec![&kit.helm], NONE), (Vec::new(), (name.clone(), name))] {
        let mut play = Play::new(&arts);
        play.look(kit.both().drawn(), 4);
        let found = play.look(kit.pointed_at(&kit.both(), Box { mouse, maker: true, art: &kit.helm }, "open"), 4);
        assert_eq!(found.0.as_deref(), Some(NAME));
        assert_eq!(play.look(kit.both().drawn(), 1), after);
    }
}

// A description that is late

/// The hand has gone up or down as far as a maker's line is high, and the description still stands where it was.
#[test]
fn a_description_of_the_moment_before_the_hand_moved_names_nothing_however_long_it_stays() {
    let kit = Kit::new();
    // Seen first when the hand was there already. With a hand that went up, the picture has all that one with a maker's line has, but the line; and
    // with one that went down the line, but not the hand's place.
    for (on, maker) in BOTH_WAYS {
        let mut play = Play::new(&[&kit.helm]);
        play.look(kit.both().drawn(), SEEN);
        let old = inside(on, (8, 12));
        let now = (old.0, if maker { old.1 + LINE_HIGH } else { old.1 - LINE_HIGH });
        let pixels = with_hand(kit.described(kit.both().drawn(), Box { mouse: old, maker, art: &kit.helm }), now, "open");
        for _ in 0..10 {
            assert_eq!(play.look(pixels.clone(), 1), NONE);
        }
        assert!(mouse_in(&play.readings).is_some(), "the hand is at one of the two places");
    }
}

#[test]
fn a_description_that_stays_while_the_hand_moves_up_names_only_the_slot_it_is_of() {
    let (kit, old) = (Kit::new(), inside(LOWER, (8, 12)));
    let mut play = Play::new(&[&kit.helm]);
    play.look(kit.both().drawn(), SEEN);
    let one = Box { mouse: old, maker: false, art: &kit.helm };
    assert_eq!(play.look(kit.pointed_at(&kit.both(), one, "open"), 3), only(LOWER));
    let up = |by: i64| with_hand(kit.described(kit.both().drawn(), one), (old.0, old.1 - by), "open");
    for by in [9, 24, 24, 24, 24, 24, 24] {
        assert_eq!(play.look(up(by), 1).0, None);
    }
}

// A list that changes under a resting mouse

/// What lies under the mouse now only looks like the item described, and the game is late with the description.
#[test]
fn the_description_of_before_the_list_changed_names_nothing_however_long_it_stays() {
    let kit = Kit::new();
    let changed = [kit.both().with(0, &kit.other), Bag { tab: "setup", ..kit.both() }, Bag { bar: "middle", ..kit.both() }];
    for ((on, maker), now) in BOTH_WAYS.iter().flat_map(|way| changed.iter().map(move |now| (*way, now))) {
        let (mut play, mouse) = (Play::new(&[&kit.helm]), inside(on, WHERE));
        play.look(kit.both().drawn(), SEEN);
        let pointed = |bag: &Bag, mouse| kit.pointed_at(bag, Box { mouse, maker, art: &kit.helm }, "open");
        assert_eq!(play.look(pointed(&kit.both(), mouse), 3), only(on));
        assert_eq!([0; 6].map(|_| play.look(pointed(now, mouse), 1)), [NONE; 6]);
        // The mouse went away and came back, and the description with it.
        play.look(now.drawn(), 1);
        assert_eq!(play.look(pointed(now, (mouse.0, mouse.1 + 1)), 3), only(on));
    }
}

#[test]
fn a_list_that_changed_while_the_description_came_names_nothing() {
    let kit = Kit::new();
    for (on, maker) in BOTH_WAYS {
        let mut play = Play::new(&[&kit.helm]);
        play.look(kit.both().drawn(), SEEN);
        let now = kit.both().with(0, &kit.other);
        assert_eq!(play.look(kit.pointed_at(&now, Box { mouse: inside(on, WHERE), maker, art: &kit.helm }, "open"), 6), NONE);
    }
}

/// In the list's first row the description covers nearly all of the list, but not the slots beside the mouse, nor the bar's upper end.
#[test]
fn a_list_scrolled_in_the_look_in_which_the_description_comes_names_nothing() {
    let kit = Kit::new();
    let mut low = kit.empty.clone(); // an item that lies low in its slot
    paint(&mut low, (8, 16), (12, 20), |row, column| kit.other.view().pixel(row + 8, column + 8));
    for down in [10, 11, 12] {
        let (mut play, mouse) = (Play::new(&[&kit.helm]), inside(0, (8, down)));
        play.pair = [0, 5];
        let before = Bag { bar: "top", ..Bag::of(vec![(0, &kit.helm), (5, &kit.helm)]) };
        let others = (0..30).filter(|number| ![0, 5].contains(number)).map(|number| (number, &low));
        let after = Bag { bar: "middle", ..Bag::of(before.things.iter().copied().chain(others).collect()) };
        let one = Box { mouse, maker: true, art: &kit.helm };
        play.look(before.drawn(), SEEN);
        play.look(with_hand(before.drawn(), mouse, "open"), 1);
        assert_eq!(play.look(kit.pointed_at(&after, one, "open"), 6), NONE, "{down}");
        // Without the change it is named.
        let mut play = Play::new(&[&kit.helm]);
        play.pair = [0, 5];
        play.look(before.drawn(), SEEN);
        assert_eq!(play.look(kit.pointed_at(&before, one, "open"), 3), only(UPPER), "{down}");
    }
}

/// It can be of the item that lay there before. One that comes later still counts as new: nothing tells it from one that is.
#[test]
fn a_description_that_comes_soon_after_the_list_changed_names_nothing() {
    let kit = Kit::new();
    for ((on, maker), later) in BOTH_WAYS.iter().flat_map(|way| (0..5).map(move |later| (*way, later))) {
        let (mut play, mouse) = (Play::new(&[&kit.helm]), inside(on, WHERE));
        play.look(kit.both().drawn(), SEEN);
        let now = kit.both().with(0, &kit.other);
        play.look(with_hand(now.drawn(), mouse, "open"), later);
        let found = play.look(kit.pointed_at(&now, Box { mouse, maker, art: &kit.helm }, "open"), 6);
        assert_eq!(found, if later < 3 { NONE } else { only(on) }, "{later}");
    }
}

/// Nobody knows whether it changed just now.
#[test]
fn a_list_first_seen_with_its_description_names_nothing() {
    let kit = Kit::new();
    for (on, maker) in BOTH_WAYS {
        let (mut play, mouse) = (Play::new(&[&kit.helm]), inside(on, WHERE));
        let pixels = kit.pointed_at(&kit.both(), Box { mouse, maker, art: &kit.helm }, "open");
        assert_eq!(play.look(pixels.clone(), 6), NONE);
        play.look(with_hand(kit.both().drawn(), mouse, "open"), 1); // the description has gone for a moment
        assert_eq!(play.look(pixels, 3), only(on));
    }
}

/// And the old one counts for nothing when it is read once more.
#[test]
fn the_name_comes_when_the_description_says_another_item_after_the_list_changed() {
    let (kit, mouse) = (Kit::new(), inside(UPPER, (8, 20)));
    let mut play = Play::new(&[&kit.helm]);
    let one = Box { mouse, maker: true, art: &kit.helm };
    play.look(kit.both().drawn(), SEEN);
    play.look(kit.pointed_at(&kit.both(), one, "open"), 3);
    play.look(kit.pointed_at(&kit.both().with(0, &kit.other), one, "open"), 3);
    let other = named_otherwise(&play.readings, ALIKE);
    assert_eq!((play.said(&other, 1).0, play.said(&other, 1).0.as_deref()), (None, Some(ALIKE)));
    assert_eq!(play.more(6).0, None);
}

/// The readings where the description is of the item with this name.
fn named_otherwise(readings: &Readings, name: &str) -> Readings {
    let mut other = readings.clone();
    if let Some(Value::Descriptions(all)) = other.get_mut("descriptions").and_then(|reading| reading.value.as_mut()) {
        all[0].name = name.to_owned();
    }
    other
}

#[test]
fn after_a_description_that_did_not_read_the_name_comes_anew_when_the_list_is_the_same() {
    let (kit, mouse) = (Kit::new(), inside(UPPER, (8, 20)));
    let one = Box { mouse, maker: true, art: &kit.helm };
    for (now, same) in [(kit.both(), true), (kit.both().with(0, &kit.other), false)] {
        let mut play = Play::new(&[&kit.helm]);
        play.look(kit.both().drawn(), SEEN);
        play.look(kit.pointed_at(&kit.both(), one, "open"), 3);
        play.look(kit.pointed_at(&now, one, "open"), 0);
        let mut unread = play.readings.clone();
        for name in ["descriptions", "equipment_numbers"] {
            unread.insert(name, Reading::none("unreadable"));
        }
        play.said(&unread, 1);
        assert_eq!((play.more(2), play.more(4)), (NONE, if same { only(UPPER) } else { NONE }));
    }
}

/// The slot right of the mouse's, where a description that has just come would lie, or could.
#[test]
fn a_change_beside_the_mouse_is_seen_through_a_description_that_stays() {
    let (kit, mut play) = (Kit::new(), Play::new(&[&made(3)]));
    let one = Box { mouse: inside(LOWER, WHERE), maker: false, art: &kit.helm };
    play.look(kit.both().drawn(), SEEN);
    assert_eq!(play.look(kit.pointed_at(&kit.both(), one, "open"), 3), only(LOWER));
    assert_eq!(play.look(kit.pointed_at(&kit.both().with(13, &kit.other), one, "open"), 6), NONE);
}

#[test]
fn the_mouse_can_come_back_to_where_it_was_when_the_list_changed() {
    let (kit, mut play, mouse) = (Kit::new(), Play::new(&[&made(3)]), inside(UPPER, (8, 20)));
    let now = kit.both().with(0, &kit.other);
    let pointed = |bag: &Bag, mouse| kit.pointed_at(bag, Box { mouse, maker: true, art: &kit.helm }, "open");
    play.look(kit.both().drawn(), SEEN);
    play.look(pointed(&kit.both(), mouse), 3);
    assert_eq!(play.look(pointed(&now, mouse), 6), NONE);
    play.look(pointed(&now, (mouse.0 + 2, mouse.1)), 3);
    assert_eq!(play.look(pointed(&now, mouse), 3), only(UPPER));
}

/// The window moves by itself under a mouse at rest: another slot is there now.
#[test]
fn a_window_that_moved_is_another_list() {
    let (kit, mut play) = (Kit::new(), Play::new(&[&made(3)]));
    // Every slot looks the same, so that nothing but its place tells it.
    let bag = Bag::of((0..30).map(|number| (number, &kit.helm)).collect());
    let one = Box { mouse: inside(LOWER, WHERE), maker: false, art: &kit.helm };
    play.look(bag.drawn(), SEEN);
    assert_eq!(play.look(kit.pointed_at(&bag, one, "open"), 3), only(LOWER));
    let moved = with_hand(kit.described(bag.drawn_at((AT.0, AT.1 + 34)), one), one.mouse, "open");
    assert_eq!(play.look(moved, 6), NONE);
}

#[test]
fn an_inventory_that_was_closed_for_a_moment_is_seen_for_the_first_time() {
    let (kit, mut play) = (Kit::new(), Play::new(&[&made(3)]));
    let pixels = kit.pointed_at(&kit.both(), Box { mouse: inside(UPPER, WHERE), maker: true, art: &kit.helm }, "open");
    play.look(kit.both().drawn(), SEEN);
    assert_eq!(play.look(pixels, 3), only(UPPER));
    let mut closed = play.readings.clone();
    closed.insert("inventory", Reading::none("not_open"));
    play.said(&closed, 1);
    assert_eq!(play.more(6), NONE);
}

#[test]
fn a_hand_that_changes_its_form_at_rest_is_no_change_of_the_list() {
    let (kit, mut play) = (Kit::new(), Play::new(&[&made(3)]));
    let one = Box { mouse: inside(UPPER, (8, 20)), maker: true, art: &kit.helm };
    play.look(kit.both().drawn(), SEEN);
    play.look(kit.pointed_at(&kit.both(), one, "open"), 3);
    assert_eq!(play.look(kit.pointed_at(&kit.both(), one, "pointing"), 1), only(UPPER));
}

#[test]
fn a_marker_that_runs_round_a_slot_is_no_change_of_the_list() {
    let (kit, mut play) = (Kit::new(), Play::new(&[&made(3)]));
    let one = Box { mouse: inside(UPPER, (8, 20)), maker: true, art: &kit.helm };
    play.look(kit.both().drawn(), SEEN);
    play.look(kit.pointed_at(&kit.both(), one, "open"), 3);
    for step in 0..4 {
        let mut pixels = kit.pointed_at(&kit.both(), one, "open");
        paint(&mut pixels, slot_at(0), (SIZE, SIZE), |row, column| (row == 0 && column % 4 == step || column == 0 && row % 4 == step).then_some([0, 128, 255]));
        assert_eq!(play.look(pixels, 1), only(UPPER));
    }
}

// Pictures given once more

#[test]
fn a_picture_given_again_is_no_new_look_and_keeps_the_name_that_the_hand_gave() {
    let kit = Kit::new();
    let pixels = kit.pointed_at(&kit.both(), Box { mouse: inside(UPPER, (8, 20)), maker: true, art: &kit.helm }, "open");
    for again in [true, false] {
        let mut play = Play::new(&[&kit.helm]);
        play.look(kit.both().drawn(), SEEN);
        play.look(pixels.clone(), 1);
        assert_eq!([0; 5].map(|_| play.repeat(again)), [NONE; 5]);
        assert_eq!(play.more(2), only(UPPER));
        assert_eq!([0; 3].map(|_| play.repeat(again)), [only(UPPER), only(UPPER), only(UPPER)]);
    }
}

struct Nothing;

impl FrameInput for Nothing {
    fn now(&self) -> f64 {
        0.0
    }

    fn next(&self, _stopped: &Stopped) -> Result<Option<Observation>, String> {
        Ok(None)
    }
}

fn game_window() -> GameWindow {
    let screen = Rect { x: 0.0, y: 0.0, width: 1280.0, height: 720.0 };
    GameWindow { id: 7, owner: "wine".to_owned(), title: "MapleStory".to_owned(), screen, drawing: Size { width: 1280, height: 720 }, frame: None }
}

#[test]
fn the_engine_says_which_picture_was_sent_again() {
    let (kit, files) = (Kit::new(), Arc::new(Memory::new(|| 0.0)));
    taught(files.clone(), &[&kit.helm]).save().unwrap();
    let options = Options { panels: PANELS, learn: Some("/learned".into()), ..Options::new(around(files)) };
    let engine = Engine::new(Arc::new(Nothing), options).unwrap();
    let mut time = 0.0;
    let mut look = |pixels: &Pixels, again: bool| {
        time += 0.25;
        let mut pixels = pixels.clone();
        pixels.row_mut(719)[1279] = [(time * 4.0) as u8, 0, 0];
        let window = game_window();
        let picture = Picture { window, pixels: Arc::new(pixels), again, parts: None, surface: None };
        engine.process(&Observation { time, look: Look::Picture(picture) }, Some(LetterSet::Windows));
        let inventory = engine.state().now().values.get("inventory").and_then(|inventory| inventory.value.clone());
        names_in(inventory.map(Reading::of).as_ref(), [UPPER, LOWER])
    };
    let pointed = kit.pointed_at(&kit.both(), Box { mouse: inside(UPPER, (8, 20)), maker: true, art: &kit.helm }, "open");
    (0..SEEN).for_each(|_| _ = look(&kit.both().drawn(), false));
    look(&pointed, false);
    assert_eq!([0; 5].map(|_| look(&pointed, true)), [NONE; 5]);
    look(&pointed, false);
    look(&pointed, false);
    assert_eq!(look(&pointed, false), only(UPPER));
}

// By chance

/// How many names of the two slots were right, and how many were another item's; and the same of the names that were kept for a picture for good.
#[derive(Debug, Default, Clone, Copy, PartialEq)]
struct Count {
    right: usize,
    wrong: usize,
    kept_right: usize,
    kept_wrong: usize,
}

impl std::ops::AddAssign for Count {
    fn add_assign(&mut self, one: Self) {
        self.right += one.right;
        self.wrong += one.wrong;
        self.kept_right += one.kept_right;
        self.kept_wrong += one.kept_wrong;
    }
}

/// An item: its name, one of `CALLED`, and whether its description has a maker's line.
type Thing = (usize, bool);
/// The first two look the same. The third has their picture without one of its spots, so their description shows all that its picture has.
const CALLED: [&str; 3] = [NAME, ALIKE, "Chipped Helm"];

/// What the game holds at a moment: the mouse, what lies in the two slots, and what else tells the list from others: what lies in one more slot, whether
/// the other tab is open, and whether it is scrolled, which changes every other slot and the bar.
#[derive(Clone, Copy, PartialEq)]
struct Moment {
    mouse: Point,
    things: [Thing; 2],
    list: (usize, bool, bool),
    /// Whether the game shows the description: it can take a while to come.
    shown: bool,
}

impl Moment {
    /// The one of these slots that is under the mouse, 0 for the upper one.
    fn on(&self, pair: [usize; 2]) -> Option<usize> {
        pair.iter().position(|number| {
            let (x, y) = slot_at(*number);
            (x..x + SIZE as i64).contains(&self.mouse.0) && (y..y + SIZE as i64).contains(&self.mouse.1)
        })
    }

    fn anew(chance: &mut Chance) -> [Thing; 2] {
        std::array::from_fn(|_| ([0, 0, 1, 1, 2][chance.below(5) as usize], chance.once_in(2)))
    }

    fn change_list(&mut self, chance: &mut Chance) {
        self.things = Self::anew(chance);
        match chance.below(3) {
            0 => self.list.1 = !self.list.1,
            1 => self.list.2 = !self.list.2,
            _ => self.list.0 = (self.list.0 + 1 + chance.below(3) as usize) % 4,
        }
    }
}

/// Games in which the mouse goes between two slots that look the same, or nearly, half of its steps as far as a maker's line is high. Lists and tabs change,
/// pictures come twice, and descriptions are up to three pictures late, or come only in the picture in which the list changed. Two learners see them, one of
/// which is not told where the hand is; it does what LeafPeek did before. `under_it`: an item can also give way to one that looks the same while the
/// description of the first still shows, and nothing else changes. No picture says that.
fn by_chance(seed: u64, games: usize, under_it: bool) -> [Count; 2] {
    let (kit, mut chance, mut counts) = (Kit::new(), Chance(seed), [Count::default(); 2]);
    let part = without_a_spot(&kit.helm);
    let extra: Vec<Pixels> = (10..14).map(made).collect();
    for game in 0..games {
        // In the list's first row little of the list is above the description.
        let pair = [[UPPER, LOWER], [0, 5]][game % 2];
        one_game((&kit, &part, &extra), &mut chance, (pair, under_it), &mut counts);
    }
    counts
}

fn one_game((kit, part, extra): (&Kit, &Pixels, &[Pixels]), chance: &mut Chance, (pair, under_it): ([usize; 2], bool), counts: &mut [Count; 2]) {
    let art = |thing: Thing| if thing.0 == 2 { part } else { &kit.helm };
    let mut plays = [Play::new(&[&kit.helm]), Play::new(&[&kit.helm])];
    plays.iter_mut().for_each(|play| play.pair = pair);
    let mut now = Moment { mouse: inside(3, (8, 8)), things: Moment::anew(chance), list: (0, false, false), shown: true };
    let (mut past, mut late, mut old) = (vec![now; 4], 0, 0);
    for look in 0..80 {
        let names = if look > 0 && chance.once_in(8) {
            let said = chance.once_in(2);
            [0, 1].map(|one: usize| plays[one].repeat(said))
        } else {
            if now.shown {
                match chance.below(12) {
                    0..=7 => {}
                    8 => now.mouse.1 += if now.mouse.1 > slot_at(pair[1]).1 { -LINE_HIGH } else { LINE_HIGH },
                    9..=10 => {
                        now.mouse = inside(pair[chance.below(2) as usize], (chance.below(31) as i64, chance.below(32) as i64));
                        now.shown = chance.once_in(2);
                    }
                    _ => now.mouse = inside(3, (8, 8)),
                }
                match chance.below(24) {
                    0..=1 => now.change_list(chance),
                    2 => {
                        // One item alone is changed. In the slot under the mouse only while the description does not show, but for `under_it`.
                        let one = chance.below(2) as usize;
                        if under_it || now.on(pair) != Some(one) {
                            now.things[one] = Moment::anew(chance)[0];
                        }
                    }
                    _ => {}
                }
                old = usize::saturating_sub(old, 1);
                if old == 0 && (late > 3 || chance.once_in(6)) {
                    late = chance.below(4) as usize;
                }
            } else if chance.once_in(2) {
                now.shown = true;
                if let Some(one) = now.on(pair).filter(|_| chance.once_in(3)) {
                    now.things[one] = Moment::anew(chance)[0];
                }
                late = 0;
                if !chance.once_in(3) {
                    // The list changes in the look in which the description comes, or up to two before. It is of the item that lay there until then, and stays
                    // for up to four looks.
                    let stays = 1 + chance.below(4) as usize;
                    past.extend(vec![now; stays]);
                    now.change_list(chance);
                    late = stays + chance.below(3) as usize;
                    old = late;
                }
            }
            past.push(now);
            let of = past[past.len() - 1 - late];
            let filled = (0..30).filter(|number| !pair.contains(number) && (*number == 4 || now.list.2)).map(|number| (number, &extra[(number + now.list.0) % 4]));
            let things = pair.iter().zip(now.things).map(|(number, thing)| (*number, art(thing))).chain(filled).collect();
            let bag = Bag { tab: if now.list.1 { "setup" } else { "equip" }, bar: if now.list.2 { "middle" } else { "top" }, ..Bag::of(things) };
            let its = of.on(pair).filter(|_| of.shown).map(|on| of.things[on]);
            let pixels = bag.drawn();
            let pixels = if let Some(thing) = its { kit.described(pixels, Box { mouse: of.mouse, maker: thing.1, art: art(thing) }) } else { pixels };
            let pixels = with_hand(pixels, now.mouse, "open");
            let (mut readings, areas) = read(&pixels);
            if let Some((name, _)) = its {
                readings = named_otherwise(&readings, CALLED[name]);
            }
            for (play, told) in plays.iter_mut().zip([true, false]) {
                (play.shown, play.readings, play.areas) = (pixels.clone(), readings.clone(), areas.clone());
                if !told {
                    play.readings.insert("equipment_numbers", Reading::none("not_open"));
                }
            }
            [0, 1].map(|one: usize| plays[one].more(1))
        };
        for (count, names) in counts.iter_mut().zip(&names) {
            for (name, (its, _)) in [&names.0, &names.1].into_iter().zip(now.things).filter_map(|(name, thing)| Some((name.as_deref()?, thing))) {
                *(if name == CALLED[its] { &mut count.right } else { &mut count.wrong }) += 1;
            }
        }
    }
    for (count, play) in counts.iter_mut().zip(&plays) {
        // The picture that two items have must have no name.
        for (art, right) in [(&kit.helm, None), (part, Some(CALLED[2]))] {
            if let Some(name) = play.learner.seen.named(Fingerprint::of_slot(art.view())).filter(|name| !name.is_empty()) {
                *(if Some(name) == right { &mut count.kept_right } else { &mut count.kept_wrong }) += 1;
            }
        }
    }
}

#[test]
fn by_chance_the_hand_adds_right_names_and_no_wrong_one() {
    let [with, without] = by_chance(1, 8, false);
    assert!(with.right > without.right && with.wrong <= without.wrong, "{with:?}, and without the hand {without:?}");
    assert_eq!((with.kept_right, with.kept_wrong), (without.kept_right, without.kept_wrong));
}

#[test]
#[ignore = "it takes long: the numbers of the work item's record"]
fn by_chance_in_many_looks() {
    for under_it in [false, true] {
        let mut all = [Count::default(); 2];
        std::thread::scope(|scope| {
            let seeds: Vec<_> = (1..=12).map(|seed| scope.spawn(move || by_chance(seed, 40, under_it))).collect();
            for counts in seeds.into_iter().map(|seed| seed.join().unwrap()) {
                all.iter_mut().zip(counts).for_each(|(all, one)| *all += one);
            }
        });
        println!("under the description {under_it}: with the hand {:?}, without {:?}", all[0], all[1]);
        assert!(all[0].right > all[1].right && (under_it || all[0].wrong <= all[1].wrong));
        assert_eq!((all[0].kept_right, all[0].kept_wrong), (all[1].kept_right, all[1].kept_wrong));
    }
}

/// At so many places of the hand in a slot, the names that are right, with the place of the hand and without it. The other slot must never get one.
#[test]
#[ignore = "it takes long: the numbers of the work item's record"]
fn at_every_place_of_the_hand() {
    let kit = Kit::new();
    let places: Vec<_> = (0..11).flat_map(|across| (0..21).map(move |down| (across * 3 + 1, down * 3 / 2))).collect();
    for (on, maker) in BOTH_WAYS {
        for alike in [false, true] {
            let below = if alike { &kit.helm } else { &kit.other };
            let bag = Bag::of(vec![(on, &kit.helm), (UPPER + LOWER - on, below)]);
            for (form, ..) in TIPS {
                let mut right = [0; 2];
                for place in &places {
                    let pixels = kit.pointed_at(&bag, Box { mouse: inside(on, *place), maker, art: &kit.helm }, form);
                    for (right, told) in right.iter_mut().zip([true, false]) {
                        let mut play = Play::new(&[&kit.helm]);
                        play.look(bag.drawn(), SEEN);
                        play.look(pixels.clone(), 0);
                        if !told {
                            play.readings.insert("equipment_numbers", Reading::none("not_open"));
                        }
                        let found = play.more(3);
                        assert!(found == NONE || found == only(on), "{form} {place:?}");
                        *right += usize::from(found == only(on));
                    }
                }
                let what = if alike { "one that looks the same" } else { "another item" };
                println!("maker's line {maker}, beside {what}, {form}: {} of {} places, {} without the hand", right[0], places.len(), right[1]);
                assert!(right[0] >= right[1]);
            }
        }
    }
}

/// Every recorded picture with an open inventory, once and then three times with one pixel of the world changed: which names the hand adds, and what it costs.
#[test]
#[ignore = "it needs the owner's recordings"]
fn in_the_owner_s_recordings() {
    let folder = std::env::var_os("LEAFPEEK_DATA").map_or_else(|| std::env::home_dir().unwrap().join("LeafPeekData"), Into::into).join("recordings");
    let (mut open, mut times) = ([0; 2], [[Vec::new(), Vec::new()], [Vec::new(), Vec::new()]]);
    let list = |folder: &Path| {
        let mut all: Vec<_> = std::fs::read_dir(folder).into_iter().flatten().map(|one| one.unwrap().path()).collect();
        all.sort();
        all
    };
    for recording in list(&folder) {
        let mut plays: [[Play; 2]; 2] = std::array::from_fn(|_| [Play::new(&[]), Play::new(&[])]);
        for path in list(&recording.join("frames")).into_iter().filter(|path| path.extension().is_some_and(|end| end == "png")) {
            let Some(pixels) = png_files::decoded(&std::fs::read(&path).unwrap()) else { continue };
            let asked = |letters| Asked { browser: false, letters, kept: None, panels: reader::analysis::ALL };
            let mut analysis = analyse_in_steps(&pixels, &asked(LetterSet::Crossover), &mut |_| ());
            if analysis.readings["descriptions"].reason == "unreadable" {
                analysis = analyse_in_steps(&pixels, &asked(LetterSet::Windows), &mut |_| ());
            }
            if analysis.readings["inventory"].value.is_none() {
                continue;
            }
            let described = usize::from(analysis.readings["descriptions"].value.is_some());
            open[described] += 1;
            let mut without = analysis.readings.clone();
            without.insert("equipment_numbers", Reading::none("not_open"));
            for (one, way) in [(0_u8, 0), (0, 1), (1, 1), (2, 1)] {
                let plays = &mut plays[way];
                let mut shown = pixels.clone();
                *shown.row_mut(0).first_mut().unwrap() = [one, 0, 0];
                let shown = Arc::new(shown);
                let answers = [&analysis.readings, &without].into_iter().zip(plays).zip(&mut times).map(|((readings, play), times)| {
                    let begun = std::time::Instant::now();
                    let (named, _) = play.learner.complete(&shown, readings, &analysis.areas, false).map_err(|fault| fault.0).unwrap();
                    times[described].push(begun.elapsed().as_secs_f64() * 1000.0);
                    named.and_then(|reading| reading.value)
                });
                let answers: Vec<_> = answers.collect();
                if answers[0] != answers[1] {
                    println!("another answer with the hand: {} way {way} look {one}", path.strip_prefix(&folder).unwrap().display());
                }
            }
        }
    }
    println!("{} pictures with an open inventory and no description, {} with one", open[0], open[1]);
    for (what, times) in ["with the hand's place", "without it"].iter().zip(&mut times) {
        for (described, times) in ["no description", "a description"].iter().zip(times) {
            times.sort_by(f64::total_cmp);
            println!("{what}, {described}: median {:.3} ms, 95% below {:.3} ms", times[times.len() / 2], times[times.len() * 95 / 100]);
        }
    }
}
