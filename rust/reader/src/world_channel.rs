//! The world and the channel on "Select a world/channel", and which screen before play is shown. Follows `leafpeek/builtin/world_channel.py`.
//!
//! It is given a picture that shows the book (`before_play::book_at`). Its places are those at 1366 x 768. All its pieces stand together in
//! `world-channel.png`, in grey; each is compared only with its own place. `world-channel-ring.png` says which pixels the red ring around the chosen channel
//! always fills. A changed layout of the game matches nothing, so nothing is read then.

use std::sync::LazyLock;

use picture::{Area, Mask, Pixels, View, both, count, dilated, grey, marked, opposite, resized_part};

use crate::before_play::{Mark, NORMAL, Place, area_at, measured};
use crate::constants::{Part, Parts};
use crate::tables::templates;

/// Where a piece begins in the file: left and top.
type Corner = (usize, usize);

const SIGN: Place = (176, 96, 182, 62);
const NAME: Place = (478, 358, 72, 30);
/// What the sign says, and the worlds, by the place of each piece in the file. Another world gives no name.
const SIGNS: [(Screen, Corner); 3] = [(Screen::Login, (0, 0)), (Screen::Channels, (0, 62)), (Screen::Characters, (0, 124))];
const WORLDS: [(&str, Corner); 2] = [("Windia", (182, 0)), ("Zenith", (182, 30))];
/// The paper between the longest name and the box.
const BESIDE: Place = (550, 364, 10, 22);
/// The heading of the box "Connecting to server", and the whole box.
const CONNECTING: Place = (596, 330, 130, 24);
const CONNECTING_IN_FILE: Corner = (182, 60);
const BOX: Place = (559, 313, 249, 142);
/// The two ends of the scroll on which the channels stand, also while it is rolled up between two worlds, and their places in the file.
const SCROLL: [(Place, Corner); 2] = [((358, 272, 34, 68), (182, 84)), ((968, 272, 48, 68), (216, 84))];

const CHANNELS: usize = 40;
const IN_A_ROW: usize = 8;
/// The first channel's cell, and how far the next ones stand across and down.
const FIRST: Corner = (424, 408);
const STEP: (usize, usize) = (68, 32);
/// "CH.n" within its cell.
const LABEL: Place = (4, 3, 36, 13);
/// Eight a row, side by side.
const LABELS_IN_FILE: Corner = (0, 186);
/// Where the ring's picture begins, from its cell's corner: so far to the left and up. Python has the two as negative numbers.
const RING: (usize, usize) = (10, 8);

/// Of the correlation, and how far the next best must stay behind.
const MATCH: f64 = 0.9;
const AHEAD: f64 = 0.15;
/// Of the scroll's ends: `IN_SIGHT` or more while it is there, less than `OUT_OF_SIGHT` once it is gone.
const IN_SIGHT: f64 = 0.8;
const OUT_OF_SIGHT: f64 = 0.4;
/// From the darkest to the brightest pixel beside the name: the box's shadow makes less, and a letter more.
const EVEN: u8 = 60;
/// Two labels can be as alike as 0.974, but not four, each in its own place.
const LABEL_MATCH: f64 = 0.97;
const LABELS: usize = 4;
/// Of the ring's pixels that are red.
const RINGED: f64 = 0.85;
const NOT_RINGED: f64 = 0.4;
/// So much of the ring's pixels must lie beside the box.
const ENOUGH: f64 = 0.5;

/// A screen before play.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Screen {
    Login,
    Channels,
    Characters,
}

impl Screen {
    /// Its name in Python.
    pub fn name(self) -> &'static str {
        match self {
            Self::Login => "login",
            Self::Channels => "channels",
            Self::Characters => "characters",
        }
    }
}

impl Parts for Screen {
    fn add_to(&self, parts: &mut Vec<Part>) {
        self.name().add_to(parts);
    }
}

/// What one picture with the book shows.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct Seen {
    /// None when the sign cannot be told.
    pub screen: Option<Screen>,
    /// Whether the channels' scroll is there, also rolled up; None when that cannot be told.
    pub scroll: Option<bool>,
    /// The name on the scroll.
    pub world: Option<&'static str>,
    /// The box "Connecting to server" lies over the channels.
    pub connecting: bool,
    /// The channels stand where they are known to.
    pub grid: bool,
    /// The channel with the ring; None also when it cannot be told.
    pub ring: Option<i64>,
}

