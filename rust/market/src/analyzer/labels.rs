//! The labels beside a shop's rows: where they stand, which has room, and in which of the player's choices each is drawn. Follows `_beside_row`, `by_choice`,
//! `conditions`, `deal_colour` and `wide` in `leafpeek/plugins/market_analyzer/main.py`.

use look::{Named, Tone};
use plugin::{Drawn, Text, When};
use types::protocol::{Area, State};

use crate::page::Action;
use crate::prices::{self, Words};
use crate::spot_price::SPOT;

/// Of what stands beside the rows, as plugin.yaml declares them.
pub const GROUPS: [&str; 4] = ["deals", "values", "own_prices", "checks"];
/// A plugin is not told which of them a display shows, so it draws for every combination.
pub const CHOICES: usize = 1 << GROUPS.len();
/// 4.5:1 and 5.7:1 against white.
const GOOD_FULL: [u8; 3] = [0x00, 0x8a, 0x00];
const BAD_FULL: [u8; 3] = [0xd0, 0x00, 0x00];
/// The labels' backing: the shop window's chat box is this white.
pub const WHITE: &str = "#ffffff";
pub const BLACK: &str = "#000000";
/// The last own price: the look's dark text on its colour for the player's own.
const OWN: (&str, &str) = (Named::Canopy.look().hex, Named::Lantern.look().hex);
/// A sold row's values: light on dark, told apart at a glance.
const SOLD: (&str, &str) = (Named::Vellum.look().hex, Named::Bark.look().hex);
const PLAIN: (&str, &str) = (BLACK, WHITE);
/// A mark's text, and its backings.
const MARK_TEXT: &str = Named::Canopy.look().hex;
pub const MARK_UNKNOWN: &str = Tone::Unknown.look().chip.fill.hex;
pub const MARK_WARNING: &str = Tone::Warning.look().chip.fill.hex;
/// Interface pixels from a row's right edge to the chat box beside the list's scroll bar.
const CHAT: f64 = 35.0;
/// A monospaced font's letter width, for its size: for the verdict's lines, and for placing one line beside a row.
pub const LETTER: f64 = 0.6;
/// The height of a label's box beside a row, for its size: the look's chip line (docs/look.md).
pub const TALL: f64 = 15.0 / 11.0;
/// Between two labels beside a row, for their size.
const GAP: f64 = 0.6;

/// Whether these groups are shown in a choice, by its number: they go as Python's `product((True, False), repeat=4)` does, all shown first.
pub fn shown(choice: usize) -> [bool; GROUPS.len()] {
    std::array::from_fn(|place| choice >> (GROUPS.len() - 1 - place) & 1 == 0)
}

/// The colour of a label reading p percent: black at 0, darker green or red near 0 and full at or beyond the threshold. Each channel is rounded with halves up.
pub fn deal_colour(p: i64, good: i64, bad: i64) -> String {
    if p == 0 {
        return BLACK.to_owned();
    }
    let (full, limit) = if p < 0 { (GOOD_FULL, good) } else { (BAD_FULL, bad) };
    let t = if limit == 0 { 1.0 } else { (p as f64 / limit as f64).min(1.0) };
    let [red, green, blue] = full.map(|channel| (f64::from(channel) * t + 0.5).floor() as i64);
    format!("#{red:02x}{green:02x}{blue:02x}")
}

/// At least the width of a label's box beside a row, for its size, counted from its letters, since a plugin cannot measure a text: a letter of a percent, or of
/// words and prices, and the box's margins. A little more than the Mac's font needs at every text size.
pub fn wide(text: &str, percent: bool) -> f64 {
    let letters = text.chars().count() as f64;
    if percent { 0.73 * letters + 1.1 } else { 0.62 * letters + 1.0 }
}

/// Whether a label stands in the percent's place, so that its letters count as wide ones.
fn as_a_percent(text: &str) -> bool {
    text.ends_with('%') || [prices::UNKNOWN, SPOT].contains(&text)
}

/// A rectangle's left, top, right and bottom, in the picture's pixels.
pub type Edges = (f64, f64, f64, f64);

/// Some choices, a bit for each.
type Set = u16;

