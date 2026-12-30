//! A plugin's part of the view, as a display draws it. Follows the reader in `leafpeek/host/ui_parts.py`.
//!
//! It never fails, whatever JSON it is given: every part and shape has every field filled in, names that it does not know are passed over, a part that
//! it cannot read is the notice "Needs a newer LeafPeek", and a shape that it cannot read is left out. A tone, a mark, a style or another word is always
//! one of LeafPeek's own (`check::TONES` and so on).

mod kinds;

use super::Number;
use super::check::{
    ANCHORS, BIGGEST, CHART_KINDS, DEEPEST, EARLIEST_TIME, FARTHEST, FEWEST_SPARK, LABEL_STYLES, LATEST_TIME, MARKS, MOST_DECIMALS, MOST_SPARK, SERIES_STYLES, STRONGEST, THICKEST,
    THINNEST, TIME_FORMS, TONES, is_colour,
};
use crate::{Json, Object};

pub use kinds::*;

/// A text. Half a letter in it, which Python carries along and no display can draw, is written as "�".
fn text(value: Option<&Json>) -> Option<String> {
    match value? {
        Json::Text(text) => Some(text.clone()),
        Json::HalfLetter(letters) => Some(letters.iter().map(|&letter| char::from_u32(letter).unwrap_or(char::REPLACEMENT_CHARACTER)).collect()),
        _ => None,
    }
}

/// The word when it is one of these, else `default`.
fn choice(value: Option<&Json>, choices: &[&'static str], default: &'static str) -> &'static str {
    let word = value.and_then(Json::text);
    choices.iter().copied().find(|one| Some(*one) == word).unwrap_or(default)
}

fn tone(value: Option<&Json>) -> &'static str {
    choice(value, &TONES, "neutral")
}

fn mark(value: Option<&Json>) -> &'static str {
    choice(value, &MARKS, "auto")
}

fn truth(value: Option<&Json>, default: bool) -> bool {
    value.and_then(Json::truth).unwrap_or(default)
}

fn number(value: Option<&Json>) -> Option<Number> {
    Number::of(value?)
}

fn whole(value: Option<&Json>, least: i64, most: i64) -> Option<i64> {
    value.and_then(Json::whole).filter(|whole| (least..=most).contains(whole))
}

fn strength(value: Option<&Json>) -> i64 {
    whole(value, 0, STRONGEST).unwrap_or(3)
}

fn colour(value: Option<&Json>) -> Option<String> {
    value.and_then(Json::text).filter(|text| is_colour(text)).map(str::to_owned)
}

/// The objects in a list; none when it is no list.
fn objects(value: Option<&Json>) -> impl Iterator<Item = &Object> {
    value.and_then(Json::list).unwrap_or_default().iter().filter_map(Json::object)
}

/// Each entry of a list that can be read; none when it is no list.
fn each<T>(value: Option<&Json>, read: impl Fn(&Json) -> Option<T>) -> Vec<T> {
    value.and_then(Json::list).unwrap_or_default().iter().filter_map(read).collect()
}

impl Shown {
    /// A text alone.
    pub fn of_text(text: impl Into<String>) -> Self {
        Self {
            text: Some(text.into()),
            number: None,
            decimals: 0,
            price: None,
            approx: false,
            price_range: None,
            time: None,
            time_form: "clock",
            button: None,
            spark: None,
            unit: None,
            note: None,
            tone: "neutral",
            strength: 3,
            mark: "auto",
            chip: false,
            hint: None,
            item: None,
        }
    }

