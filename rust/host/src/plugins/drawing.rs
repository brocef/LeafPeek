//! A plugin's drawing as the view holds it. Follows `Drawing`.

use std::collections::{BTreeMap, BTreeSet};

use reader::tables::icons;
use types::protocol::Fact;
use types::ui::check::{At, Checked, Count, FARTHEST, MOST_DATA, check_explains, check_grouped, check_limits, check_panel, check_shape, items_in, with_texts};
use types::{Json, Object};

use crate::following::{Follows, Moved};
use crate::settings::Group;

/// What a plugin tells: a reader, a part and a code, for all parts with it; or these with the facts of one part.
pub type Told = (String, String, String, Option<Vec<(String, Json)>>);

/// Checked JSON; nothing in it that was not checked. Shared with every view.
#[derive(Debug, Clone, Default, PartialEq)]
pub struct Drawing {
    pub shapes: Vec<Json>,
    pub panel: Vec<Json>,
    /// Parts that a web page draws in place of the panel; None when the plugin sent none.
    pub web_panel: Option<Vec<Json>>,
    /// For programs and web pages.
    pub data: Json,
    /// What a report of development mode keeps of the plugin. No display and no web page gets it.
    pub report: Json,
    /// By the number of a part of the panel, what does not read and is told there: what `types::ui::check::check_explains` gives.
    pub explains: BTreeMap<usize, Vec<Told>>,
    /// The item numbers that its tables name, gathered once here, so that no view has to look through it.
    pub items: BTreeSet<i64>,
    /// Parts of the plugin's own card on a web page's Overview; None when the plugin sent none.
    pub overview: Option<Vec<Json>>,
}

/// The ID whose icon shows an item, given by its ID or its name: `leafpeek.tables.icons.find`.
fn icon(item: &Json) -> Option<i64> {
    match item {
        Json::Whole(id) => icons::find_id((*id).try_into().ok()?),
        Json::Text(name) => icons::find_named(name),
        _ => None,
    }
    .map(i64::from)
}

/// A place moved by so many pixels. A whole number stays one. None where no shape can stand, since the overlay would refuse the whole drawing for it.
fn moved(at: &Json, by: i64) -> Option<Json> {
    let to = match at {
        Json::Whole(at) => Json::Whole(at.checked_add(by)?),
        other => Json::Fraction(other.number()? + by as f64),
    };
    to.number().is_some_and(|to| to.abs() <= FARTHEST as f64).then_some(to)
}

fn as_json(parts: Vec<Object>) -> Vec<Json> {
    parts.into_iter().map(Json::Object).collect()
}

impl Drawing {
    /// The drawing in a plugin's `draw` message, or why it could not be drawn: the same for every plugin, whoever wrote it. The reason names the place by
    /// position and LeafPeek's own field names, never a value or an unknown key, which may be text read from the game, such as another player's name.
    pub fn of(message: &Json, groups: &[Group]) -> Result<Self, String> {
        Self::counted(message, groups).map(|(drawing, _)| drawing)
    }

    /// The same, with how much the message holds of what the limits count.
    pub fn counted(message: &Json, groups: &[Group]) -> Result<(Self, Count), String> {
        let Some(message) = message.object() else { return Err("the drawing is not an object".to_string()) };
        for name in ["shapes", "panel"] {
            if message.get(name).and_then(Json::list).is_none() {
                return Err(format!("the drawing's {name} is not a list"));
            }
        }
        let mut count = Count::default();
        let checked = Self::checked(message, groups, &mut count).map_err(|wrong| wrong.text)?;
        let data = message.get("data").unwrap_or(&Json::Null);
        // The plugins in Rust have it in their data. One that says itself what it is, if only null, means that
        let report = message.get("report").or_else(|| data.get("report")).unwrap_or(&Json::Null);
        if !data.is_plain() {
            return Err("its data cannot be sent as JSON".to_string());
        }
        if data.written_in_letters().len() > MOST_DATA {
            return Err("too much data".to_string());
        }
        if !report.is_plain() {
            return Err("its report cannot be sent as JSON".to_string());
        }
        if report.written_in_letters().len() > MOST_DATA {
            return Err("too large a report".to_string());
        }
        // Copied only now: too many of them would hold up the host
        Ok((Self { data: data.clone(), report: report.clone(), ..checked }, count))
    }

