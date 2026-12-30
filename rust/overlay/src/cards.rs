//! A plugin's parts as the lines of a card. Follows the class `Cards` in `leafpeek/host/overlay_layout.py`.
//!
//! In Python a line holds a function that draws it. Here it holds what is to be drawn, and `Cards::draw` draws it.

use std::sync::Arc;

use look::{Named, Step, Tone};
use picture::Pixels;
use system::{Colour, RoundedBox};
use types::ui::format::Zone;
use types::ui::{Pair, Part, PartKind, Piece as Given, Shown};

use crate::from_plugin::Drawn;
use crate::ink::{chip_inks, ink};
use crate::pieces::{Piece, Room, buttons_in};
use crate::sizes::{Font, MORE, NOTICE_LINES, cut, width, wrap};
use crate::table::TableRow;
use crate::tone::{colour_of, figure_text, in_part_tone, mark_of, marked, sign_of, tone_named, tone_of, value_text};
use crate::{Measure, Sizes};

/// The pixels of an item's icon, or None while it is not there.
pub type Icons<'a> = &'a dyn Fn(i64) -> Option<Arc<Pixels<4>>>;

/// Turns a plugin's parts into the lines of a card, and draws them.
pub struct Cards<'a> {
    pub(crate) sizes: Sizes,
    pub(crate) measure: Measure<'a>,
    /// The time of day, in seconds since 1970, from which ages are counted.
    wall: f64,
    zone: Zone<'a>,
    /// Asked while a table's row is drawn, so only about items that show. Without it icons are off, and a table with items is drawn as one without.
    pub(crate) icon: Option<Icons<'a>>,
    pub(crate) body: Font,
    pub(crate) caption: Font,
    pub(crate) label: Font,
    mono: Font,
    small: Font,
    figure: Font,
    chip: Font,
    /// The widest that a line may be.
    pub(crate) inner: f64,
}

/// One line of a card's body as it is laid out.
#[derive(Debug, Clone, PartialEq)]
pub struct CardLine {
    /// How many of the cap's lines it counts as.
    pub units: usize,
    pub height: f64,
    /// The width that it needs.
    pub width: f64,
    /// Whether a part begins with it, with the gap between parts above.
    pub starts: bool,
    /// How many of the plugins' buttons it has.
    pub buttons: usize,
    /// The numbers of the card's parts that it draws, from 0: two for two stats side by side.
    pub of: Vec<usize>,
    pub(crate) what: What,
}

/// What is drawn in a line.
#[derive(Debug, Clone, PartialEq)]
pub(crate) enum What {
    Pieces(Vec<Piece>),
    Pair { label: Vec<Piece>, value: Vec<Piece>, value_width: f64 },
    Stats { columns: Vec<Stat>, marked: bool },
    Progress { label: String, colour: Colour, text: String, filled: Colour, fraction: Option<f64> },
    Notice { lines: Vec<String>, mark: &'static str, mark_width: f64, colour: Colour },
    TableRow(TableRow),
}

#[derive(Debug, Clone, PartialEq)]
pub(crate) struct Stat {
    label: String,
    figure: String,
    unit: String,
    colour: Colour,
    width: f64,
}

/// Where a line is drawn: its left edge, its top, its width, how many of the plugins' buttons are left, and whose they are.
#[derive(Clone, Copy)]
pub(crate) struct At<'a> {
    pub x: f64,
    pub y: f64,
    pub width: f64,
    pub budget: usize,
    pub plugin: &'a str,
}

impl At<'_> {
    pub fn room(&self, x: f64, height: f64, most: f64) -> Room<'_> {
        Room { x, y: self.y, height, most: Some(most), cell: false, budget: self.budget, plugin: self.plugin }
    }
}

impl CardLine {
    pub(crate) fn new(units: usize, height: f64, width: f64, starts: bool, buttons: usize, what: What) -> Self {
        Self { units, height, width, starts, buttons, of: Vec::new(), what }
    }
}

impl<'a> Cards<'a> {
    pub fn new(sizes: Sizes, measure: Measure<'a>, wall: f64, zone: Zone<'a>, icon: Option<Icons<'a>>) -> Self {
        let font = |step| sizes.font(step);
        let (body, mono, caption, label) = (font(Step::Body), font(Step::Mono), font(Step::Caption), font(Step::Label));
        let (small, figure, chip) = (font(Step::Small), font(Step::Figure), font(Step::Chip));
        let inner = sizes.card_most - 2.0 * sizes.card_side;
        Self { sizes, measure, wall, zone, icon, body, caption, label, mono, small, figure, chip, inner }
    }

    pub(crate) fn line(&self, pieces: Vec<Piece>, font: Font, starts: bool) -> CardLine {
        let buttons = buttons_in(&pieces);
        CardLine::new(1, self.line_height(&font, buttons), self.pieces_width(&pieces), starts, buttons, What::Pieces(pieces))
    }

