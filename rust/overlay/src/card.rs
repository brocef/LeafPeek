//! A plugin's card: its title bar, its lines within a number of them, "N more" and "Fewer", and scrolling. Follows "cards" in
//! `leafpeek/host/overlay_layout.py`.

use std::collections::BTreeSet;

use look::{Corners, Named, Step};
use system::{Action, Drag, ScrollArea, Shape, Wheel};
use types::ui::Part;

use crate::buttons::{button_width, drawn_button, foot_height, leaf_button};
use crate::cards::{At, CardLine, Cards};
use crate::ink::{bordered_glass, ink};
use crate::sign::{SIGN, named};
use crate::sizes::{cut, width};
use crate::{Measure, Rect, Sizes};

const CHEVRON_OPEN: &str = "▾";
const CHEVRON_FOLDED: &str = "▸";

/// A plugin's card, laid out but not placed.
#[derive(Debug, Clone, PartialEq)]
pub struct Card {
    /// The plugin's name.
    pub name: String,
    pub title: String,
    /// It did not come with LeafPeek: its title bar begins with the sign.
    pub from_file: bool,
    pub lines: Vec<CardLine>,
    /// From the widest line, within the bounds.
    pub width: f64,
}

/// How an open card is drawn. Placement decides the first three, and opens "N more" only for a card with more lines than it shows closed there, so
/// "Fewer" is never drawn with nothing to fold.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct CardView {
    /// The most lines, by their units. With "N more" open these are the lines that fit below the card's place.
    pub cap: usize,
    pub folded: bool,
    pub more_open: bool,
    /// The first line shown, when the card can scroll: one whose "N more" is open and whose lines still do not all fit.
    pub scroll: Option<usize>,
}

/// The lines that are in view.
struct InView<'a> {
    lines: &'a [CardLine],
    /// The number of the first of them.
    first: usize,
    /// How far the card scrolls; 0 where it does not.
    most: usize,
}

impl Card {
    pub fn new(name: &str, title: &str, from_file: bool, parts: &[Part], cards: &Cards) -> Self {
        let (lines, sizes) = (cards.lines(parts), &cards.sizes);
        let title_width = sign_width(from_file, cards) + width(cards.measure, title, &cards.label) + width(cards.measure, CHEVRON_OPEN, &cards.label) + sizes.column_gap;
        let widest = lines.iter().map(|line| line.width).fold(title_width, f64::max);
        let width = (widest + 2.0 * sizes.card_side).max(sizes.card_least).min(sizes.card_most);
        Self { name: name.to_string(), title: title.to_string(), from_file, lines, width }
    }

    pub fn units(&self) -> usize {
        self.lines.iter().map(|line| line.units).sum()
    }

    /// The lines within the cap, at least one, and how many lines (by the cap's count) are left out.
    pub fn shown_lines(&self, cap: usize) -> (&[CardLine], usize) {
        let (mut count, mut used) = (0, 0);
        for line in &self.lines {
            if used + line.units > cap && count > 0 {
                break;
            }
            count += 1;
            used += line.units;
        }
        (self.lines.get(..count).unwrap_or(&self.lines), self.units() - used)
    }

    /// The card's height with its lines cut at `cap`.
    pub fn height(&self, sizes: &Sizes, cap: usize, folded: bool, more_open: bool) -> f64 {
        if folded || self.lines.is_empty() {
            return sizes.bar;
        }
        let (shown, hidden) = self.shown_lines(cap);
        let mut height = sizes.bar + sizes.body_top + sizes.body_bottom;
        for (number, line) in shown.iter().enumerate() {
            height += line.height + if number > 0 { gap_above(line, sizes) } else { 0.0 };
        }
        if hidden > 0 || more_open {
            height += sizes.part_gap + foot_height(sizes);
        }
        height
    }

