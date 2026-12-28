//! The checks of the open visit: which row a hover belongs to, what it says of it, and what the player is told. Follows `_check` and what it asks in
//! `leafpeek/plugins/market_analyzer/main.py`.

use std::collections::BTreeSet;
use std::rc::Rc;
use std::sync::Arc;

use helpers::shop_window::{PITCH, ROW_PLACE, hovered_points};
use types::protocol::{Area, State, Unread};
use types::{FromJson, Json, Object};

use super::Analyzer;
use crate::checks::{self, Check, needs_hover};
use crate::db::Answer;
use crate::hovers::{Numbers, Open, Picture, Sight, Tie, Why};
use crate::later;
use crate::rows::Row as ShopRow;
use crate::spot::Spot;
use crate::store::{Store, asked};
use crate::under_mouse::{At, Seen, codes, every_code, name_covered, not_read, numbers_unread, unread_box};
use crate::visits::{GONE, Shared};

/// Interface pixels from the top of an open description's box to its name, without the line naming a piece's maker, which is not read.
pub const ABOVE: f64 = 13.0;

pub const TO_CHECK: &str = "hover to check";
pub const NOT_READ: &str = "could not read";

/// The places of the first points of a description's box in its area: x, y, width and height.
pub fn place_of(description: &Json) -> Option<types::Place> {
    description.get("place").and_then(types::Place::from_json)
}

fn truths(value: &Json, name: &str) -> Vec<Option<bool>> {
    value.get(name).and_then(Json::list).unwrap_or_default().iter().map(Json::truth).collect()
}

/// The hovered item's description in the picture the shop was read in.
fn sight(state: &State, area: &Area, rows: usize, looked: f64) -> Open {
    let (found, shown) = (state.values.get("equipment_numbers"), state.areas.get("descriptions"));
    let Some(found) = found.filter(|found| found.visible || shown.is_some()) else { return Open::None };
    let Some(shown) = shown.filter(|_| found.visible && state.looked_at("equipment_numbers").is_some_and(|at| at >= looked)) else {
        return Open::NotSeen; // not read, or not looked at in this picture
    };
    let Some(hovered) = found.value.list().and_then(<[Json]>::first) else { return Open::None };
    let Some(place) = place_of(hovered) else { return Open::NotSeen };
    let scale = shown.scale as f64;
    let (left, top) = (shown.x / scale, shown.y / scale);
    let mouse = hovered.get("mouse").and_then(<(f64, f64)>::from_json); // missing from an older LeafPeek
    let points = mouse.map_or_else(|| hovered_points(place).map(|(x, y)| (x as f64, y as f64)).to_vec(), |mouse| vec![mouse]);
    let (x, y, width, height) = ROW_PLACE;
    let shop_scale = area.scale as f64;
    Open::Sight(Box::new(Sight {
        points: points.into_iter().map(|(across, down)| (left + across, top + down)).collect(),
        top: top + place.1 as f64 - ABOVE,
        places: (0..rows).map(|k| (area.x / shop_scale + x, area.y / shop_scale + y + k as f64 * PITCH, width, height)).collect(),
        numbers: Numbers::of(hovered),
        at_edge: hovered.get("at_edge").is_none_or(|edge| edge.truth() == Some(true)),
        exact: mouse.is_some(),
        place: (left + place.0 as f64, top + place.1 as f64),
    }))
}