/// Everything that pictures are compared with, made once.
struct Pieces {
    signs: Vec<(Screen, Mark)>,
    worlds: Vec<(&'static str, Mark)>,
    connecting: Mark,
    scroll: Vec<(Place, Mark)>,
    channels: Vec<Channel>,
    /// Which pixels are the ring's, and how many.
    ring: Mask,
    ring_pixels: usize,
    /// The pixels of a label that the ring around its own cell leaves free: it covers the letter C, its soft edge a pixel more.
    beside_ring: Mask,
}

struct Channel {
    number: usize,
    /// The left and top of its cell.
    cell: Corner,
    label: Mark,
    /// The label's pixels that its own ring leaves free, in one row.
    label_beside_ring: Mark,
    /// Which pixels of its ring the box "Connecting to server" leaves free, and how many.
    beside_box: Mask,
    beside_box_pixels: usize,
}

static PIECES: LazyLock<Pieces> = LazyLock::new(|| {
    let file = templates::WORLD_CHANNEL.grey();
    let piece = |(left, top): Corner, (_, _, width, height): Place| Mark::cut(&file, (left, top, width, height));
    let ring = marked(templates::WORLD_CHANNEL_RING.grey().view(), |[value]| *value > 0);
    let (x, y, width, height) = LABEL;
    let beside_ring = opposite(dilated(ring.view(), 3, 3).view().cut(area_at((x, y, width, height), RING)));
    let channel = |number: usize| {
        let (cell, in_file) = (cell(number), label_in_file(number));
        let own = file.view().cut(area_at((in_file.0, in_file.1, width, height), (0, 0)));
        let beside_box = beside_box(&ring, cell);
        Channel {
            number,
            cell,
            label: piece(in_file, LABEL),
            label_beside_ring: Mark::new(in_a_row(own, beside_ring.view())),
            beside_box_pixels: count(beside_box.view()),
            beside_box,
        }
    };
    Pieces {
        signs: SIGNS.map(|(screen, corner)| (screen, piece(corner, SIGN))).into(),
        worlds: WORLDS.map(|(world, corner)| (world, piece(corner, NAME))).into(),
        connecting: piece(CONNECTING_IN_FILE, CONNECTING),
        scroll: SCROLL.map(|(place, corner)| (place, piece(corner, place))).into(),
        channels: (1..=CHANNELS).map(channel).collect(),
        ring_pixels: count(ring.view()),
        beside_ring,
        ring,
    }
});

/// The pixels that a mask marks, one after the other in a single row.
fn in_a_row<const N: usize>(picture: View<N>, mask: View<1>) -> Pixels<N> {
    let marked = |(pixel, [yes]): (&[u8; N], &[u8; 1])| (*yes != 0).then_some(*pixel);
    let pixels: Vec<_> = picture.rows().flatten().zip(mask.rows().flatten()).filter_map(marked).collect();
    Pixels::new(1, pixels.len(), pixels).unwrap_or_default()
}

/// How far across and down a channel's place is in a table of eight a row.
fn across_and_down(channel: usize) -> (usize, usize) {
    let number = channel.saturating_sub(1);
    (number % IN_A_ROW, number / IN_A_ROW)
}

/// The left and top of a channel's cell. Follows `cell`.
fn cell(channel: usize) -> Corner {
    let (across, down) = across_and_down(channel);
    (FIRST.0 + STEP.0 * across, FIRST.1 + STEP.1 * down)
}

/// Follows `label_in_file`.
fn label_in_file(channel: usize) -> Corner {
    let (across, down) = across_and_down(channel);
    (LABELS_IN_FILE.0 + LABEL.2 * across, LABELS_IN_FILE.1 + LABEL.3 * down)
}

/// Which pixels of the ring around this cell the box leaves free. Follows `_beside_box`.
fn beside_box(ring: &Mask, (x, y): Corner) -> Mask {
    let (left, top, width, height) = BOX;
    let (columns, rows) = (left..left + width, top..top + height);
    Mask::by_rows(ring.height(), ring.width(), |row, into| {
        for (column, (into, pixel)) in into.iter_mut().zip(ring.view().row(row)).enumerate() {
            let covered = rows.contains(&(y + row - RING.1)) && columns.contains(&(x + column - RING.0));
            *into = if covered { [0] } else { *pixel };
        }
    })
}

/// Whether the box "Connecting to server" hides a part of this channel's ring. Follows `box_over`.
pub fn box_over(channel: i64) -> bool {
    let known = PIECES.channels.iter().find(|one| one.number as i64 == channel);
    known.is_some_and(|one| one.beside_box_pixels != PIECES.ring_pixels)
}

/// The game's part of a picture with the book. It is read as if it had 1366 x 768 pixels.
///
/// Python makes a larger one small as a whole (`at_normal`). Here only the few places that are looked at are made small, with the same pixels.
struct Game<'a> {
    picture: View<'a>,
    /// It has that size, so nothing is made smaller, and the channels stand where they are known to.
    normal: bool,
}