/// The choices in which this group is shown, or hidden.
fn with(place: usize, on: bool) -> Set {
    (0..CHOICES).filter(|choice| shown(*choice).get(place) == Some(&on)).fold(0, |set, choice| set | 1 << choice)
}

type Condition = Vec<(&'static str, bool)>;

/// What a `When` says to hold in exactly these choices of `among`: few conditions, of which never two hold at once. An empty one always holds.
fn conditions(shown_in: Set, among: Set) -> Vec<Condition> {
    if shown_in == 0 {
        return Vec::new();
    }
    if shown_in == among {
        return vec![Vec::new()];
    }
    let mut best: Option<Vec<Condition>> = None;
    for (place, group) in GROUPS.into_iter().enumerate() {
        let parts = [true, false].map(|on| (on, among & with(place, on)));
        if parts.iter().any(|(_, part)| *part == 0) {
            continue; // decided already
        }
        let mut found = Vec::new();
        for (on, part) in parts {
            found.extend(conditions(shown_in & part, part).into_iter().map(|more| [(group, on)].into_iter().chain(more).collect::<Condition>()));
        }
        if best.as_ref().is_none_or(|best| found.len() < best.len()) {
            best = Some(found);
        }
    }
    best.unwrap_or_default()
}

/// What is drawn in each of the choices, as one drawing: each thing once for every condition it needs, or alone where it is always drawn.
pub fn by_choice(drawn_by: impl IntoIterator<Item = Vec<Drawn<Action>>>) -> Vec<Drawn<Action>> {
    let mut found: Vec<(Drawn<Action>, Set)> = Vec::new();
    for (choice, drawn) in drawn_by.into_iter().enumerate() {
        for one in drawn {
            match found.iter_mut().find(|(other, _)| *other == one) {
                Some((_, set)) => *set |= 1 << choice,
                None => found.push((one, 1 << choice)),
            }
        }
    }
    // As they are read
    let place = |one: &Drawn<Action>| if let Drawn::Shape(plugin::Shape::Text(text)) = one { (text.y.value(), text.x.value()) } else { (0.0, 0.0) };
    found.sort_by(|(one, _), (other, _)| {
        let ((down, across), (other_down, other_across)) = (place(one), place(other));
        down.total_cmp(&other_down).then(across.total_cmp(&other_across))
    });
    let mut drawing = Vec::new();
    for (one, shown_in) in found {
        for condition in conditions(shown_in, Set::MAX) {
            let groups: Vec<(String, bool)> = condition.into_iter().map(|(group, on)| (group.to_owned(), on)).collect();
            drawing.push(if groups.is_empty() { one.clone() } else { Drawn::When(When { items: vec![one.clone()], groups }) });
        }
    }
    drawing
}

/// Texts of which a line takes the first that has room, and their colour and backing.
#[derive(Debug, Clone)]
struct Label {
    texts: Vec<String>,
    colour: String,
    backing: String,
    /// Whether it is the percent, or what stands in its place, whose letters are wider.
    percent: bool,
}

impl Label {
    fn new(texts: &[String], (colour, backing): (&str, &str)) -> Self {
        Self { texts: texts.to_vec(), colour: colour.to_owned(), backing: backing.to_owned(), percent: false }
    }
}

/// What to draw beside one row.
#[derive(Debug, Clone, Default)]
pub struct Beside<'a> {
    pub percent: Option<i64>,
    /// The words to choose from, the fullest first; so with `own`, `names` and `second`.
    pub values: Words,
    /// The last own price.
    pub own: &'a [String],
    pub good: i64,
    pub bad: i64,
    /// In the player's own shop, and in one that can be it, the percent is black, since cheap is good for a buyer and not for the seller.
    pub mine: bool,
    /// Its values are light on dark; the caller gives it no percent and no own price.
    pub sold: bool,
    /// A text and its backing, which stands first: equipment that was not checked, which alone has one, has no percent.
    pub mark: Option<(&'static str, &'static str)>,
    /// What to call a checked piece's price group, while that has no sold value; they stand where the mark stood, also above the own shop's two market values.
    pub names: &'a [String],
    /// What a clean, average piece goes for: it has a line of its own below, or none.
    pub second: &'a [String],
    /// The verdict's lines, on which nothing may lie.
    pub cost: &'a [Edges],
    /// It stands in the percent's place, in the plain colours: the one for too few sales, `SPOT`, also on a sold row, or the one for a row whose item is not known,
    /// alone.
    pub sign: &'static str,
}