impl Analyzer {
    /// Takes in the shop and the description of a new picture, once, for the checks of the open visit. They are made and kept whatever the settings show.
    pub(super) fn check(&mut self, store: &Store, state: &State, area: &Area, value: &Json) -> Answer<()> {
        let (Some(looked), Some(visit)) = (state.looked_at("player_shop"), self.visits.open.clone()) else { return Ok(()) };
        if self.checked.is_some_and(|checked| looked <= checked) {
            return Ok(());
        }
        // With no picture for longer, nobody saw what became of it
        let followed = self.followed.as_ref().is_some_and(|before| Rc::ptr_eq(before, &visit)) && self.checked.is_some_and(|checked| looked - checked < GONE);
        (self.checked, self.followed) = (Some(looked), Some(Rc::clone(&visit)));
        // Without the empty places that a description covers
        let rows: Vec<Option<ShopRow>> = value.get("rows").and_then(Json::list).unwrap_or_default().iter().take(self.slots.length).map(ShopRow::of).collect();
        let number_of_list = std::mem::replace(&mut self.list, self.slots.number);
        let lines = truths(value, "text_in_view"); // missing from an older LeafPeek
        let in_view: Option<BTreeSet<usize>> =
            (lines.len() >= rows.len()).then(|| lines.iter().take(rows.len()).enumerate().filter(|(_, whole)| **whole == Some(true)).map(|(i, _)| i).collect());
        let covered = truths(value, "covered");
        let is_plain = |i: &usize| covered.get(*i) == Some(&Some(false)) || in_view.as_ref().is_some_and(|in_view| in_view.contains(i));
        let plain = rows.iter().enumerate().filter(|(_, row)| row.is_none()).map(|(i, _)| i).filter(is_plain).collect();
        let open = sight(state, area, rows.len(), looked);
        let ties = self.places.look(&self.slots, Picture { now: looked, rows: &rows, open, in_view: in_view.clone(), plain });
        let now = self.now();
        let slots = &self.slots;
        let spots: Vec<Option<Spot>> = (0..rows.len()).map(|i| slots.spot(i)).collect();
        {
            let visit = &mut *visit.borrow_mut();
            visit.checks.see(&checks::Picture {
                rows: &rows,
                whole: slots.pages == Some(1),
                spots: &spots,
                now,
                page: slots.page.filter(|_| slots.read),
                pages: slots.pages,
                number: Some(slots.number),
                followed,
                taken: visit.taken,
            });
        }
        self.remember(store, &visit)?;
        later::follow(&mut visit.borrow_mut().checks, now);
        if self.slots.number != number_of_list {
            self.under.forget(); // what was said is of another list, or of one that was out of sight
        }
        let already = self.checked_already(&visit, state.time); // before this picture's own checks are made, as for the ties
        let had: Vec<bool> = ties.iter().map(|tie| self.had(tie)).collect();
        for (number, tie) in ties.iter().enumerate() {
            let checks = &mut visit.borrow_mut().checks;
            match (&tie.numbers.stats, tie.numbers.slots) {
                (Some(stats), Some(slots)) if tie.fits => checks.add(Check {
                    name: tie.row.name.clone(),
                    id: tie.row.id,
                    price: tie.row.price,
                    per_bundle: tie.row.per_bundle,
                    stats: stats.clone(),
                    slots,
                    improved: tie.numbers.improved,
                    gender: tie.numbers.gender.clone(),
                    type_shown: tie.numbers.type_shown.clone(),
                    read: now + number as f64 / 1000.0, // its time names a piece: no two are the same
                    sold: tie.row.sold,
                    ended: None,
                    spot: tie.spot,
                    sold_here: false,
                }),
                _ => checks.tried(&tie.row, tie.spot),
            }
        }
        later::follow(&mut visit.borrow_mut().checks, now); // a new check says more of the other rows too
        self.tell_under(state.time, &ties, &had, &state.unread, already);
        self.report = self.hover_report(looked, state);
        Ok(())
    }

    /// Whether a hover's row had its check before, and nothing spoke against it.
    fn had(&self, tie: &Tie) -> bool {
        tie.fits && self.agrees(&tie.numbers, &tie.row, tie.spot) && !self.under.spoke_against(self.check_of(&tie.row, tie.spot).as_ref())
    }

    /// Whether the row under the mouse has a check of what the description says, as far as that reads, or its piece had one in an earlier visit: the reason, and
    /// the row. None where that is not certain, or where a number of this hover spoke against that check, now or before. It is only told, and changes nothing.
    fn checked_already(&mut self, visit: &Shared, now: f64) -> Option<(Why, At)> {
        let (numbers, rows) = self.places.shown()?;
        let (at, spot) = (self.places.one_row(), self.places.unread_slot());
        self.under.follow(now, &numbers, &rows, at.as_ref().map_or(spot, |(_, spot)| Some(*spot)));
        if let Some((row, spot)) = self.places.unfit_row() {
            let check = self.check_of(&row, Some(spot));
            self.confirms(&numbers, spot, check.as_ref());
        }
        if let Some((row, spot)) = at {
            let check = self.check_of(&row, Some(spot));
            if !self.confirms(&numbers, spot, check.as_ref()) {
                return None;
            }
            let doubtful = rows.1.is_none() || self.places.perhaps_turned();
            if doubtful && !visit.borrow().checks.one_named(|name| numbers.may_be_called(name)) {
                return None;
            }
            let at = (Some(row), Some(spot));
            // One picture alone can show the text of the row before, so where not all reads it takes two
            return (numbers.read() || self.places.sure || self.under.told_of(&at, now)).then_some((Why::Checked, at));
        }
        let spot = spot.filter(|_| numbers.name.as_ref().is_some_and(|name| !name.is_empty()) && numbers.read())?;
        let row = visit.borrow().checks.slots().iter().find(|slot| slot.spot == spot).and_then(|slot| slot.row.cloned());
        if let Some(row) = row {
            // It read before the shop was closed and opened again, in the same visit
            let check = self.check_of(&row, Some(spot));
            return self.confirms(&numbers, spot, check.as_ref()).then_some((Why::Checked, (Some(row), Some(spot))));
        }
        let found = later::seen_then(&mut visit.borrow_mut().checks, spot, |_| true)?;
        self.confirms(&numbers, spot, Some(&found)).then_some((Why::CheckedEarlier, (None, Some(spot))))
    }