impl<'a> Game<'a> {
    /// None when the picture's size is not known.
    fn of(book: &'a Pixels) -> Option<Self> {
        let (size, _) = measured(book.width(), book.height())?;
        let (height, width) = (size.1, book.width());
        let picture = book.view().cut(Area { top: book.height() - height, left: 0, height, width });
        Some(Self { picture, normal: size == NORMAL })
    }

    /// Asks about the pixels at a place.
    fn at<T>(&self, place: Place, ask: impl FnOnce(View) -> T) -> T {
        let area = area_at(place, (0, 0));
        if self.normal { ask(self.picture.cut(area)) } else { ask(resized_part(self.picture, NORMAL.1, NORMAL.0, area).view()) }
    }
}

/// Follows `_alike`.
fn alike(game: &Game, place: Place, mark: &Mark) -> f64 {
    game.at(place, |piece| mark.like(piece))
}

/// The one of these that stands at the place; None when none is alike enough, or another nearly as much. Follows `_which`.
fn which<T: Copy>(game: &Game, place: Place, among: &[(T, Mark)]) -> Option<T> {
    let mut scores: Vec<(f64, T)> = among.iter().map(|(name, mark)| (alike(game, place, mark), *name)).collect();
    scores.sort_by(|(one, _), (other, _)| other.total_cmp(one));
    let [(best, name), (second, _), ..] = scores[..] else { return None };
    (best >= MATCH && best - second >= AHEAD).then_some(name)
}

/// The name on the scroll. One that goes on after a known one, as "WINDIA 2" would, is another world's. Follows `_world`.
fn world(game: &Game) -> Option<&'static str> {
    let beside = game.at(BESIDE, grey);
    let (darkest, brightest) = beside.view().rows().flatten().fold((u8::MAX, 0), |(low, high), [value]| (low.min(*value), high.max(*value)));
    if brightest.saturating_sub(darkest) <= EVEN { which(game, NAME, &PIECES.worlds) } else { None }
}

/// Follows `_scroll`.
fn scroll(game: &Game) -> Option<bool> {
    let best = PIECES.scroll.iter().map(|(place, mark)| alike(game, *place, mark)).fold(f64::NEG_INFINITY, f64::max);
    if best >= IN_SIGHT {
        Some(true)
    } else if best < OUT_OF_SIGHT {
        Some(false)
    } else {
        None
    }
}

/// The place of a channel's label.
fn label_at((x, y): Corner) -> Area {
    area_at(LABEL, (x, y))
}

/// The channels whose labels are there, each in its own cell. Follows `_labels`.
fn labels(game: View) -> Vec<usize> {
    PIECES.channels.iter().filter(|one| one.label.like(game.cut(label_at(one.cell))) >= LABEL_MATCH).map(|one| one.number).collect()
}

/// The pixels as red as the ring: not the orange of the channels' load bars, nor the pink of their empty ends. Follows `red`.
pub fn red(piece: View) -> Mask {
    marked(piece, |[blue, green, red]| (red.saturating_sub(*green) >= 70) & (*green < 100) & (*blue < 100))
}

/// Whether the ringed channel is there: a later one's label is, or its own beside the ring, as it must be for a world's last channel. Follows `_exists`.
fn exists(game: View, channel: &Channel, last_label: usize) -> bool {
    if channel.number <= last_label {
        return true;
    }
    let own = in_a_row(game.cut(label_at(channel.cell)), PIECES.beside_ring.view());
    channel.label_beside_ring.like(own.view()) >= LABEL_MATCH
}

