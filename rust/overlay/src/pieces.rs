//! A line's pieces: texts, a plugin's buttons and chips, made to fit in the room there is. Follows "pieces" in the class `Cards` of
//! `leafpeek/host/overlay_layout.py`.

use look::{Corners, Named};
use system::{Colour, FromPlugin, RoundedBox};

use crate::buttons::leaf;
use crate::cards::Cards;
use crate::from_plugin::Drawn;
use crate::ink::ink;
use crate::sizes::{Font, MORE, break_word, cut, width};
use crate::{Rect, Sizes};

#[derive(Debug, Clone, PartialEq)]
pub(crate) struct Piece {
    pub text: String,
    pub font: Font,
    pub colour: Colour,
    /// The id of a plugin's button.
    pub click: Option<String>,
    /// A chip's fill.
    pub fill: Option<Colour>,
}

impl Piece {
    pub fn new(text: impl Into<String>, font: Font, colour: Colour) -> Self {
        Self { text: text.into(), font, colour, click: None, fill: None }
    }

    /// The same piece with another text.
    fn saying(&self, text: impl Into<String>) -> Self {
        Self { text: text.into(), ..self.clone() }
    }
}

/// How many of these are buttons.
pub(crate) fn buttons_in(pieces: &[Piece]) -> usize {
    pieces.iter().filter(|piece| piece.click.is_some()).count()
}

/// Where a line's pieces are drawn, and what they may use.
pub(crate) struct Room<'a> {
    pub x: f64,
    pub y: f64,
    pub height: f64,
    /// Past this the last text is cut; None without an end.
    pub most: Option<f64>,
    /// In a table's cell a button is never wider than `most`, even where that is narrower than the least size to click: the next column's button would
    /// lie under it.
    pub cell: bool,
    /// How many buttons may still be drawn.
    pub budget: usize,
    /// Whose buttons they are.
    pub plugin: &'a str,
}