/// Where labels can stand beside one row.
struct Lines<'a> {
    area: &'a Area,
    cost: &'a [Edges],
    left: f64,
    size: f64,
}

impl Lines<'_> {
    fn on_verdict(&self, top: f64, at: f64, right: f64) -> bool {
        self.cost.iter().any(|(left, above, end, below)| at < *end && right > *left && top < *below && top + TALL * self.size > *above)
    }

    /// The labels that have room on a line, each with the first of its texts that fits inside the window's area and lies on none of the verdict's lines.
    fn line(&self, top: f64, labels: &[&Label]) -> Vec<Text> {
        let (mut drawn, mut at) = (Vec::new(), self.left);
        if top + TALL * self.size > self.area.y + self.area.height {
            return drawn;
        }
        for label in labels {
            for text in &label.texts {
                let right = at + wide(text, label.percent) * self.size;
                if right <= self.area.x + self.area.width && !self.on_verdict(top, at, right) {
                    drawn.push(Text { colour: label.colour.clone(), size: self.size.into(), background: Some(label.backing.clone()), ..Text::new(at, top, text.as_str()) });
                    at = right + GAP * self.size;
                    break;
                }
            }
        }
        drawn
    }

    /// The first of these choices of labels whose every label has room.
    fn fullest(&self, top: f64, choices: &[Vec<&Label>]) -> Vec<Text> {
        choices.iter().map(|labels| (labels.len(), self.line(top, labels))).find(|(wanted, drawn)| drawn.len() == *wanted).map(|(_, drawn)| drawn).unwrap_or_default()
    }
}

/// The labels of a line with one of these texts, the best first: the fullest text that tells of the market with each name, then the next, then without a name. A
/// text that says only what the row shows itself comes after those, and after the names alone.
fn ways(texts: &[String], names: &[String], look: (&str, &str)) -> Vec<Vec<Label>> {
    let (telling, bare): (Vec<&String>, Vec<&String>) = texts.iter().partition(|text| prices::tells_market(text));
    let one = |text: &String| Label::new(std::slice::from_ref(text), look);
    let named = |texts: &[&String]| -> Vec<Vec<Label>> { texts.iter().flat_map(|text| names.iter().map(|name| vec![one(name), one(text)])).collect() };
    let alone = |texts: &[&String]| -> Vec<Vec<Label>> { texts.iter().map(|text| vec![one(text)]).collect() };
    let every: Vec<&String> = names.iter().collect();
    [named(&telling), alone(&telling), named(&bare), alone(&every), alone(&bare)].concat()
}

/// Where the labels beside a row begin, the middle of the row, the labels' size, and whether two lines fit the row's height.
fn measures((x, y, width, height): (f64, f64, f64, f64), area: &Area, state: &State) -> (f64, f64, f64, bool) {
    let scale = area.scale as f64;
    let size = 10.0 * scale * state.text_size;
    let two = 2.0 * TALL * size <= height * scale + 1e-6; // a hair more, for the rounding of the sizes
    (area.x + (x + width + CHAT) * scale, area.y + (y + height / 2.0) * scale, size, two)
}

