//! The line with an item's name, the gender that can wear it, and the N of its "(+N)".

use std::collections::HashSet;
use std::sync::LazyLock;

use picture::{Area, Mask, Neighbours, Pixels, View, any, colours, components};
use types::Gender;

use super::browser::{AFTER_TINT, N_ORANGE_UNDER_GLOW, N_WHITE_UNDER_GLOW};
use super::edge::{NARROWEST, WIDEST, tinted};
use super::{BORDER_FROM, GAP, Letters, NAME_HEIGHT, NAME_X, ORANGE, WHITE, across, down, filled, is, texts};
use crate::panels::{Context, Fault};
use crate::tables::items::{self, Category};
use crate::tables::straight;
use picture::LetterSet;

/// How far each channel may be off a name's colour where the glow of the item's picture lies over it.
pub(super) const UNDER_GLOW: u8 = 25;
/// The tip of the item's own picture can stand solid under the letters. The letters stand on row 9; below it only tails reach. White from this row down
/// that touches no ink above is then no letter, except the last pixel of a "y" and of the Mac's ")".
pub(super) const BELOW_LETTERS: usize = 10;

/// A name as it was read.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Name {
    /// Without its gender and "(+N)", except where the item's own name ends in "(M)" or "(F)".
    pub text: String,
    pub improved: i64,
    pub gender: Option<Gender>,
    /// The first column after it, from the box's left.
    pub end: usize,
}

/// The name's ink in this colour, from where the name begins to the first `GAP` empty columns, or to the box's border where that shows something of this
/// colour behind the box; None when there is none near its beginning.
///
/// The border is known by a single column of the colour from top to bottom, the first such column from `BORDER_FROM` on. No letter fills a column.
/// Follows `_first_line`.
pub fn first_line(area: View, colour: [u8; 3]) -> Option<Mask> {
    let ink = is(area.cut(Area { top: 0, left: NAME_X, height: NAME_HEIGHT, width: area.width() }), &[colour]);
    let mut ink = ink.view();
    let full = |column: usize| ink.rows().all(|row| row.get(column).is_some_and(|[pixel]| *pixel != 0));
    let empty = |column: usize| ink.rows().all(|row| row.get(column).is_none_or(|[pixel]| *pixel == 0));
    if let Some(border) = (BORDER_FROM - NAME_X..ink.width()).find(|column| full(*column) && empty(column + 1)) {
        ink = across(ink, 0..border);
    }
    let filled = filled(ink);
    if *filled.first()? > GAP {
        return None;
    }
    let ends = filled.windows(2).find_map(|pair| if let [one, next] = pair { (next - one > GAP).then_some(*one) } else { None });
    let last = ends.or(filled.last().copied())?;
    Some(across(ink, 0..last + 1).copied())
}

/// Whether the text is a whole name of equipment that itself ends in "(M)" or "(F)": eight Cash Shop items. Follows `_own_name`.
pub fn own_name(text: &str) -> bool {
    (text.ends_with(" (F)") || text.ends_with(" (M)")) && items::named(text, Some(Category::Equip)).is_some()
}

/// The name, its gender and its N.
type Parts<'a> = (&'a str, Option<Gender>, Option<i64>);

/// A text taken apart into the name, its gender and its N, which stand at the end only. A name always has at least one letter. None when N has more digits
/// than a number can have here; Python would give even that. Follows `NAME_FORM`.
fn taken_apart(text: &str) -> Option<Parts<'_>> {
    let number = || {
        let (name, number) = text.strip_suffix(')')?.rsplit_once(" (+")?;
        (!name.is_empty() && !number.is_empty() && number.bytes().all(|digit| digit.is_ascii_digit())).then_some((name, number))
    };
    let (name, improved) = match number() {
        Some((name, number)) => (name, Some(number.parse().ok()?)),
        None => (text, None),
    };
    let with = |end, gender| name.strip_suffix(end).filter(|name| !name.is_empty()).map(|name| (name, gender));
    Some(match with(" (F)", Gender::F).or_else(|| with(" (M)", Gender::M)) {
        Some((name, gender)) => (name, Some(gender), improved),
        None => (name, None, improved),
    })
}