impl Cards<'_> {
    /// What a button or a chip needs beside its text.
    fn sides(&self, piece: &Piece) -> f64 {
        if piece.click.is_some() || piece.fill.is_some() { self.sizes.chip_pad.max(0.0) } else { 0.0 }
    }

    fn piece_width(&self, piece: &Piece) -> f64 {
        let found = width(self.measure, &piece.text, &piece.font) + self.sides(piece);
        if piece.click.is_some() { found.max(self.sizes.hit) } else { found }
    }

    /// Half of what is between a table's columns.
    fn piece_gap(&self) -> f64 {
        self.sizes.column_gap / 2.0
    }

    pub(crate) fn pieces_width<'p>(&self, pieces: impl IntoIterator<Item = &'p Piece>) -> f64 {
        let widths: Vec<f64> = pieces.into_iter().map(|piece| self.piece_width(piece)).collect();
        let gaps = widths.len().saturating_sub(1) as f64;
        python::sum(widths) + self.piece_gap() * gaps
    }

    /// Left to right. Gives the shapes and how many buttons were used.
    pub(crate) fn draw_pieces(&self, pieces: &[Piece], room: &Room) -> (Drawn, usize) {
        let (mut shapes, mut used, mut x) = (Drawn::default(), 0, room.x);
        let right = room.most.map(|most| room.x + most);
        for piece in pieces {
            let mut w = self.piece_width(piece);
            let mut text = piece.text.clone();
            if let Some(right) = right.filter(|&right| x + w > right) {
                text = cut(self.measure, &piece.text, &piece.font, (right - x - self.sides(piece)).max(0.0));
                w = (right - x).max(0.0);
            }
            if let Some(id) = piece.click.as_ref().filter(|_| used < room.budget) {
                let (mut across, down) = (w.max(self.sizes.hit), room.height.max(self.sizes.hit));
                if let Some(right) = right.filter(|_| room.cell) {
                    across = across.min(right - x);
                }
                let place = Rect::new(x, room.y + (room.height - down) / 2.0, across, down);
                let does = FromPlugin::Click { plugin: room.plugin.to_string(), id: id.clone() };
                shapes.push_button(place, &text, does, &piece.font, leaf(&self.sizes, self.measure, place, &text, &piece.font, ink(Named::Vellum)));
                used += 1;
                w = across;
            } else if piece.fill.is_some() {
                shapes.append(chip_shapes(self, Rect::new(x, room.y, w, room.height), &piece.saying(text)));
            } else {
                // A button past the most that are drawn: its text where it was.
                let mut pad = if piece.click.is_some() { self.sizes.chip_pad / 2.0 } else { 0.0 };
                if room.cell {
                    // A column can be narrower than a button's sides.
                    pad = pad.min((w - width(self.measure, &text, &piece.font)).max(0.0) / 2.0);
                }
                shapes.push(piece.font.text_in(x + pad, room.y, text, piece.colour, room.height));
            }
            x += w + self.piece_gap();
        }
        (shapes, used)
    }

    /// The pieces of a line, texts and buttons (never filled chips), made to fit in `room`. Buttons stay whole and the texts give way: the first that
    /// does not fit is cut, and its "…" stands for the texts after it too. Where the buttons and one "…" do not fit, the line ends in a "…" at the first
    /// button that does not; a first button too wide for that is cut instead.
    pub(crate) fn fitted(&self, pieces: &[Piece], room: f64) -> Vec<Piece> {
        let room = room + 5e-7; // a card is as wide as its widest line, which rounding must not cut; less than `cut` allows
        let mut pieces = pieces.to_vec();
        if self.pieces_width(&pieces) > room {
            pieces.retain(|piece| !piece.text.is_empty() || piece.click.is_some()); // an empty text asks for no gap
        }
        let Some(first) = pieces.first().filter(|_| self.pieces_width(&pieces) > room) else { return pieces };
        let gap = self.piece_gap();
        let sign = Piece::new(MORE, first.font, ink(Named::Lichen));
        let least = self.piece_width(&sign);
        let is_button = |piece: &&Piece| piece.click.is_some();
        let some_text = buttons_in(&pieces) < pieces.len();
        let mut signed = false;
        if self.pieces_width(pieces.iter().filter(is_button).chain(some_text.then_some(&sign))) > room {
            (pieces, signed) = self.ended(pieces, &sign, room);
        }
        let last = pieces.len() - 1;
        let stays: Vec<bool> = pieces.iter().enumerate().map(|(number, piece)| piece.click.is_some() || signed && number == last).collect();
        let of_kind = |whole: bool| pieces.iter().zip(&stays).filter(move |(_, stays)| **stays == whole).map(|(piece, _)| piece);
        let mut left = room - python::sum(of_kind(true).map(|piece| self.piece_width(piece) + gap));
        let texts: Vec<&Piece> = of_kind(false).collect();
        let (mut shown, mut was_cut): (Vec<Piece>, bool) = (Vec::new(), false);
        for (number, &piece) in texts.iter().enumerate() {
            let w = self.piece_width(piece);
            let rest = texts.iter().skip(number).copied();
            if self.pieces_width(rest) > left && w + gap + least > left {
                shown.push(piece.saying(cut(self.measure, &piece.text, &piece.font, left.min(w - 0.01)))); // also where it alone would fit
                was_cut = true;
                break;
            }
            shown.push(piece.clone());
            left -= w + gap;
        }
        // Each text that is shown in its place, and none for the others.
        let (count, mut taken) = (shown.len(), 0);
        let mut rest = shown.into_iter();
        let mut ends_cut = false; // whether the last piece before the sign is the text that was cut
        let mut found = Vec::new();
        for (number, (piece, stays)) in pieces.iter().zip(&stays).enumerate() {
            if *stays {
                ends_cut &= signed && number == last;
                found.push(piece.clone());
            } else if let Some(text) = rest.next() {
                taken += 1;
                ends_cut = was_cut && taken == count;
                found.push(text);
            }
        }
        if found.len() > 1 && signed && ends_cut {
            found.pop(); // the text's own "…" stands for the rest
        }
        found
    }

    /// The first of the pieces, whose buttons fit whole beside one "…" for the texts and `sign` at the end; and whether it ends in that sign.
    fn ended(&self, mut pieces: Vec<Piece>, sign: &Piece, room: f64) -> (Vec<Piece>, bool) {
        let gap = self.piece_gap();
        let least = self.piece_width(sign);
        let (mut used, mut texts, mut buttons) = (0.0, false, false);
        let count = pieces.len();
        for number in 0..count {
            let Some(piece) = pieces.get_mut(number) else { break };
            if piece.click.is_none() {
                used = if texts { used } else { used + least + gap };
                texts = true;
                continue;
            }
            let free = room - used - if number < count - 1 { gap + least } else { 0.0 };
            let mut w = self.piece_width(piece);
            if w > free {
                if buttons {
                    pieces.truncate(number);
                    pieces.push(sign.clone());
                    return (pieces, true);
                }
                piece.text = cut(self.measure, &piece.text, &piece.font, free - self.sides(piece));
                w = self.piece_width(piece);
            }
            used = used + w + gap;
            buttons = true;
        }
        (pieces, false)
    }

    /// The pieces laid into lines no wider than a card's widest line. Text breaks at spaces, the words of one text on one line joined into one piece; a
    /// word wider than a whole line breaks between letters at the last that fits. A button is never split: one that does not fit after what is on its
    /// line starts the next.
    pub(crate) fn wrapped(&self, pieces: &[Piece]) -> Vec<Vec<Piece>> {
        let most = self.inner + 1e-6;
        let mut lines = Lines { cards: self, lines: vec![Vec::new()], done: 0.0 };
        for piece in pieces {
            if piece.click.is_some() || piece.fill.is_some() {
                if !lines.is_new() && lines.done + self.piece_width(piece) > most {
                    lines.next();
                }
                lines.close(piece.clone());
                continue;
            }
            let room = |done: f64, text: &str| done + width(self.measure, text, &piece.font) <= most;
            let mut growing = String::new(); // the words of this text on the current line
            for word in python::words(&piece.text) {
                let joined = if growing.is_empty() { word.to_string() } else { format!("{growing} {word}") };
                if room(lines.done, &joined) {
                    growing = joined;
                    continue;
                }
                if room(0.0, word) {
                    // The word starts the next line.
                    if !growing.is_empty() {
                        lines.close(piece.saying(growing));
                    }
                    lines.next();
                    growing = word.to_string();
                    continue;
                }
                // A word wider than a whole line: it starts in the room left on this line, and breaks between letters.
                let mut head = if growing.is_empty() { String::new() } else { format!("{growing} ") };
                if (!lines.is_new() || !growing.is_empty()) && !room(lines.done, &(head.clone() + python::start(word, 1))) {
                    if !growing.is_empty() {
                        lines.close(piece.saying(growing));
                    }
                    lines.next();
                    head.clear();
                }
                let mut text = head + word;
                while !room(lines.done, &text) {
                    let (start, rest) = break_word(self.measure, &text, &piece.font, most - lines.done);
                    lines.close(piece.saying(start));
                    text = rest.to_string();
                    lines.next();
                }
                growing = text;
            }
            if !growing.is_empty() {
                lines.close(piece.saying(growing));
            }
        }
        let found: Vec<Vec<Piece>> = lines.lines.into_iter().filter(|line| !line.is_empty()).collect();
        if found.is_empty() { vec![Vec::new()] } else { found }
    }
}