    /// A value with every field filled in. One that cannot be read is an empty text. Follows `read_value`.
    pub fn read(value: Option<&Json>) -> Self {
        if let Some(text) = text(value) {
            return Self::of_text(text);
        }
        let Some(fields) = value.and_then(Json::object) else { return Self::of_text("") };
        let get = |name| fields.get(name);
        let button = |button: &Object| Some(ShownButton { text: text(button.get("text"))?, id: text(button.get("id"))? });
        let mut found = Self {
            text: text(get("text")),
            number: number(get("number")),
            decimals: whole(get("decimals"), 0, MOST_DECIMALS).unwrap_or(0),
            price: number(get("price")).filter(|price| price.value() >= 0.0),
            approx: truth(get("approx"), false),
            price_range: price_range(get("price_range")),
            time: number(get("time")).filter(|time| (EARLIEST_TIME as f64..=LATEST_TIME as f64).contains(&time.value())),
            time_form: choice(get("time_form"), &TIME_FORMS, "clock"),
            button: get("button").and_then(Json::object).and_then(button),
            spark: Some(each(get("spark"), Number::of)).filter(|spark| (FEWEST_SPARK..=MOST_SPARK).contains(&spark.len())),
            unit: text(get("unit")),
            note: text(get("note")),
            tone: tone(get("tone")),
            strength: strength(get("strength")),
            mark: mark(get("mark")),
            chip: truth(get("chip"), false),
            hint: text(get("hint")),
            item: None,
        };
        let there = [found.text.is_some(), found.number.is_some(), found.price.is_some(), found.price_range.is_some(), found.time.is_some(), found.button.is_some()];
        match there.into_iter().filter(|there| *there).count() {
            0 if found.spark.is_none() => found.text = Some(String::new()),
            0 => {}
            1 if found.text.is_some() || found.button.is_some() => found.item = whole(get("item"), 1, BIGGEST),
            1 => {}
            _ => return Self::of_text(""), // more than one figure: which to show is not known
        }
        found
    }
}

fn price_range(value: Option<&Json>) -> Option<(Number, Number)> {
    let [low, high] = value.and_then(Json::list)? else { return None };
    let (low, high) = (Number::of(low)?, Number::of(high)?);
    (0.0 <= low.value() && low.value() <= high.value()).then_some((low, high))
}

fn piece(piece: &Json) -> Option<Piece> {
    let piece = piece.object()?;
    match (text(piece.get("button")), text(piece.get("id"))) {
        (Some(button), Some(id)) => Some(Piece::Button { button, id }),
        _ => text(piece.get("text")).map(Piece::Text),
    }
}

fn parts(value: Option<&Json>, depth: usize) -> Vec<Part> {
    each(value, |part| Some(Part::read_at(part, depth)))
}

impl Part {
    /// Follows `read_part`.
    pub fn read(part: &Json) -> Self {
        Self::read_at(part, 1)
    }

    fn read_at(part: &Json, depth: usize) -> Self {
        let known = part.object().filter(|_| depth <= DEEPEST).and_then(|fields| Some((fields, PartKind::read(fields, depth)?)));
        let Some((fields, kind)) = known else { return Self { tone: "unknown", kind: PartKind::Notice { text: "Needs a newer LeafPeek".to_owned() } } };
        // A missing tone is the part's default (info for a notice); one that is not known is neutral.
        let default = matches!(kind, PartKind::Notice { .. }) && !fields.has("tone");
        Self { tone: if default { "info" } else { tone(fields.get("tone")) }, kind }
    }
}

impl PartKind {
    /// None when a field that it needs is missing or cannot be read.
    fn read(fields: &Object, depth: usize) -> Option<Self> {
        let get = |name| fields.get(name);
        let listed = |name| get(name).filter(|value| value.list().is_some()).map(Some);
        Some(match get("type")?.text()? {
            "row" => Self::Row {
                pieces: each(listed("pieces")?, piece),
                mono: truth(get("mono"), false),
                mark: mark(get("mark")),
                colour: colour(get("colour")),
                wrap: truth(get("wrap"), false),
            },
            "pairs" => Self::Pairs(each(listed("pairs")?, |pair| Some(Pair { label: text(pair.get("label"))?, value: Shown::read(pair.get("value")) }))),
            "stat" => Self::Stat { label: text(get("label"))?, value: Shown::read(get("value")) },
            "progress" => {
                Self::Progress { label: text(get("label"))?, fraction: number(get("fraction")).filter(|fraction| (0.0..=1.0).contains(&fraction.value())), text: text(get("text")) }
            }
            "notice" => Self::Notice { text: text(get("text"))? },
            "table" => Self::Table(table(fields, depth)?),
            "section" => Self::Section { parts: parts(listed("parts")?, depth + 1), title: text(get("title"))?, folded: truth(get("folded"), false) },
            "chart" => Self::Chart(chart(fields, listed("series")?)),
            "chips" => {
                let choice = |one: &Json| Some(Choice { id: text(one.get("id"))?, text: text(one.get("text"))?, count: number(one.get("count")) });
                let choices = each(listed("choices")?, choice);
                let chosen = text(get("chosen")).filter(|chosen| choices.iter().any(|choice| choice.id == *chosen));
                Self::Chips { choices, chosen }
            }
            "input" => Self::Input { id: text(get("id"))?, button: text(get("button"))?, placeholder: text(get("placeholder")), value: text(get("value")) },
            _ => return None,
        })
    }
}