    /// Whether nothing that the hover said so far speaks against this check of the slot. What does is remembered until the hover ends, but not where the
    /// description can be an old one, of another page.
    fn confirms(&mut self, numbers: &Numbers, spot: Spot, check: Option<&Check>) -> bool {
        let Some(check) = check else { return false };
        if !numbers.agree(check) {
            if !self.places.perhaps_turned() {
                self.under.speaks_against(numbers, spot, check);
            }
            return false;
        }
        !self.under.spoke_against(Some(check))
    }

    /// What was read of the piece in this slot, by a hover now or in an earlier visit; None where it counts as not checked.
    pub(super) fn held(&self, row: &ShopRow, spot: Option<Spot>) -> Option<Check> {
        self.visits.open.as_ref().filter(|_| needs_hover(&row.name))?.borrow().checks.held(row, spot).cloned()
    }

    /// The row's check. The piece can have sold since.
    fn check_of(&self, row: &ShopRow, spot: Option<Spot>) -> Option<Check> {
        self.held(row, spot).or_else(|| self.held(&ShopRow { sold: true, ..row.clone() }, spot))
    }

    /// Whether the row has a check, and nothing that the description says now speaks against it.
    fn agrees(&self, numbers: &Numbers, row: &ShopRow, spot: Option<Spot>) -> bool {
        self.check_of(row, spot).is_some_and(|check| numbers.agree(&check))
    }

    /// Whether the row's check has all the numbers of the description, which must all have read.
    fn keeps(&self, numbers: &Numbers, row: &ShopRow, spot: Option<Spot>) -> bool {
        numbers.read() && self.agrees(numbers, row, spot)
    }

    /// Whether the row that was said to be kept or checked still has its check.
    fn still(&self) -> bool {
        let (Some((numbers, _)), Some((row, spot))) = (self.under.last(), self.under.at()) else { return false };
        match (row, spot, &self.visits.open) {
            (Some(row), spot, _) => self.agrees(numbers, row, *spot),
            (None, Some(spot), Some(visit)) => later::seen_then(&mut visit.borrow_mut().checks, *spot, |check| numbers.agree(check)).is_some(),
            _ => false,
        }
    }