/// The name of a box. `told` gets, for each colour with ink, how wide that is and why it is no name. `area` is the box in exact colours, and `sent` as it
/// is in the picture; they differ in a browser's. `box_end` is the width of the box, where it is known.
///
/// A white name is taken only where nothing can hide a next word (`may_be_cut`), since the first words of one item's name can be another item's whole
/// name. An orange one always has its end, the "(+N)".
///
/// The item's own picture can reach over the name's lower rows. Its glow takes the letters a little off their colour, and its tip can stand under them. So a
/// name that does not read in exact colours, or reads as no name of the tables, is looked at again: in near colours (`UNDER_GLOW`), and then without
/// what stands loose under the letters. So is one with near-coloured pixels in it or just after it, since a glow can leave a shorter name of the tables
/// or make a "j" an "i".
///
/// A further look takes only a name of the tables. Where none is taken, the first look's answer stands, and so does what it `told`. Follows `_name`.
pub fn name(area: View, sent: View, box_end: Option<usize>, mut told: Option<&mut Vec<(usize, &'static str)>>, context: &Context) -> Result<Option<Name>, Fault> {
    let first = name_in(area, told.as_deref_mut(), false, context)?;
    let known = |name: &Name| items::known(&name.text, None) || own_name(&name.text);
    let sure = first.as_ref().is_some_and(|name| known(name) && !more_ink(area, sent, name.end + GAP + 1, context.browser));
    if !sure {
        let near = without_glow(sent, context.browser);
        if let Some(found) = further_look(near.view(), sent, box_end, context)? {
            return Ok(Some(found));
        }
        // Then without what is loose under the letters: first without the pieces of two pixels or more, which leaves the loose pixel of a "y", and then
        // without every piece. Follows `_looks`.
        let mut before = near.clone();
        for fewest in [2, 1] {
            let without = without_tip(near.view(), fewest);
            if without != before
                && let Some(found) = further_look(without.view(), sent, box_end, context)?
            {
                return Ok(Some(found));
            }
            before = without;
        }
    }
    if let Some(name) = &first
        && may_be_cut(sent, name, box_end, context.browser)
    {
        if let Some(told) = told {
            told.push((name.end - NAME_X, "end_hidden"));
        }
        return Ok(None);
    }
    Ok(first)
}

fn further_look(picture: View, sent: View, box_end: Option<usize>, context: &Context) -> Result<Option<Name>, Fault> {
    Ok(name_in(picture, None, true, context)?.filter(|name| !may_be_cut(sent, name, box_end, context.browser)))
}

/// Whether the name's rows hold more ink in near colours than in exact ones, up to this column, before which a next word would begin. Follows
/// `_more_ink`.
fn more_ink(area: View, sent: View, end: usize, browser: bool) -> bool {
    let line = |of| across(down(of, 0..NAME_HEIGHT), NAME_X..end);
    let near = without_glow(line(sent), browser);
    let ink = |pixel: &[u8; 3]| *pixel == ORANGE || *pixel == WHITE;
    near.view().rows().flatten().zip(line(area).rows().flatten()).any(|(near, exact)| ink(near) && !ink(exact))
}

/// The name's rows without the pieces of ink that lie wholly below the letters and have at least this many pixels. Follows `_without_tip`.
fn without_tip(near: View, fewest: usize) -> Pixels {
    let mut out = near.copied();
    for colour in [ORANGE, WHITE] {
        let ink = is(near, &[colour]);
        if !any(down(ink.view(), BELOW_LETTERS..NAME_HEIGHT)) {
            continue;
        }
        let found = components(ink.view(), Neighbours::Corners);
        for row in 0..out.height() {
            for (pixel, number) in out.row_mut(row).iter_mut().zip(found.numbers.row(row)) {
                let piece = number.checked_sub(1).and_then(|place| found.pieces.get(place as usize));
                if piece.is_some_and(|piece| piece.area.top >= BELOW_LETTERS && piece.pixels >= fewest) {
                    *pixel = colours::NO_COLOUR;
                }
            }
        }
    }
    out
}

/// Whether a name may be the beginning of a longer one, whose rest something hides (`goes_on`). In a browser's picture this is asked only of a name that a
/// longer one can begin with: a bright item that shows through the box takes the colours beside it out of the box's own there. Follows `_may_be_cut`.
fn may_be_cut(sent: View, name: &Name, box_end: Option<usize>, browser: bool) -> bool {
    if name.improved != 0 || browser && (name.gender.is_some() || NEVER_LONGER.contains(straight(&name.text).as_str())) {
        return false;
    }
    goes_on(sent, name.end, box_end, browser)
}

/// The names of the tables that no longer name begins with, and after which the game writes no gender. Follows `_never_longer`.
static NEVER_LONGER: LazyLock<HashSet<&'static str>> = LazyLock::new(|| {
    let mut names: Vec<&str> = items::table().iter().map(|item| item.key).collect();
    names.sort_unstable();
    names.dedup();
    let longer = names.windows(2).filter_map(|pair| if let [name, after] = pair { after.starts_with(name).then_some(*name) } else { None });
    let gendered = items::table().iter().filter(|item| item.ids.iter().any(|id| items::gender(*id).is_some())).map(|item| item.key);
    let left_out: HashSet<&str> = longer.chain(gendered).collect();
    names.into_iter().filter(|name| !left_out.contains(name)).collect()
});