fn table(fields: &Object, depth: usize) -> Option<Table> {
    let get = |name| fields.get(name);
    let columns = get("columns")?.list().filter(|columns| !columns.is_empty())?;
    let columns: Vec<String> = columns.iter().map(|column| text(Some(column)).unwrap_or_default()).collect();
    get("rows")?.list()?;
    let row = |row: &Json| {
        let cells = row.get("cells")?.list()?;
        Some(TableRow {
            cells: (0..columns.len()).map(|at| Shown::read(cells.get(at))).collect(),
            id: text(row.get("id")),
            detail: parts(row.get("detail"), depth + 1),
            tone: tone(row.get("tone")),
        })
    };
    let rows = each(get("rows"), row);
    let sort = get("sort").and_then(|sort| {
        let column = whole(sort.get("column"), 0, columns.len() as i64 - 1)?;
        Some(Sort { column, descending: truth(sort.get("descending"), false) })
    });
    let paged = || {
        let (id, total, offset) = (text(get("id"))?, whole(get("total"), 0, BIGGEST)?, whole(get("offset"), 0, BIGGEST)?);
        (offset + rows.len() as i64 <= total).then_some((id, total, offset))
    };
    let (id, total, offset) = paged().map_or((None, None, None), |(id, total, offset)| (Some(id), Some(total), Some(offset)));
    Some(Table { title: text(get("title")), columns, rows, sort, empty: text(get("empty")), id, total, offset })
}

fn chart(fields: &Object, series: Option<&Json>) -> Chart {
    let get = |name| fields.get(name);
    let one_series = |one: &Json| {
        Some(Series {
            name: text(one.get("name"))?,
            points: each(one.get("points"), point),
            style: choice(one.get("style"), &SERIES_STYLES, "line"),
            tone: tone(one.get("tone")),
            mark: mark(one.get("mark")),
        })
    };
    let reference = |one: &Json| Some(Reference { name: text(one.get("name"))?, value: number(one.get("value"))?, tone: tone(one.get("tone")) });
    let range = |one: &Json| {
        let seconds = match one.get("seconds") {
            None | Some(Json::Null) => None,
            seconds => Some(number(seconds).filter(|seconds| seconds.value() > 0.0)?),
        };
        Some(TimeRange { text: text(one.get("text"))?, seconds })
    };
    let ranges = each(get("ranges"), range);
    let clip = get("clip").and_then(Json::object).map(|clip| Clip { low: number(clip.get("low")), high: number(clip.get("high")) });
    let clip = clip.filter(|clip| match (clip.low, clip.high) {
        (None, None) => false,
        (Some(low), Some(high)) => low.value() <= high.value(),
        _ => true,
    });
    Chart {
        title: text(get("title")),
        kind: choice(get("kind"), &CHART_KINDS, "number"),
        unit: text(get("unit")),
        series: each(series, one_series),
        band: get("band").and_then(|band| Some(Band { name: text(band.get("name"))?, points: each(band.get("points"), low_and_high) })),
        references: each(get("references"), reference),
        range: whole(get("range"), 0, (ranges.len() as i64 - 1).max(0)).unwrap_or(0),
        ranges,
        end: number(get("end")),
        empty: text(get("empty")),
        clip,
    }
}

fn point(value: &Json) -> Option<(Number, Number)> {
    let [time, value] = value.list()? else { return None };
    Some((Number::of(time)?, Number::of(value)?))
}