    /// For a card with "N more" open at `cap`: the first line shown from position `at`, how many whole lines are shown, and the last position, from which
    /// the lines in view reach the card's last one. They have the height of the body that the cap shows; from the first, whole lines are taken while they
    /// fit, at least one.
    pub fn scroll_window(&self, sizes: &Sizes, cap: usize, at: usize) -> (usize, usize, usize) {
        let room = body_height(self.shown_lines(cap).0, sizes) + 1e-6;
        let Some(last) = self.lines.last() else { return (0, 0, 0) };
        let (mut most, mut height, mut below) = (self.lines.len() - 1, last.height, last);
        for line in self.lines.iter().rev().skip(1) {
            let more = line.height + gap_above(below, sizes);
            if height + more > room {
                break;
            }
            (height, below) = (height + more, line);
            most -= 1;
        }
        let first = at.min(most);
        let (mut count, mut height) = (0, 0.0);
        for line in self.lines.iter().skip(first) {
            let more = if count == 0 { line.height } else { line.height + gap_above(line, sizes) };
            if count > 0 && height + more > room {
                break;
            }
            height += more;
            count += 1;
        }
        (first, count, most)
    }

    /// The lines that an open card draws.
    fn in_view(&self, sizes: &Sizes, view: &CardView) -> InView<'_> {
        if let Some(at) = view.scroll.filter(|_| view.more_open) {
            let (first, count, most) = self.scroll_window(sizes, view.cap, at);
            if most > 0 {
                return InView { lines: self.lines.get(first..first + count).unwrap_or(&[]), first, most };
            }
        }
        InView { lines: self.shown_lines(view.cap).0, first: 0, most: 0 }
    }

    /// The numbers of the parts of which an open card draws every line, and not only what "N more" would show.
    pub fn parts_in_sight(&self, sizes: &Sizes, view: &CardView) -> BTreeSet<usize> {
        let InView { lines, first, .. } = self.in_view(sizes, view);
        let seen = first..first + lines.len();
        let hidden: BTreeSet<usize> = self.lines.iter().enumerate().filter(|(number, _)| !seen.contains(number)).flat_map(|(_, line)| line.of.iter().copied()).collect();
        lines.iter().flat_map(|line| line.of.iter().copied()).filter(|part| !hidden.contains(part)).collect()
    }

    /// The card's one surface, its title bar (a button that folds it, and drags it), and its lines within the cap with "N more" or "Fewer". Gives the
    /// shapes and how many of the plugins' buttons it used, of `budget`.
    ///
    /// A card that scrolls shows some of its lines from the scroll position, at the same height, with its place in them, Up and Down at its foot, and a
    /// `ScrollArea` over its body that takes the wheel. Up and Down are LeafPeek's own buttons, not among the plugins'.
    pub fn shapes(&self, cards: &Cards, rect: Rect, view: &CardView, budget: usize, drag: Option<Drag>) -> (Vec<Shape>, usize) {
        let (sizes, measure, label) = (&cards.sizes, cards.measure, cards.label);
        let mut shapes: Vec<Shape> = vec![bordered_glass(rect, sizes.corners(Corners::Surface), sizes).into()];
        let chevron = if view.folded { CHEVRON_FOLDED } else { CHEVRON_OPEN };
        let chevron_width = width(measure, chevron, &label);
        let inner = rect.width - 2.0 * sizes.card_side;
        let sign = sign_width(self.from_file, cards);
        let title = cut(measure, &self.title, &label, (inner - sign - chevron_width - sizes.column_gap / 2.0).max(0.0));
        let mut drawn = vec![
            label.text_in(rect.x + sizes.card_side + sign, rect.y, title, ink(Named::Vellum), sizes.bar).into(),
            label.text_in(rect.right() - sizes.card_side - chevron_width, rect.y, chevron, ink(Named::Lichen), sizes.bar).into(),
        ];
        if self.from_file {
            drawn.push(cards.caption.text_in(rect.x + sizes.card_side, rect.y, SIGN, ink(Named::Lichen), sizes.bar).into());
        }
        let bar = drawn_button(Rect { height: sizes.bar, ..rect }, &named(&self.title, self.from_file), Action::Fold(self.name.clone()), &label, drawn);
        shapes.push(system::Button { drag, ..bar }.into());
        if view.folded || self.lines.is_empty() {
            return (shapes, 0);
        }
        let (body, hidden) = self.shown_lines(view.cap);
        let top = rect.y + sizes.bar + sizes.body_top;
        let shown = self.in_view(sizes, view);
        let (mut y, x, mut used) = (top, rect.x + sizes.card_side, 0);
        for (number, line) in shown.lines.iter().enumerate() {
            if number > 0 {
                y += gap_above(line, sizes);
            }
            let (drawn, took) = cards.draw(line, At { x, y, width: inner, budget: budget - used, plugin: &self.name });
            shapes.extend(drawn.into_shapes());
            used += took;
            y += line.height;
        }
        if hidden > 0 || view.more_open {
            let caption = sizes.font(Step::Caption);
            let text = if view.more_open { "Fewer ▴".to_string() } else { format!("{hidden} more ▾") };
            let w = button_width(sizes, measure, &text, &caption);
            if shown.most > 0 {
                // The foot stays where the body that the cap shows ends, whichever lines are in view.
                y = top + body_height(body, sizes) + sizes.part_gap;
                let wheel = Wheel { card: self.name.clone(), most: shown.most };
                shapes.insert(1, ScrollArea { x: rect.x, y: rect.y + sizes.bar, width: rect.width, height: rect.height - sizes.bar, wheel }.into());
                shapes.extend(self.scroll_foot(sizes, measure, rect, (x + w, y), &shown));
            } else {
                y += sizes.part_gap;
            }
            let place = Rect::new(x, y, w, foot_height(sizes));
            shapes.push(leaf_button(sizes, measure, place, &text, Action::MoreOrFewer(self.name.clone()), &caption, ink(Named::Lantern)).into());
        }
        (shapes, used)
    }

    /// A scrolling card's foot after "Fewer ▴", which ends at `left`: its place in its lines, then Up and Down at the right end, whose places depend only
    /// on the card's rectangle, so that neither moves under the mouse.
    fn scroll_foot(&self, sizes: &Sizes, measure: Measure, rect: Rect, (left, y): (f64, f64), shown: &InView) -> Vec<Shape> {
        let (caption, height, gap) = (sizes.font(Step::Caption), foot_height(sizes), sizes.column_gap / 2.0);
        let wide = |text| button_width(sizes, measure, text, &caption);
        let down_x = rect.right() - sizes.card_side - wide("Down");
        let up_x = down_x - gap - wide("Up");
        let place = format!("Lines {}–{} of {}", shown.first + 1, shown.first + shown.lines.len(), self.lines.len());
        let place = cut(measure, &place, &caption, (up_x - gap - (left + gap)).max(0.0));
        let button = |text, x, lines| {
            let action = Action::Scroll { card: self.name.clone(), lines, most: shown.most };
            leaf_button(sizes, measure, Rect::new(x, y, wide(text), height), text, action, &caption, ink(Named::Lantern)).into()
        };
        // A narrow card has no room for the place.
        let place = (!place.trim_matches('…').is_empty()).then(|| caption.text(left + gap, y, place, ink(Named::Lichen)).into());
        place.into_iter().chain([button("Up", up_x, -1), button("Down", down_x, 1)]).collect()
    }
}

/// The room for the sign before a card's title.
fn sign_width(from_file: bool, cards: &Cards) -> f64 {
    if from_file { width(cards.measure, SIGN, &cards.caption) + cards.sizes.column_gap / 2.0 } else { 0.0 }
}

/// The gap between parts above a line that begins one.
fn gap_above(line: &CardLine, sizes: &Sizes) -> f64 {
    if line.starts { sizes.part_gap } else { 0.0 }
}

fn body_height(lines: &[CardLine], sizes: &Sizes) -> f64 {
    python::sum(lines.iter().enumerate().map(|(number, line)| line.height + if number > 0 { gap_above(line, sizes) } else { 0.0 }))
}