    fn checked(message: &Object, groups: &[Group], count: &mut Count) -> Checked<Self> {
        let names: Vec<&str> = groups.iter().map(|group| group.name.as_str()).collect();
        let list = |name: &str| message.get(name).filter(|given| !given.is_null());
        let mut shapes = Vec::new();
        for (number, entry) in (1..).zip(list("shapes").and_then(Json::list).unwrap_or_default()) {
            let place = At::top("shape", number);
            shapes.push(check_grouped(entry, &place, count, Some(&names), |entry, count| check_shape(entry, &place, count))?);
        }
        let panel = check_panel(list("panel").unwrap_or(&Json::Null), count, "panel", Some(&names), &icon)?;
        let on_the_game = *count;
        // One that tells nothing is counted by no other look, and costs its time too
        count.entries += list("explains").and_then(Json::list).map_or(0, |all| all.iter().filter(|one| one.get("of").and_then(Json::list).is_some_and(<[Json]>::is_empty)).count());
        let explains = list("explains").map(|given| check_explains(given, panel.len(), count)).transpose()?.unwrap_or_default();
        // Counted with the panel: one drawing's limits hold all its lists
        let web_panel = list("web_panel").map(|given| check_panel(given, count, "web panel", None, &icon)).transpose()?;
        let overview = list("overview").map(|given| check_panel(given, count, "overview", None, &icon)).transpose()?;
        check_limits(count)?;
        // Once more as the overlay counts what it gets, which is this without the lists for web pages and with today's rows turned into parts
        check_limits(&Count { entries: on_the_game.entries + on_the_game.turned, ..on_the_game })?;
        let mut items = items_in(&panel);
        items.extend([&web_panel, &overview].into_iter().flatten().flat_map(|parts| items_in(parts)));
        let fact = |(name, fact): (String, Fact)| {
            (
                name,
                match fact {
                    Fact::Whole(number) => Json::Whole(number),
                    Fact::Word(word) => Json::Text(word),
                },
            )
        };
        let told = |one: types::ui::check::Told| (one.reader, one.part, one.code, one.facts.map(|facts| facts.into_iter().map(fact).collect()));
        Ok(Self {
            shapes: as_json(shapes),
            panel: as_json(panel),
            web_panel: web_panel.map(as_json),
            data: Json::Null, // these two are looked at last
            report: Json::Null,
            explains: explains.into_iter().map(|(at, all)| (at, all.into_iter().map(told).collect())).collect(),
            items,
            overview: overview.map(as_json),
        })
    }

    /// The drawing with every text of its panels changed, as for a plugin's log: an error that the plugin library shows there can name a file.
    pub(super) fn with_texts(self, change: &dyn Fn(&str) -> String) -> Self {
        let clean = |parts: Vec<Json>| parts.iter().map(|part| with_texts(part, change)).collect::<Vec<_>>();
        Self { panel: clean(self.panel), web_panel: self.web_panel.map(clean), overview: self.overview.map(clean), ..self }
    }

    /// The drawing as it was checked: nothing in it that was not, and only the new forms. Its shapes still say what they follow.
    pub fn to_json(&self) -> Json {
        self.with_shapes(self.shapes.clone(), |_| true)
    }

    /// The drawing as displays get it, with its shapes in their places. `place` says how far a shape is to be moved that follows something, or None while it
    /// is hidden. No display is told what a shape follows. `wants` says of each field whether it is given at all.
    pub fn in_place(&self, place: impl Fn(&Follows) -> Option<Moved>, wants: impl Fn(&str) -> bool) -> Json {
        let shape = |shape: &Json| {
            let (Some(fields), Some(follows)) = (shape.object(), shape.get("follows")) else { return Some(shape.clone()) };
            let by = place(&Follows::of(follows)?)?; // one that nobody can place is hidden too
            let mut fields = fields.clone();
            fields.remove("follows");
            for (name, by) in [("x", by.0), ("y", by.1), ("x1", by.0), ("y1", by.1), ("x2", by.0), ("y2", by.1)] {
                if let Some(at) = fields.get_mut(name).filter(|_| by != 0) {
                    *at = moved(at, by)?;
                }
            }
            Some(fields.into())
        };
        self.with_shapes(self.shapes.iter().filter_map(shape).collect(), wants)
    }

    fn with_shapes(&self, shapes: Vec<Json>, wants: impl Fn(&str) -> bool) -> Json {
        let mut found = Object::new().with("shapes", shapes);
        let mut give = |name: &str, make: &dyn Fn() -> Json| {
            if wants(name) {
                found.set(name, make());
            }
        };
        give("panel", &|| self.panel.clone().into());
        give("web_panel", &|| self.web_panel.clone().into());
        give("overview", &|| self.overview.clone().into());
        give("data", &|| self.data.clone());
        give("explains", &|| self.explains.keys().filter_map(|&at| i64::try_from(at).ok()).map(Json::Whole).collect());
        found.into()
    }
}