fn low_and_high(value: &Json) -> Option<(Number, Number, Number)> {
    let [time, low, high] = value.list()? else { return None };
    let (time, low, high) = (Number::of(time)?, Number::of(low)?, Number::of(high)?);
    (low.value() <= high.value()).then_some((time, low, high))
}

impl Shape {
    /// None for a shape of an unknown kind, or one that lacks a field it needs. Follows `read_shape`.
    pub fn read(shape: &Json) -> Option<Self> {
        let get = |name| shape.get(name);
        let place = |name| Number::at_most(get(name)?, FARTHEST);
        let thickness = || number(get("thickness")).filter(|thickness| [THINNEST as f64, THICKEST as f64].contains(&thickness.value())).unwrap_or(Number::Whole(1));
        let kind = match get("shape")?.text()? {
            "outline" => ShapeKind::Outline { x: place("x")?, y: place("y")?, width: place("width")?, height: place("height")?, thickness: thickness() },
            "line" => ShapeKind::Line { x1: place("x1")?, y1: place("y1")?, x2: place("x2")?, y2: place("y2")?, thickness: thickness() },
            "label" => ShapeKind::Label {
                x: place("x")?,
                y: place("y")?,
                text: text(get("text"))?,
                strength: strength(get("strength")),
                mark: mark(get("mark")),
                style: choice(get("style"), &LABEL_STYLES, "plain"),
                size: place("size").filter(|size| size.value() > 0.0).unwrap_or(Number::Whole(12)),
                anchor: choice(get("anchor"), &ANCHORS, "top-left"),
                background: colour(get("background")),
            },
            _ => return None,
        };
        Some(Self { tone: tone(get("tone")), colour: colour(get("colour")), kind })
    }
}

/// The groups that a plugin's part of the view declares. Where two have one name, the last one counts, in the place of the first. Follows `groups_of`.
pub fn groups_of(plugin: &Json) -> Vec<Group> {
    let mut found: Vec<Group> = Vec::new();
    for group in objects(plugin.get("groups")) {
        let Some(name) = text(group.get("name")) else { continue };
        let group = Group { name, description: text(group.get("description")).unwrap_or_default(), shown: truth(group.get("shown"), true) };
        match found.iter_mut().find(|other| other.name == group.name) {
            Some(other) => *other = group,
            None => found.push(group),
        }
    }
    found
}

/// Whether a shape or part is drawn while the plugin's groups are shown or hidden so. A group that the plugin does not declare counts as shown. Follows
/// `_holds`.
fn holds(entry: &Json, groups: &[Group], chosen: &dyn Fn(&str) -> Option<bool>) -> bool {
    let shown = |name: &str| chosen(name).unwrap_or_else(|| groups.iter().find(|group| group.name == name).is_none_or(|group| group.shown));
    let when = entry.get("when").and_then(Json::object);
    when.is_none_or(|when| when.iter().all(|(name, wanted)| shown(name) == truth(Some(wanted), true)))
}

/// Of each part of the panel that `read` gives, its number in the view's panel, which has those of the hidden groups too.
pub fn numbers_of(plugin: &Json, chosen: &dyn Fn(&str) -> Option<bool>) -> Vec<usize> {
    let groups = groups_of(plugin);
    let panel = plugin.get("panel").and_then(Json::list).unwrap_or_default();
    panel.iter().enumerate().filter(|(_, part)| holds(part, &groups, chosen)).map(|(number, _)| number).collect()
}

/// A plugin's part of the view. What belongs to a hidden group is left out: `chosen` says what the display's player chose for a group, or None, and then
/// the group is as the plugin declares it. Follows `read`.
pub fn read(plugin: &Json, chosen: &dyn Fn(&str) -> Option<bool>) -> Read {
    let groups = groups_of(plugin);
    let holds = |entry: &Json| holds(entry, &groups, chosen);
    let all = |name| plugin.get(name).filter(|parts| parts.list().is_some()).map(|found| parts(Some(found), 1));
    Read {
        panel: each(plugin.get("panel"), |part| holds(part).then(|| Part::read(part))),
        web_panel: all("web_panel"),
        overview: all("overview"),
        shapes: each(plugin.get("shapes"), |shape| Shape::read(shape).filter(|_| holds(shape))),
    }
}