/// Lines that grow piece by piece.
struct Lines<'a> {
    cards: &'a Cards<'a>,
    lines: Vec<Vec<Piece>>,
    /// The width of the current line's pieces before the one that is still growing, with the gap after them.
    done: f64,
}

impl Lines<'_> {
    fn is_new(&self) -> bool {
        self.lines.last().is_none_or(Vec::is_empty)
    }

    fn close(&mut self, piece: Piece) {
        self.done += self.cards.piece_width(&piece) + self.cards.piece_gap();
        if let Some(line) = self.lines.last_mut() {
            line.push(piece);
        }
    }

    fn next(&mut self) {
        self.lines.push(Vec::new());
        self.done = 0.0;
    }
}

/// A chip: its surface with a ring, and its text in the middle.
fn chip_shapes(cards: &Cards, place: Rect, piece: &Piece) -> Drawn {
    let Rect { x, y, width: w, height: h } = place;
    let text_width = width(cards.measure, &piece.text, &piece.font);
    let mut found = Drawn::default();
    found.push(chip_surface(&cards.sizes, place, piece.fill));
    found.push(piece.font.text_in(x + (w - text_width) / 2.0, y, piece.text.as_str(), piece.colour, h));
    found
}

pub(crate) fn chip_surface(sizes: &Sizes, place: Rect, fill: Option<Colour>) -> RoundedBox {
    let (large, small) = sizes.corners(Corners::Chip);
    let surface = RoundedBox::new(place.x, place.y, place.width, place.height);
    RoundedBox { fill, large, small, border: Some(ink(Named::ChipRing)), border_width: sizes.border, border_opacity: Named::ChipRing.look().opacity, ..surface }
}