/// Adds what an NPC shop pays to the labels that `beside_row` gave for a row: at the end of the first line, or, where that has no room and is the only one, on a
/// line below it, for which it moves up. Where neither fits it is left out, so that no other label ever gives way to it.
pub fn with_npc(place: (f64, f64, f64, f64), mut drawn: Vec<Text>, npc: &str, area: &Area, state: &State) -> Vec<Text> {
    let (left, middle, size, two) = measures(place, area, state);
    let Some(top) = drawn.first().map(|first| first.y) else { return drawn };
    let on_first = drawn.iter().take_while(|text| text.y == top).count();
    let Some(last) = drawn.get(on_first - 1) else { return drawn };
    let end = last.x.value() + (wide(&last.text, as_a_percent(&last.text)) + GAP) * size;
    let label = Label::new(&[npc.to_owned()], PLAIN);
    let at = |left: f64, top: f64| Lines { area, cost: &[], left, size }.line(top, &[&label]).pop();
    if let Some(behind) = at(end, top.value()) {
        drawn.insert(on_first, behind);
    } else if on_first == drawn.len()
        && two
        && let Some(below) = at(left, middle)
    {
        drawn.iter_mut().for_each(|text| text.y = (middle - TALL * size).into());
        drawn.push(below);
    }
    drawn
}

/// The labels beside a row, in the chat box and level with the row, and whether the percent is among them.
///
/// The percent and the row's values stand on one line and the own price on a second below it, while two lines fit the row's height; otherwise all are on one
/// line. They may lie on an open description. The percent gives way only to the verdict's lines and to both market values. On one line the own price is left out
/// too where a known market value finds no room.
///
/// In the player's own shop both market values, where given, stand on the second line, or one on each. Where the two lines do not both fit, there is one, with
/// both values as long as they have room, if need be without the percent.
///
/// Where room is short beside a checked piece, the row's own price gives way, then the longer name, the name, and last the group's prices; where even these have
/// none, the name stands alone if it fits.
pub fn beside_row(place: (f64, f64, f64, f64), row: &Beside<'_>, area: &Area, state: &State) -> (bool, Vec<Text>) {
    let values = &row.values;
    let (left, middle, size, two) = measures(place, area, state);
    let lines = Lines { area, cost: row.cost, left, size };
    let (upper_line, one_line) = (middle - TALL * size, middle - LETTER * size);

    let deal: Vec<String> = if !row.sign.is_empty() {
        vec![row.sign.to_owned()]
    } else {
        row.percent.map(|percent| if percent == 0 { "0%".to_owned() } else { format!("{percent:+}%") }).into_iter().collect()
    };
    let has_deal = !deal.is_empty();
    let is_deal = |drawn: &[Text]| drawn.first().zip(deal.first()).is_some_and(|(first, deal)| first.text == *deal);
    let colour = if row.mine { BLACK.to_owned() } else { deal_colour(row.percent.unwrap_or(0), row.good, row.bad) };
    let market = Label { percent: true, ..Label::new(&deal, (&colour, WHITE)) };
    let look = if row.sold { SOLD } else { PLAIN };
    let said = |texts: &[String]| Label::new(texts, look);

    if !values.both.is_empty() && row.names.is_empty() {
        // Such a row has no mark: no name has both a mark and a market value
        if two {
            let halves = values.shared.split_at_checked(1).unwrap_or((&values.shared, &[]));
            for (above, below) in [(values.beside.as_slice(), values.both.as_slice()), halves] {
                let (upper, lower) = (lines.line(upper_line, &[&market, &said(above)]), lines.line(middle, &[&said(below)]));
                if upper.len() == usize::from(has_deal) + 1 && !lower.is_empty() {
                    return (has_deal, [upper, lower].concat());
                }
            }
        }
        let every = said(&values.both);
        for wanted in [vec![&market, &every], vec![&every]].into_iter().skip(usize::from(!has_deal)) {
            let drawn = lines.line(one_line, &wanted);
            if drawn.len() == wanted.len() {
                return (wanted.len() == 2, drawn);
            }
        }
        let drawn = lines.line(one_line, &[&market, &said(&values.one)]);
        return (is_deal(&drawn), drawn);
    }

    if !row.names.is_empty() || !row.second.is_empty() {
        let fullest = |top: f64, texts: &[String], or_deal: bool| {
            let found = ways(texts, row.names, look);
            let mut choices: Vec<Vec<&Label>> = found.iter().map(|labels| has_deal.then_some(&market).into_iter().chain(labels).collect()).collect();
            if or_deal {
                choices.push(has_deal.then_some(&market).into_iter().collect());
            }
            lines.fullest(top, &choices)
        };
        if two {
            // Both market values, or the one that is known; `second` never comes with them
            for below in [values.both.as_slice(), values.shared.get(1..).unwrap_or_default(), row.second] {
                let (upper, lower) = (fullest(upper_line, &values.beside, false), lines.line(middle, &[&said(below)]));
                if !upper.is_empty() && !lower.is_empty() {
                    return (has_deal, [upper, lower].concat()); // never the percent alone above, since it is not from the value below
                }
            }
        }
        let known = [values.both.as_slice(), &values.one].concat();
        let drawn = fullest(one_line, if known.is_empty() { &values.beside } else { &known }, true);
        return (has_deal && !drawn.is_empty(), drawn);
    }

    let first = match row.mark {
        Some((text, backing)) => Label::new(&[text.to_owned()], if row.sold { SOLD } else { (MARK_TEXT, backing) }),
        None => Label::new(&[], PLAIN),
    };
    let (both, last) = (said(&values.beside), Label::new(row.own, OWN));
    let mut drawn = Vec::new();
    if !row.own.is_empty() && (has_deal || !values.beside.is_empty()) && two {
        let (upper, lower) = (lines.line(upper_line, &[&market, &both]), lines.line(middle, &[&last]));
        if !upper.is_empty() && !lower.is_empty() {
            drawn = [upper, lower].concat();
        }
    }
    if drawn.is_empty() {
        // With no market value, the values say only what the row shows itself, so the own price goes before them
        let rest = if values.beside.len() == 1 { [&last, &both] } else { [&both, &last] };
        drawn = lines.line(one_line, &[&market, &first, rest[0], rest[1]]);
        if values.beside.len() > 1 && !drawn.iter().any(|text| values.beside.contains(&text.text)) {
            drawn.retain(|text| !row.own.contains(&text.text));
        }
    }
    (is_deal(&drawn), drawn)
}