    /// A line's height: the font's, and with a button at least what can be clicked.
    fn line_height(&self, font: &Font, buttons: usize) -> f64 {
        if buttons > 0 { font.line.max(self.sizes.hit) } else { font.line }
    }

    /// A value as one piece, in this tone and with this mark.
    pub(crate) fn value_piece(&self, value: &Shown, (tone, mark): (Tone, &'static str), font: Font) -> Piece {
        let tone = tone_of(tone, value.strength);
        let text = value_text(value, self.wall, self.zone);
        if let Some(button) = &value.button {
            return Piece { click: Some(button.id.clone()), ..Piece::new(text, font, ink(Named::Lantern)) };
        }
        let text = marked(mark_of(tone, mark), &text);
        if value.chip {
            let (fill, colour) = chip_inks(tone, u8::try_from(value.strength).unwrap_or(3));
            return Piece { fill: Some(fill), ..Piece::new(text, self.chip, colour) };
        }
        Piece::new(text, font, colour_of(tone, None))
    }

    /// The card's lines, part by part. Rows one after another read as one list, so no gap between parts opens between them (a gap for each row would cost
    /// a card of rows half its room).
    pub fn lines(&self, parts: &[Part]) -> Vec<CardLine> {
        let mut found: Vec<CardLine> = Vec::new();
        let mut stats: Vec<(&str, &Shown, Tone)> = Vec::new();
        let mut after_row = false;
        let add_stats = |found: &mut Vec<CardLine>, stats: &mut Vec<_>, at: usize| {
            if !stats.is_empty() {
                found.push(CardLine { of: (at - stats.len()..at).collect(), ..self.stats(stats) });
                stats.clear();
            }
        };
        for (at, part) in parts.iter().enumerate() {
            if let PartKind::Stat { label, value } = &part.kind {
                if stats.len() == 2 {
                    add_stats(&mut found, &mut stats, at);
                }
                stats.push((label, value, tone_named(part.tone)));
                after_row = false;
                continue;
            }
            add_stats(&mut found, &mut stats, at);
            let is_row = matches!(part.kind, PartKind::Row { .. });
            found.extend(self.part(part).into_iter().map(|line| CardLine { starts: line.starts && !(is_row && after_row), of: vec![at], ..line }));
            after_row = is_row;
        }
        add_stats(&mut found, &mut stats, parts.len());
        found
    }

    /// What shows a whole part's tone before its heading: its mark, or its word, smaller; nothing for neutral.
    fn sign(&self, tone: Tone) -> Option<Piece> {
        let (sign, font) = (sign_of(tone), if tone.look().mark.is_some() { self.label } else { self.caption });
        (!sign.is_empty()).then(|| Piece::new(sign, font, colour_of(tone, None)))
    }

    /// A part's heading: in its tone after the sign, or in `colour` when it has no tone.
    pub(crate) fn heading(&self, text: &str, font: Font, colour: Colour, tone: Tone) -> Vec<Piece> {
        let colour = if tone == Tone::Neutral { colour } else { colour_of(tone, None) };
        self.sign(tone).into_iter().chain([Piece::new(text, font, colour)]).collect()
    }

    fn part(&self, part: &Part) -> Vec<CardLine> {
        let tone = tone_named(part.tone);
        match &part.kind {
            PartKind::Row { pieces, mono, mark, colour, wrap } => {
                let font = if *mono { self.mono } else { self.body };
                let colour = colour_of(tone, colour.as_deref());
                let mark = mark_of(tone, mark);
                let mark = (!mark.is_empty()).then(|| Piece::new(mark, font, colour));
                let given = pieces.iter().map(|piece| match piece {
                    Given::Button { button, id } => Piece { click: Some(id.clone()), ..Piece::new(button, font, ink(Named::Lantern)) },
                    Given::Text(text) => Piece::new(text, font, colour),
                });
                let pieces: Vec<Piece> = mark.into_iter().chain(given).collect();
                if *wrap && self.pieces_width(&pieces) > self.inner {
                    let lines = self.wrapped(&pieces).into_iter().enumerate();
                    return lines.map(|(number, line)| CardLine { width: self.inner, ..self.line(line, font, number == 0) }).collect();
                }
                vec![self.line(pieces, font, true)]
            }
            PartKind::Pairs(pairs) => pairs.iter().enumerate().map(|(number, pair)| self.pair(pair, number == 0, tone)).collect(),
            PartKind::Stat { label, value } => vec![self.stats(&[(label, value, tone)])],
            PartKind::Progress { label, fraction, text } => vec![self.progress(label, text.as_deref().unwrap_or(""), fraction.map(|fraction| fraction.value()), tone)],
            PartKind::Notice { text } => vec![self.notice(text, tone)],
            PartKind::Table(table) => self.table(table, tone),
            PartKind::Section { title, parts, folded } => {
                let heading = self.line(self.heading(title, self.label, ink(Named::Vellum), tone), self.label, true);
                let inner = if *folded { Vec::new() } else { self.lines(parts) };
                [heading].into_iter().chain(inner).collect()
            }
            PartKind::Chart(_) => vec![self.line(self.heading("Open the web page for the chart", self.caption, ink(Named::Lichen), tone), self.caption, true)],
            PartKind::Chips { .. } | PartKind::Input { .. } => Vec::new(), // not drawn on the overlay
        }
    }

    /// A label and its value. In toned pairs the sign is before the first label, and a value with no tone of its own is in the pairs' tone. A value too
    /// wide for the card leaves room for the label's "…", and for the sign before it.
    fn pair(&self, pair: &Pair, starts: bool, tone: Tone) -> CardLine {
        let sign = if starts { self.sign(tone) } else { None };
        let with_sign = |text: &str| -> Vec<Piece> { sign.iter().cloned().chain([Piece::new(text, self.body, ink(Named::Lichen))]).collect() };
        let label = with_sign(&pair.label);
        let value = vec![self.value_piece(&pair.value, in_part_tone(&pair.value, tone, false), self.body)];
        let buttons = buttons_in(&value);
        let label_width = self.pieces_width(&label);
        let value_width = self.pieces_width(&value);
        let line_width = label_width + self.sizes.column_gap + value_width;
        let least = label_width.min(self.pieces_width(&with_sign(MORE)));
        let value_width = value_width.min(self.inner - self.sizes.column_gap - least);
        CardLine::new(1, self.line_height(&self.body, buttons), line_width, starts, buttons, What::Pair { label, value, value_width })
    }

    /// One or two stats side by side: label (caption, Lichen), figure (figure step) and unit (caption, Moss). A figure is in its stat's tone unless it has
    /// its own. Where the stat's tone adds a mark, the line asks for room for its wider stat twice, since each gets half, and a unit with no room left is
    /// cut.
    fn stats(&self, stats: &[(&str, &Shown, Tone)]) -> CardLine {
        let mut any_marked = false; // whether a mark is there only for its stat's tone
        let mut columns = Vec::new();
        for &(label, value, part) in stats {
            let (tone, mark) = in_part_tone(value, part, true);
            let of_part = part != Tone::Neutral && tone_named(value.tone) == Tone::Neutral;
            let tone = tone_of(tone, value.strength);
            let mark = mark_of(tone, mark);
            let figure = marked(mark, &figure_text(value, self.wall, self.zone));
            let unit = value.unit.clone().unwrap_or_default();
            let beside = if unit.is_empty() { 0.0 } else { self.sizes.column_gap / 2.0 + width(self.measure, &unit, &self.caption) };
            let w = width(self.measure, label, &self.caption).max(width(self.measure, &figure, &self.figure) + beside);
            any_marked |= !mark.is_empty() && of_part && value.mark == "auto";
            columns.push(Stat { label: label.to_string(), figure, unit, colour: colour_of(tone, None), width: w });
        }
        let widest = columns.iter().map(|column| column.width).fold(0.0, f64::max);
        let needed = if any_marked { columns.len() as f64 * widest } else { python::sum(columns.iter().map(|column| column.width)) };
        let line_width = needed + self.sizes.column_gap * columns.len().saturating_sub(1) as f64;
        CardLine::new(2, self.caption.line + self.figure.line, line_width, true, 0, What::Stats { columns, marked: any_marked })
    }

    /// A label and a bar: the label, after the tone's mark, and the filled part in the part's tone.
    fn progress(&self, label: &str, text: &str, fraction: Option<f64>, tone: Tone) -> CardLine {
        let label = marked(mark_of(tone, "auto"), label);
        let toned = colour_of(tone, None);
        let (colour, filled) = if tone == Tone::Neutral { (ink(Named::Vellum), ink(Named::Lantern)) } else { (toned, toned) };
        let line_width = width(self.measure, &label, &self.caption) + self.sizes.column_gap + width(self.measure, text, &self.caption);
        let height = self.caption.line + self.sizes.track + 2.0 * self.sizes.u;
        CardLine::new(1, height, line_width, true, 0, What::Progress { label, colour, text: text.to_string(), filled, fraction })
    }

    /// A notice part inside a card: a stripe in its tone, its own mark (none for info), the text wrapped to 3 lines.
    fn notice(&self, text: &str, tone: Tone) -> CardLine {
        let mark = mark_of(tone, "auto");
        let mark_width = if mark.is_empty() { 0.0 } else { width(self.measure, &format!("{mark} "), &self.small) };
        let room = self.inner - self.sizes.stripe - self.sizes.notice_h - mark_width;
        let lines = wrap(self.measure, text, &self.small, room, NOTICE_LINES);
        let height = lines.len() as f64 * self.small.line + 2.0 * self.sizes.notice_v / 2.0;
        let widest = lines.iter().map(|line| width(self.measure, line, &self.small)).fold(0.0, f64::max);
        let line_width = self.sizes.stripe + self.sizes.notice_h + mark_width + widest;
        CardLine::new(lines.len(), height, line_width, true, 0, What::Notice { lines, mark, mark_width, colour: colour_of(tone, None) })
    }

    /// The line's shapes, and how many of the plugins' buttons it used.
    pub(crate) fn draw(&self, line: &CardLine, at: At) -> (Drawn, usize) {
        match &line.what {
            What::Pieces(pieces) => self.draw_pieces(&self.fitted(pieces, at.width), &at.room(at.x, line.height, at.width)),
            What::Pair { label, value, value_width } => {
                let most = (at.width - value_width - self.sizes.column_gap).max(0.0);
                let (mut shapes, _) = self.draw_pieces(label, &Room { budget: 0, ..at.room(at.x, line.height, most) });
                let (more, used) = self.draw_pieces(value, &at.room(at.x + (at.width - value_width).max(0.0), line.height, value_width.min(at.width)));
                shapes.append(more);
                (shapes, used)
            }
            What::Stats { columns, marked } => (self.draw_stats(columns, *marked, at), 0),
            What::Progress { label, colour, text, filled, fraction } => {
                let text_width = width(self.measure, text, &self.caption);
                let label = cut(self.measure, label, &self.caption, (at.width - text_width - self.sizes.column_gap).max(0.0));
                let mut shapes = Drawn::default();
                shapes.push(self.caption.text(at.x, at.y, label, *colour));
                if !text.is_empty() {
                    shapes.push(self.caption.text(at.x + at.width - text_width, at.y, text.as_str(), ink(Named::Lichen)));
                }
                let (top, round) = (at.y + self.caption.line + self.sizes.u, self.sizes.track / 2.0);
                let bar = |width, fill| RoundedBox { fill: Some(fill), large: round, small: round, ..RoundedBox::new(at.x, top, width, self.sizes.track) };
                shapes.push(bar(at.width, ink(Named::Bark)));
                if let Some(fraction) = fraction.filter(|&fraction| fraction > 0.0) {
                    shapes.push(bar(at.width * fraction, *filled));
                }
                (shapes, 0)
            }
            What::Notice { lines, mark, mark_width, colour } => {
                let mut shapes = Drawn::default();
                shapes.push(RoundedBox { fill: Some(*colour), ..RoundedBox::new(at.x, at.y, self.sizes.stripe, line.height) });
                let left = at.x + self.sizes.stripe + self.sizes.notice_h;
                let top = at.y + self.sizes.notice_v / 2.0;
                if !mark.is_empty() {
                    shapes.push(self.small.text(left, top, *mark, *colour));
                }
                for (number, words) in lines.iter().enumerate() {
                    let words = cut(self.measure, words, &self.small, (at.x + at.width - left - mark_width).max(0.0));
                    shapes.push(self.small.text(left + mark_width, top + number as f64 * self.small.line, words, ink(Named::Vellum)));
                }
                (shapes, 0)
            }
            What::TableRow(row) => self.draw_row(row, line.height, at),
        }
    }

    fn draw_stats(&self, columns: &[Stat], marked: bool, at: At) -> Drawn {
        let mut shapes = Drawn::default();
        let count = columns.len() as f64;
        let each = (at.width - self.sizes.column_gap * (count - 1.0)) / count;
        for (number, Stat { label, figure, unit, colour, .. }) in columns.iter().enumerate() {
            let left = at.x + number as f64 * (each + self.sizes.column_gap);
            let lower = at.y + self.caption.line;
            shapes.push(self.caption.text(left, at.y, cut(self.measure, label, &self.caption, each), ink(Named::Lichen)));
            let shown = cut(self.measure, figure, &self.figure, each);
            shapes.push(self.figure.text(left, lower, shown.as_str(), *colour));
            if unit.is_empty() {
                continue;
            }
            let after = left + width(self.measure, &shown, &self.figure) + self.sizes.column_gap / 2.0;
            let mut unit = unit.clone();
            if marked {
                unit = cut(self.measure, &unit, &self.caption, (left + each - after).max(0.0));
                if after + width(self.measure, &unit, &self.caption) > left + each + 1e-6 {
                    continue; // not even the "…" fits
                }
            }
            shapes.push(self.caption.text_in(after, lower, unit, ink(Named::Moss), self.figure.line));
        }
        shapes
    }
}