/// Whether a next word may stand after a name that ends before this column: something other than the box's own colour is there, such as ink under a
/// stronger glow, the pointer's hand or another window, or the picture ends. The first column can hold the last letter's soft edge. Below the letters the
/// tip of the item's picture may stand.
///
/// After the box's border, one column wide, nothing of the name can come. The border shows what is behind the box: where that is dark, all of it or some
/// rows have the box's own colours. So where a border usually stands, any other colour in that one column makes it the border, and at the latest the box
/// ends with the border of a box `box_end` wide: `WIDEST` unless the caller knows better. Follows `_goes_on`.
pub fn goes_on(area: View, end: usize, box_end: Option<usize>, browser: bool) -> bool {
    let after = across(down(area, 0..NAME_HEIGHT), end..end + GAP + 1);
    let wider = if browser { AFTER_TINT } else { 0 };
    // For each column: whether any row has another colour than the box, whether all have, and whether any beside the letters has.
    let (mut some, mut all, mut beside) = ([false; GAP + 1], [true; GAP + 1], [false; GAP + 1]);
    for (n, row) in after.rows().enumerate() {
        for (((pixel, some), all), beside) in row.iter().zip(&mut some).zip(&mut all).zip(&mut beside) {
            let other = !tinted(*pixel, wider);
            *some |= other;
            *all &= other;
            *beside |= other && n < BELOW_LETTERS;
        }
    }
    let is_border = |column: usize| {
        let usual = column + end == NARROWEST - 2 || column + end == WIDEST - 2;
        let own = if usual { some.get(column) } else { all.get(column) };
        column + end >= BORDER_FROM && own == Some(&true) && some.get(column + 1) == Some(&false)
    };
    // A column is asked only when the next one is in the picture too.
    let border = (0..after.width().saturating_sub(1)).find(|column| is_border(*column));
    let until = border.unwrap_or_else(|| (box_end.unwrap_or(WIDEST) - 2).saturating_sub(end).min(GAP + 1));
    after.width() < until || beside.iter().take(until).skip(1).any(|other| *other)
}

/// The name's rows with everything near a name's two colours in exactly that colour. The rest has neither of them. Follows `_without_glow`.
pub fn without_glow(area: View, browser: bool) -> Pixels {
    let line = down(area, 0..NAME_HEIGHT);
    if browser { colours::in_inks(line, &[N_ORANGE_UNDER_GLOW, N_WHITE_UNDER_GLOW], None) } else { colours::snapped(line, &[ORANGE, WHITE], UNDER_GLOW) }
}