#[cfg(test)]
#[allow(clippy::unwrap_used, clippy::indexing_slicing)]
mod tests {
    use super::*;
    use crate::prices::{MarketValue, What};

    const PLACE: (f64, f64, f64, f64) = (5.0, 156.0, 199.0, 36.0);

    fn area() -> Area {
        Area { x: 0.0, y: 0.0, width: 512.0, height: 400.0, reason: String::new(), scale: 1 }
    }

    fn at_size(text_size: f64) -> State {
        State { text_size, ..State::at(0.0) }
    }

    /// The words of a row in the own shop at this price, with these market values.
    fn words(each: f64, sold: Option<f64>, listed: Option<f64>) -> Words {
        let value = |what, price: Option<f64>| price.map(|price| MarketValue { price, how: String::new(), what, seen: None });
        let row = prices::Beside { each, bundled: false, own: true, sold: false, now: None, read: true };
        prices::value_words(row, &prices::Values { sold: value(What::Sold, sold), listed: value(What::Listed, listed) }, &prices::FewPrices::default())
    }

    fn row(values: Words, percent: Option<i64>) -> Beside<'static> {
        Beside { percent, values, good: -10, bad: 10, mine: true, ..Beside::default() }
    }

    /// The lines of the labels, from the top, each with its texts.
    fn lines(drawn: &[Text]) -> Vec<Vec<&str>> {
        drawn.chunk_by(|one, other| one.y == other.y).map(|line| line.iter().map(|text| text.text.as_str()).collect()).collect()
    }

    /// Without the price, and with it.
    fn both(beside: &Beside<'_>, npc: &str, text_size: f64) -> (Vec<Text>, Vec<Text>) {
        let state = at_size(text_size);
        let (_, drawn) = beside_row(PLACE, beside, &area(), &state);
        (drawn.clone(), with_npc(PLACE, drawn, npc, &area(), &state))
    }

    /// No label lies on another, and none leaves the window's area.
    fn apart(drawn: &[Text]) {
        let edges = |text: &Text| {
            let (x, y, size) = (text.x.value(), text.y.value(), text.size.value());
            (x, y, x + wide(&text.text, as_a_percent(&text.text)) * size, y + TALL * size)
        };
        for (number, one) in drawn.iter().enumerate() {
            let (left, top, right, bottom) = edges(one);
            assert!(right <= 512.0 && bottom <= 400.0, "{one:?}");
            for other in drawn.iter().skip(number + 1) {
                let (other_left, other_top, other_right, other_bottom) = edges(other);
                assert!(right <= other_left || other_right <= left || bottom <= other_top + 1e-6 || other_bottom <= top + 1e-6, "{one:?} {other:?}");
            }
        }
    }

    #[test]
    fn the_npc_price_ends_the_upper_line_and_the_other_labels_stay_as_they_were() {
        let (before, drawn) = both(&row(words(1050.0, Some(1190.0), Some(1300.0)), Some(-12)), "NPC 300", 1.0);
        assert_eq!(lines(&drawn), [vec!["-12%", "1,050", "NPC 300"], vec!["market sold 1,190, listed 1,300"]]);
        let price = drawn.iter().find(|text| text.text == "NPC 300").unwrap();
        assert_eq!((price.colour.as_str(), price.background.as_deref()), (BLACK, Some(WHITE)));
        let others: Vec<Text> = drawn.iter().filter(|text| text.text != "NPC 300").cloned().collect();
        assert_eq!(others, before);
        apart(&drawn);
    }

    #[test]
    fn it_keeps_clear_of_a_percent_that_stands_alone() {
        for (percent, sign) in [("-12%", ""), ("-", "-"), (SPOT, SPOT)] {
            let sign = Beside { sign, ..row(Words::default(), sign.is_empty().then_some(-12)) };
            let (_, drawn) = both(&sign, "NPC 300", 1.0);
            assert_eq!(lines(&drawn), [vec![percent, "NPC 300"]]);
            let [first, npc] = [&drawn[0], &drawn[1]].map(|text| text.x.value());
            assert!(npc >= first + wide(percent, true) * drawn[0].size.value(), "{percent}");
            apart(&drawn);
        }
    }

    #[test]
    fn where_the_only_line_is_full_it_moves_up_and_the_price_stands_below() {
        let hover = Beside { mark: Some(("hover to check", MARK_UNKNOWN)), ..row(words(1_050_000.0, None, None), None) };
        let (before, drawn) = both(&hover, "NPC 10,500", 1.0);
        assert_eq!(lines(&before), [["hover to check", "1.05M, market -"]]);
        assert_eq!(lines(&drawn), [vec!["hover to check", "1.05M, market -"], vec!["NPC 10,500"]]);
        assert_eq!(drawn.iter().map(|text| text.x.value()).collect::<Vec<_>>(), [before[0].x, before[1].x, before[0].x].map(|x| x.value()));
        assert!((drawn[2].y.value() - 174.0).abs() < 1e-9 && drawn[0].y.value() < before[0].y.value());
        apart(&drawn);
        // Two lines fit up to a text size of 1.32
        let (_, drawn) = both(&hover, "NPC 10,500", 1.3);
        assert_eq!(lines(&drawn).len(), 2);
        apart(&drawn);
        // Beyond it the row's own values had no room, and the price takes what they left
        let (before, drawn) = both(&hover, "NPC 10,500", 1.4);
        assert_eq!((lines(&before), lines(&drawn)), (vec![vec!["hover to check"]], vec![vec!["hover to check", "NPC 10,500"]]));
        let (before, drawn) = both(&hover, "NPC 10,500", 1.7);
        assert_eq!((lines(&before), &before), (vec![vec!["hover to check"]], &drawn));
    }

    #[test]
    fn at_a_large_text_size_it_gives_way_to_all_other_labels() {
        let (before, drawn) = both(&row(words(1050.0, Some(1190.0), Some(1300.0)), Some(-12)), "NPC 300", 2.0);
        assert!(!before.is_empty());
        assert_eq!(before, drawn);
        // The upper of two lines is full: the lower one is another label's
        let (before, drawn) = both(&row(words(1050.0, Some(1190.0), Some(1300.0)), Some(-12)), "NPC 999,999+ and much more of it", 1.0);
        assert_eq!((before.len(), &before), (3, &drawn));
        assert_eq!(with_npc(PLACE, Vec::new(), "NPC 300", &area(), &at_size(1.0)), []);
    }
}
