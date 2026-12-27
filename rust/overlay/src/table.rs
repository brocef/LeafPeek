//! A table on a card. Follows `_table` and what it uses in the class `Cards` of `leafpeek/host/overlay_layout.py`.

use std::collections::BTreeMap;

use look::{Named, Tone};
use system::{Action, Button, Picture, Shape};
use types::ui::{Table, TableRow as GivenRow};

use crate::cards::{At, CardLine, Cards, What};
use crate::ink::ink;
use crate::pieces::{Piece, Room, buttons_in};
use crate::sizes::MORE;
use crate::tone::{colour_of, in_part_tone, mark_of, tone_named};

/// Rows of a table that the overlay shows.
const TABLE_ROWS: usize = 8;

/// The titles or the cells of one row, laid out.
#[derive(Debug, Clone, PartialEq)]
pub(crate) struct TableRow {
    cells: Vec<Cell>,
    /// Whether these are the titles, which are never cut to a cell's room and have no buttons.
    titles: bool,
    /// The id of a row that can be clicked: it is one button.
    id: Option<String>,
}

#[derive(Debug, Clone, PartialEq)]
struct Cell {
    pieces: Vec<Piece>,
    /// Its column's width.
    width: f64,
    /// What an item's icon has before the pieces; 0 when the column has no icons.
    place: f64,
    item: Option<i64>,
}

/// The room that each column with items keeps for an icon before every cell, by the column's number.
type Places = BTreeMap<usize, f64>;