/// `name` in exact colours. `known_only`: whether only a name of the tables is taken, also where one text alone fits. Follows `_name_in`.
pub fn name_in(area: View, mut told: Option<&mut Vec<(usize, &'static str)>>, known_only: bool, context: &Context) -> Result<Option<Name>, Fault> {
    for colour in [ORANGE, WHITE] {
        let Some(ink) = first_line(area, colour) else { continue };
        let ink = ink.view();
        // Fewer rows where the picture ends inside the name.
        let every = if ink.height() == NAME_HEIGHT { texts(Letters::Bold14, ink, context)? } else { Vec::new() };
        // Only real names are kept when the caller asks, when a point and a comma look alike (several readings), and always with the letters of Windows,
        // which are learned from few pictures. The name is checked without its (M), (F) and (+N), or whole for the few items whose own name ends in
        // "(M)" or "(F)".
        let checked = known_only || every.len() > 1 || context.letters == LetterSet::Windows;
        let possible: Vec<(&str, Parts)> = every.iter().filter_map(|text| Some((text.as_str(), taken_apart(text)?))).collect();
        let left: Vec<&(&str, Parts)> = possible.iter().filter(|(text, parts)| !checked || own_name(text) || items::known(parts.0, None)).collect();
        let end = NAME_X + ink.width();
        if let [&(text, (name, gender, improved))] = left[..] {
            if colour == WHITE && own_name(text) {
                return Ok(Some(Name { text: text.to_owned(), improved: 0, gender: None, end }));
            }
            if improved.is_some() == (colour == ORANGE) {
                return Ok(Some(Name { text: name.to_owned(), improved: improved.unwrap_or(0), gender, end }));
            }
        }
        if let Some(told) = told.as_deref_mut() {
            let why = match (possible.len(), left.len()) {
                (0, _) => "letters_unread",
                (_, 0) => "no_such_item",
                (_, 1) => "wrong_colour",
                _ => "several_texts",
            };
            told.push((ink.width(), why));
        }
    }
    Ok(None)
}

crate::constants::constants! {
    "descriptions:UNDER_GLOW" => UNDER_GLOW,
    "descriptions:BELOW_LETTERS" => BELOW_LETTERS,
}

#[cfg(test)]
mod tests {
    use std::cell::Cell;

    use super::*;

    #[test]
    fn a_text_is_taken_apart_from_its_end() {
        assert_eq!(taken_apart("Dark Avenger (F) (+12)"), Some(("Dark Avenger", Some(Gender::F), Some(12))));
        assert_eq!(taken_apart("Blue Moon (M)"), Some(("Blue Moon", Some(Gender::M), None)));
        assert_eq!(taken_apart("Iron Ore (+)"), Some(("Iron Ore (+)", None, None)));
        assert_eq!(taken_apart("Iron Ore (+3) (F)"), Some(("Iron Ore (+3)", Some(Gender::F), None)));
        assert_eq!(taken_apart(" (F)"), Some((" (F)", None, None)));
        assert_eq!(taken_apart(" (F) (+3)"), Some((" (F)", None, Some(3))));
    }

    #[test]
    fn a_number_that_is_too_large_to_hold_makes_no_other_number() {
        assert_eq!(taken_apart("Blue Moon (+9223372036854775807)"), Some(("Blue Moon", None, Some(i64::MAX))));
        assert_eq!(taken_apart("Blue Moon (+9223372036854775808)"), None);
    }

    /// Neither in the name's own colour nor in the other, and also with letters whose names are not checked.
    #[test]
    fn a_name_with_such_a_number_does_not_read() -> Result<(), Fault> {
        let read = |number: &str, colour: [u8; 3]| {
            let ink = super::super::BOLD14.of(LetterSet::Crossover).draw(&format!("Blue Moon (+{number})"), Some(500), Some(NAME_X as i32))?;
            let picture = Pixels::by_rows(NAME_HEIGHT, 500, |row, into| {
                into.iter_mut().zip(ink.view().row(row)).filter(|(_, [ink])| *ink != 0).for_each(|(pixel, _)| *pixel = colour);
            });
            let (pointer, refused, mut told) = (Cell::new(None), Cell::new(None), Vec::new());
            let context = Context {
                browser: false,
                letters: LetterSet::Crossover,
                whole: picture.view(),
                start: None,
                kept: None,
                pointer: &pointer,
                refused: &refused,
                shop: &Cell::default(),
            };
            let name = name_in(picture.view(), Some(&mut told), false, &context)?;
            Ok::<_, Fault>((name.map(|name| (name.text, name.improved)), told.into_iter().map(|(_, why)| why).collect::<Vec<_>>()))
        };
        assert_eq!(read("9223372036854775807", ORANGE)?, (Some(("Blue Moon".to_owned(), i64::MAX)), vec![]));
        assert_eq!(read("9223372036854775808", ORANGE)?, (None, vec!["letters_unread"]));
        assert_eq!(read("9223372036854775808", WHITE)?, (None, vec!["letters_unread"]));
        Ok(())
    }

    #[test]
    fn a_few_items_have_a_gender_in_their_own_name() {
        assert!(own_name("Dark Force Horns (M)") && !own_name("Dark Force Horns") && !own_name("Iron Ore (M)"));
        assert_eq!(items::table().iter().filter(|item| own_name(item.key)).count(), 8);
    }

    #[test]
    fn the_names_that_no_longer_one_begins_with_are_known() {
        assert!(!NEVER_LONGER.contains("Orange") && NEVER_LONGER.contains("Orange Striped Trainer"));
        // Its version for one gender has "(M)" or "(F)" after it.
        assert!(!NEVER_LONGER.contains("Dark Avenger"));
    }
}