    /// Tells `under` of the new picture, after its checks were made (`ties`, and for each whether its row `had` that check before). `unread`: the parts of the
    /// picture that did not read. `already`: from `checked_already`.
    fn tell_under(&mut self, now: f64, ties: &[Tie], had: &[bool], unread: &[Unread], already: Option<(Why, At)>) {
        let holds = self.still();
        // The row that the last item's check was made for just now, and whether it had that check before
        let is_made = |(tie, _): &(&Tie, &bool)| tie.fits && self.under.is_of(&tie.numbers, tie.spot) && self.keeps(&tie.numbers, &tie.row, tie.spot);
        let (mut made, mut had) = ties.iter().zip(had).find(is_made).map_or((None, false), |(tie, had)| (Some((Some(tie.row.clone()), tie.spot)), *had));
        let places = &self.places;
        if let Some((numbers, rows_of)) = places.shown() {
            let rows = places.concerned();
            let (mut why, mut found) = (places.why, places.found.clone().map(|(row, spot)| (Some(row), spot)));
            let is_checked = |row: &ShopRow, spot: Option<Spot>| self.mark(row, spot).is_none();
            if let Some((reason, at)) = already {
                (why, found) = (Some(reason), Some(at)); // nothing is missing, whatever else could be said
            } else if let Some((row, spot)) = places.found.as_ref().filter(|(row, spot)| !matches!(why, Some(Why::StatsUnread | Why::StatsUnfit)) && is_checked(row, *spot)) {
                if self.keeps(&numbers, row, *spot) {
                    why = Some(Why::Kept); // else the check is of a piece that stood there before
                }
            } else if !rows.is_empty()
                && rows.iter().all(|(row, spot)| is_checked(row, Some(*spot)))
                && (places.page.is_some() || rows.iter().any(|(row, spot)| self.keeps(&numbers, row, Some(*spot))))
            {
                why = None; // nothing is missing; while the page is not known, only where one of the checks is this item's
            }
            if why.is_none() && places.sure && numbers.name.is_none() && name_covered(unread) {
                why = Some(Why::NameCovered); // what is said of the row comes first
            }
            let failing = if why == Some(Why::StatsUnread) { numbers_unread(unread) } else { Vec::new() };
            let made = made.filter(|_| !had).and_then(|made| Some((self.under.last()?.0.clone(), made)));
            let seen = Seen {
                sure: places.sure,
                waits: places.waits(&numbers, &rows_of),
                numbers,
                rows: rows_of,
                why,
                at: found,
                parts: not_read(&failing),
                codes: codes(&failing),
                every: every_code(unread),
                made,
            };
            self.under.see(now, seen, holds);
        } else if let Some(why) = unread_box(unread) {
            self.under.see_box(why);
        } else {
            if made.is_none()
                && self.under.why() == Some(Why::CheckedEarlier)
                && let (Some((numbers, _)), Some((_, Some(spot)))) = (self.under.last(), self.under.at())
                && let Some(row) = places.row_at(*spot).filter(|row| self.agrees(numbers, row, Some(*spot)))
            {
                (made, had) = (Some((Some(row.clone()), Some(*spot))), true); // it reads now, and is still that piece
            }
            let waits = self.under.last().is_some_and(|(numbers, rows)| places.waits(numbers, rows));
            self.under.miss(now, made, waits, holds, had);
        }
    }

    /// What a report says of the hover in the newest picture, read at `looked`: the code of the reason, also where the player is told none, and what it rests on.
    /// None without a description. The host takes only the fields and codes that it knows.
    fn hover_report(&self, looked: f64, state: &State) -> Option<Object> {
        let found = Object::new().with("at", looked);
        let Some(seen) = self.places.seen() else {
            return unread_box(&state.unread).map(|why| found.with("reason", why.code()));
        };
        let needs_check = self.places.shown().is_some_and(|(numbers, _)| numbers.needs_check());
        let said = self.under.why().map(Why::code).or(self.places.untold.map(|untold| untold.code()));
        let mut found = found.with("reason", said.unwrap_or(if needs_check { "row_has_its_check" } else { "needs_no_check" }));
        found.update(seen);
        Some(found)
    }

    /// Asks the store what the shop's earlier visits saw: once, and again when the title or the map reads otherwise, or when the world becomes known, which can
    /// say that some of them were another shop's; until that is answered they stay. Not while a visit that has ended waits to be written, since it can be one of
    /// them and speak against a check. While the database cannot be read, the rows ask for a hover.
    fn remember(&self, store: &Store, visit: &Shared) -> Answer<()> {
        let shop = {
            let visit = visit.borrow();
            (visit.title.clone(), visit.map.clone(), visit.server.clone())
        };
        let before = visit.borrow().checks.earlier_of.clone();
        if shop.0.is_empty() || before.as_ref() == Some(&shop) {
            return Ok(());
        }
        if before.is_none_or(|(title, map, _)| (&title, &map) != (&shop.0, &shop.1)) {
            let checks = &mut visit.borrow_mut().checks;
            (checks.earlier, checks.earlier_of, checks.asked) = (Arc::default(), None, None); // those of another shop, if there were any
        }
        if self.waiting.iter().any(|(_, finished)| *finished) {
            return Ok(());
        }
        let earlier = asked(store.earlier(&visit.borrow()).map(Some), None)?;
        if let Some(earlier) = earlier {
            let checks = &mut visit.borrow_mut().checks;
            (checks.earlier, checks.earlier_of, checks.asked) = (Arc::new(earlier), Some(shop), None);
        }
        Ok(())
    }

    /// What a row says of its check, and the backing; None when it is checked or needs none.
    pub(super) fn mark(&self, row: &ShopRow, spot: Option<Spot>) -> Option<(&'static str, &'static str)> {
        let visit = self.visits.open.as_ref().filter(|_| needs_hover(&row.name))?;
        match visit.borrow().checks.state(row, spot) {
            None => Some((NOT_READ, super::labels::MARK_WARNING)),
            Some(true) => None,
            Some(false) => Some((TO_CHECK, super::labels::MARK_UNKNOWN)),
        }
    }
}