/// The one channel with the ring, among those that exist. Under the box only what it leaves free of each ring is asked for, and a channel with too little of
/// that is left out. Follows `_ring`.
fn ringed(game: View, labels: &[usize], under_box: bool) -> Option<i64> {
    let whole = PIECES.ring_pixels;
    let mut shares = Vec::with_capacity(CHANNELS);
    for channel in &PIECES.channels {
        let (mask, pixels) = if under_box { (&channel.beside_box, channel.beside_box_pixels) } else { (&PIECES.ring, whole) };
        if (pixels as f64) < ENOUGH * whole as f64 {
            continue;
        }
        let (x, y) = channel.cell;
        let around = red(game.cut(Area { top: y - RING.1, left: x - RING.0, height: mask.height(), width: mask.width() }));
        shares.push((count(both(around.view(), mask.view()).view()) as f64 / pixels as f64, channel));
    }
    shares.sort_by(|(one, a), (other, b)| other.total_cmp(one).then(b.number.cmp(&a.number)));
    let [(best, channel), (second, _), ..] = shares[..] else { return None };
    (best >= RINGED && second <= NOT_RINGED && exists(game, channel, *labels.last()?)).then_some(channel.number as i64)
}

/// What a picture with the book shows, perhaps with a title bar above. A larger size among those where the book is known is made small first, and gives
/// everything but the channels, whose places were not measured there. Nothing at any other size. Follows `read`.
pub fn read(book: &Pixels) -> Seen {
    let Some(game) = &Game::of(book) else { return Seen::default() };
    let screen = which(game, SIGN, &PIECES.signs);
    if matches!(screen, Some(Screen::Login | Screen::Characters)) {
        return Seen { screen, ..Seen::default() };
    }
    let world = world(game);
    let scroll = if world.is_some() { Some(true) } else { scroll(game) };
    if scroll != Some(true) {
        return Seen { screen, scroll, ..Seen::default() };
    }
    // With the scroll in sight these are the channels, also when something covers the sign
    let labels = if game.normal { labels(game.picture) } else { Vec::new() };
    let grid = labels.len() >= LABELS;
    let connecting = alike(game, CONNECTING, &PIECES.connecting) >= MATCH;
    let ring = if grid { ringed(game.picture, &labels, connecting) } else { None };
    Seen { screen: Some(Screen::Channels), scroll, world, connecting, grid, ring }
}

// For the comparison with Python only (`constants.rs`).
crate::constants::constants! {
    "world_channel:SIGN" => SIGN,
    "world_channel:NAME" => NAME,
    "world_channel:SIGNS" => SIGNS,
    "world_channel:WORLDS" => WORLDS,
    "world_channel:BESIDE" => BESIDE,
    "world_channel:CONNECTING" => CONNECTING,
    "world_channel:CONNECTING_IN_FILE" => CONNECTING_IN_FILE,
    "world_channel:BOX" => BOX,
    "world_channel:SCROLL" => SCROLL,
    "world_channel:CHANNELS" => CHANNELS,
    "world_channel:IN_A_ROW" => IN_A_ROW,
    "world_channel:FIRST" => FIRST,
    "world_channel:STEP" => STEP,
    "world_channel:LABEL" => LABEL,
    "world_channel:LABELS_IN_FILE" => LABELS_IN_FILE,
    "world_channel:RING" => (-(RING.0 as i64), -(RING.1 as i64)),
    "world_channel:MATCH" => MATCH,
    "world_channel:AHEAD" => AHEAD,
    "world_channel:IN_SIGHT" => IN_SIGHT,
    "world_channel:OUT_OF_SIGHT" => OUT_OF_SIGHT,
    "world_channel:EVEN" => EVEN,
    "world_channel:LABEL_MATCH" => LABEL_MATCH,
    "world_channel:LABELS" => LABELS,
    "world_channel:RINGED" => RINGED,
    "world_channel:NOT_RINGED" => NOT_RINGED,
    "world_channel:ENOUGH" => ENOUGH,
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_box_hides_a_part_of_these_channels_rings() {
        let hidden: Vec<i64> = (0..=41).filter(|channel| box_over(*channel)).collect();
        assert_eq!(hidden, [3, 4, 5, 6, 11, 12, 13, 14]);
        assert_eq!((PIECES.ring.height(), PIECES.ring.width(), PIECES.ring_pixels), (46, 84, 602));
    }

    #[test]
    fn a_picture_of_a_size_that_is_not_known_says_nothing() {
        assert_eq!(read(&Pixels::by_rows(1080, 1920, |_, _| ())), Seen::default());
    }
}