impl Cards<'_> {
    pub(crate) fn table(&self, table: &Table, tone: Tone) -> Vec<CardLine> {
        let mut found: Vec<CardLine> = Vec::new();
        let (lichen, gap) = (ink(Named::Lichen), self.sizes.column_gap);
        let mut tone = tone;
        if let Some(title) = table.title.as_ref().filter(|title| !title.is_empty()) {
            found.push(self.line(self.heading(title, self.label, ink(Named::Vellum), tone), self.label, true));
            tone = Tone::Neutral; // it is shown now: with no title, the column titles are the table's heading
        }
        let mut titles: Vec<Vec<Piece>> = (0..)
            .zip(&table.columns)
            .map(|(number, title)| match (number, tone) {
                (0, _) => self.heading(title, self.caption, lichen, tone),
                (_, Tone::Neutral) => vec![Piece::new(title, self.caption, lichen)],
                _ => vec![Piece::new(title, self.caption, colour_of(tone, None))],
            })
            .collect();
        let shown = table.rows.get(..TABLE_ROWS).unwrap_or(&table.rows);
        let cells: Vec<Vec<Vec<Piece>>> = shown.iter().map(|row| self.cells(row)).collect();
        // Every given row counts, not only those shown, so that names stay where they are when the rows change places.
        let items = table.rows.iter().flat_map(|row| row.cells.iter().enumerate()).filter(|(_, cell)| cell.item.is_some());
        let mut places: Places = items.filter(|_| self.icon.is_some()).map(|(number, _)| (number, self.sizes.icon + gap / 2.0)).collect();
        let whole = |widths: &[f64]| python::sum(widths.iter().copied()) + gap * widths.len().saturating_sub(1) as f64;
        let too_wide = |widths: &[f64]| whole(widths) > self.inner + 1e-6;
        let mut widths = self.column_widths(&titles, &cells, &places);
        if !places.is_empty() && too_wide(&widths) {
            places.clear(); // so many columns that the icons' places would push the last out of the card: names alone
            widths = self.column_widths(&titles, &cells, &places);
        }
        if tone != Tone::Neutral && too_wide(&widths) {
            // So many columns that the sign beside them would push the last out of the card: it gets a line of its own.
            if let Some(first) = titles.first_mut() {
                let title = first.split_off(first.len().saturating_sub(1));
                let sign = std::mem::replace(first, title);
                found.push(self.line(sign, self.caption, found.is_empty()));
            }
            widths = self.column_widths(&titles, &cells, &places);
        }
        let row_width = whole(&widths);
        if titles.iter().flatten().any(|piece| !piece.text.is_empty()) {
            let cells = titles.into_iter().zip(&widths).map(|(pieces, &width)| Cell { pieces, width, place: 0.0, item: None }).collect();
            found.push(CardLine::new(1, self.caption.line, row_width, found.is_empty(), 0, What::TableRow(TableRow { cells, titles: true, id: None })));
        }
        if let Some(empty) = table.empty.as_ref().filter(|empty| !empty.is_empty() && table.rows.is_empty()) {
            found.push(self.line(vec![Piece::new(empty, self.body, lichen)], self.body, found.is_empty()));
        }
        for (row, pieces_of) in shown.iter().zip(cells) {
            let inner = pieces_of.iter().map(|pieces| buttons_in(pieces)).sum::<usize>();
            let clicked = row.id.is_some() || inner > 0;
            let height = self.body.line.max(if clicked { self.sizes.hit } else { 0.0 }).max(if places.is_empty() { 0.0 } else { self.sizes.icon });
            let cells = (0..).zip(pieces_of).zip(widths.iter().zip(&row.cells));
            let cells = cells.map(|((number, pieces), (&width, given))| Cell { pieces, width, place: places.get(&number).copied().unwrap_or(0.0), item: given.item }).collect();
            let buttons = if row.id.is_some() { 1 } else { inner };
            found.push(CardLine::new(1, height, row_width, found.is_empty(), buttons, What::TableRow(TableRow { cells, titles: false, id: row.id.clone() })));
        }
        let hidden = table.total.unwrap_or(table.rows.len() as i64) - shown.len() as i64;
        if hidden > 0 {
            found.push(self.line(vec![Piece::new(format!("{hidden} more rows"), self.caption, lichen)], self.caption, found.is_empty()));
        }
        found
    }

    /// A table row's cells, each in the row's tone unless it has its own, with the row's mark as a piece before the first. A row with an id is one
    /// button, so a button in its cells is plain text.
    fn cells(&self, row: &GivenRow) -> Vec<Vec<Piece>> {
        let tone = tone_named(row.tone);
        let mark = mark_of(tone, "auto");
        let mut mark = (!mark.is_empty()).then(|| Piece::new(mark, self.body, colour_of(tone, None)));
        let cell = |cell| {
            let mut piece = self.value_piece(cell, in_part_tone(cell, tone, false), self.body);
            piece.click = piece.click.filter(|_| row.id.is_none());
            mark.take().into_iter().chain([piece]).collect()
        };
        row.cells.iter().map(cell).collect()
    }

    /// Each column's width: that of its widest title or cell. Where the table would be wider than a card's widest line, the widest columns give up room
    /// first, and their texts are cut. A column with a button keeps the button whole until the others are down to a "…"; every column keeps room for its
    /// "…", after the table's sign or the row's mark in the first. The room for icons is never given up.
    fn column_widths(&self, titles: &[Vec<Piece>], rows: &[Vec<Vec<Piece>>], places: &Places) -> Vec<f64> {
        // The width with "…" in the place of the last piece.
        let cut_down = |pieces: &[Piece], font| {
            let sign = Piece::new(MORE, font, ink(Named::Lichen));
            self.pieces_width(pieces.iter().take(pieces.len().saturating_sub(1)).chain([&sign]))
        };
        let mut widths: Vec<f64> = titles.iter().map(|pieces| self.pieces_width(pieces)).collect();
        let mut least: Vec<f64> = widths.iter().zip(titles).map(|(w, pieces)| w.min(cut_down(pieces, self.caption))).collect();
        let mut whole = least.clone(); // `least`, with the buttons whole
        for cells in rows {
            let columns = widths.iter_mut().zip(&mut least).zip(&mut whole);
            for ((number, pieces), ((width, least), whole)) in cells.iter().enumerate().zip(columns) {
                let Some(last) = pieces.last() else { continue };
                let place = places.get(&number).copied().unwrap_or(0.0);
                let w = place + self.pieces_width(pieces);
                let cut_down = w.min(place + cut_down(pieces, last.font));
                *width = width.max(w);
                *least = least.max(cut_down);
                *whole = whole.max(if last.click.is_some() { w } else { cut_down });
            }
        }
        let room = self.inner - self.sizes.column_gap * (widths.len() as f64 - 1.0);
        narrowed(&widths, &narrowed(&whole, &least, room), room)
    }

    pub(crate) fn draw_row(&self, row: &TableRow, height: f64, at: At) -> (Vec<Shape>, usize) {
        let (mut drawn, mut used, mut x): (Vec<Shape>, usize, f64) = (Vec::new(), 0, at.x);
        for cell in &row.cells {
            if let Some(item) = cell.item.filter(|_| cell.place > 0.0) {
                drawn.extend(self.icon_shape(item, x, at.y, height));
            }
            let budget = if row.titles { 0 } else { at.budget - used };
            let (more, took) = self.draw_pieces(&cell.pieces, &Room { cell: !row.titles, budget, ..at.room(x + cell.place, height, cell.width - cell.place) });
            drawn.extend(more);
            used += took;
            x += cell.width + self.sizes.column_gap;
        }
        let Some(id) = row.id.as_ref().filter(|_| at.budget > 0) else { return (drawn, used) };
        let text = row.cells.iter().flat_map(|cell| &cell.pieces).map(|piece| piece.text.as_str()).collect::<Vec<_>>().join(" ");
        let action = Action::Click { plugin: at.plugin.to_string(), id: id.clone() };
        let body = self.body;
        (vec![Button { size: body.size, face: body.face, weight: body.weight, drawn, ..Button::new(at.x, at.y, at.width, height, text, action) }.into()], 1)
    }

    /// An item's icon in the middle of its place, whose left edge is at x in a row at y; nothing while it is not there.
    fn icon_shape(&self, item: i64, x: f64, y: f64, height: f64) -> Option<Shape> {
        let pixels = self.icon.and_then(|icon| icon(item))?;
        let (rows, columns) = (pixels.height() as f64, pixels.width() as f64);
        let side = self.sizes.icon;
        let larger = (side / rows.max(columns)).min(self.sizes.u); // than its own pixels; never beyond the size at which the game shows it
        let (w, h) = ((columns * larger).round_ties_even().max(1.0), (rows * larger).round_ties_even().max(1.0));
        // On whole pixels of the picture, so that it is not blurred by lying between them.
        Some(Picture::new((x + (side - w) / 2.0 + 0.5).floor(), (y + (height - h) / 2.0 + 0.5).floor(), w, h, pixels).into())
    }
}

/// The widths, the widest made narrower until all fit in `room`: none passes one common width, but none goes below its own `least` (a sum of `least`
/// over `room` stays over it).
fn narrowed(widths: &[f64], least: &[f64], room: f64) -> Vec<f64> {
    if python::sum(widths.iter().copied()) <= room {
        return widths.to_vec();
    }
    let at_most = |most: f64| widths.iter().zip(least).map(move |(w, least)| w.min(most).max(*least));
    let (mut low, mut high) = (0.0, widths.iter().copied().fold(0.0, f64::max)); // the common width: the largest that fits
    for _ in 0..40 {
        let most = (low + high) / 2.0;
        if python::sum(at_most(most)) <= room { low = most } else { high = most }
    }
    at_most(low).collect()
}
