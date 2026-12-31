//! The runs that `rust/books/tracker.jsonl` has of the counting rule alone, each shown to the whole plugin: a look at a tab becomes a picture of the inventory, and
//! what was told becomes a message of the game. What the plugin answers is recorded anew, since it adds rules of its own.

use std::collections::BTreeSet;

use reader::tables::items::{self, Category};
use types::protocol::send;
use types::{Inventory, Json, Object, Slot, Value};

use super::earlier::lines;
use super::evenings::{FIELD, map};
use super::settings;
use crate::played::Run;
use crate::played::messages::{HERO, Shown, Writing};
use crate::played::playing::Of;

/// The moment that is 0 in those runs.
pub const ZERO: f64 = 1000.0;
/// The inventory's place in the picture.
pub const WINDOW: types::Place = (900, 120, 176, 290);

/// A leaf that is first read twice 2.06 seconds after the first look began: that look has just settled, so the leaf is a gain.
const AT_THE_LIMIT: &str = r#"{"tab": "etc", "start": 0.0, "steps": [
    ["look", 0.0, "whole", {PLACES}], ["look", 0.51, "whole", {}], ["look", 1.02, "whole", {}], ["look", 1.53, "whole", {}],
    ["look", 2.04, "whole", {"0": ["Leaf", 6]}], ["look", 2.57, "whole", {}], ["look", 3.07, "whole", {}]]}"#;

pub fn runs() -> Result<Vec<Run>, String> {
    let empty: Vec<String> = (1..30).map(|place| format!("\"{place}\": 0")).collect();
    let at_the_limit = Json::parse(&AT_THE_LIMIT.replace("PLACES", &format!("\"0\": [\"Leaf\", 5], {}", empty.join(", "))))?;
    let cases = lines("tracker_bag")?;
    // Some of them have the same name
    let numbered = (1..).zip(&cases).map(|(number, (name, arguments, _))| (format!("counting {number}: {name}"), arguments));
    let numbered = numbered.chain([("counting: a leaf just after the first look settled".to_owned(), &at_the_limit)]);
    numbered.map(|(name, arguments)| run(&name, arguments, Besides::Nothing).ok_or(format!("{name}: a step has another form than is known here"))).collect()
}

/// What a run has besides what the book has.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Besides {
    Nothing,
    /// The plugin draws no thing of which nothing was gained, nor whether its count is checked. So one more of everything that lies in the bag is picked up and told
    /// just before this look, counted from 0.
    OneMore(usize),
    /// The session ends just before this look.
    End(usize),
    /// The two other tabs are shown first, empty. Only then can the sum of all items be sure.
    OtherTabs,
}

/// One of the book's runs, by its place among them, from 1. None where there is no such run or look.
pub fn with(case: usize, besides: Besides) -> Option<Run> {
    static CASES: std::sync::LazyLock<Vec<(String, Json, Json)>> = std::sync::LazyLock::new(|| lines("tracker_bag").unwrap_or_default());
    let (name, arguments, _) = CASES.get(case.checked_sub(1)?)?;
    let looks = arguments.get("steps")?.list()?.iter().filter(|step| step.list().and_then(<[Json]>::first).and_then(Json::text) == Some("look")).count();
    let also = match besides {
        Besides::OneMore(look) if look <= looks => format!(", one more of everything before look {}", look + 1),
        Besides::End(look) if look < looks => format!(", with End before look {}", look + 1),
        Besides::OtherTabs => ", after the other tabs".to_owned(),
        Besides::Nothing => String::new(),
        _ => return None,
    };
    run(&format!("counting {case}: {name}{also}"), arguments, besides)
}

/// The places with one more of each of these names, in the first place that has it.
fn with_more(places: &[Json], more: &BTreeSet<String>) -> Vec<Json> {
    let mut left = more.clone();
    let of = |place: &Json| Some((place.list()?.first()?.text()?.to_owned(), place.list()?.get(1)?.whole()?));
    let mut one = |place: &Json| match of(place) {
        Some((name, count)) if left.remove(&name) => Json::List(vec![name.into(), (count + 1).into()]),
        _ => place.clone(),
    };
    places.iter().map(&mut one).collect()
}

/// Null where nobody knows, 0 for an empty place, "?" for a thing without a name, else the name and the count.
fn slot(told: &Json, tab: &str) -> Option<Slot> {
    Some(match told {
        Json::Null => Slot { covered: Some(true), ..Slot::default() },
        Json::Whole(_) => Slot { empty: true, ..Slot::default() },
        Json::Text(_) => Slot { covered: Some(false), ..Slot::default() },
        told => {
            let [name, count] = told.list()? else { return None };
            Slot { name: Some(name.text()?.to_owned()), count: count.whole().filter(|_| tab != "equip"), ..Slot::default() }
        }
    })
}

/// A session that was kept before, with what the run's first steps say of its items.
fn kept(steps: &[Json], tab: &str) -> Option<Json> {
    let mut items = Vec::new();
    for step in steps.iter().filter_map(Json::list) {
        let [what, name, count, used, told] = step else { continue };
        if what.text() == Some("keep") {
            let item = Object::new().with("name", name.clone()).with("game_id", Json::Null).with("count", count.clone()).with("tab", tab);
            items.push(Json::from(item.with("used", used.clone()).with("by_messages", told.clone())));
        }
    }
    let session = Object::new().with("started", "2026-12-27T18:00:00-05:00").with("seconds", 60).with("exp", 0).with("exp_lost", 0).with("mesos", 0);
    (!items.is_empty()).then(|| Json::from(Json::from(session.with("items", items)).written_in_letters()))
}

/// What `item_gained` carries, as `helpers::Gains` tells it.
pub fn gained(name: &str, count: i64, tab: &str) -> Vec<(&'static str, types::Data)> {
    let category = match tab {
        "equip" => Category::Equip,
        "use" => Category::Use,
        _ => Category::Etc,
    };
    let found = items::identify(name, category);
    let ids: Vec<i64> = found.map(|found| found.ids.iter().copied().map(i64::from).collect()).unwrap_or_default();
    let id = found.and_then(items::Item::id).map(i64::from);
    vec![("item", found.map_or(name, |found| found.name).into()), ("count", count.into()), ("category", category.name().into()), ("id", id.into()), ("ids", ids.into())]
}

/// A picture of play in which the character stands still.
pub fn play(now: f64) -> Shown {
    let mut shown = Shown::at(now);
    shown.bar(&HERO);
    shown.map(map(FIELD));
    shown
}

fn tell_one_more(writing: &mut Writing, places: &[Json], tab: &str, now: f64) -> BTreeSet<String> {
    let names: BTreeSet<String> = places.iter().filter_map(|place| Some(place.list()?.first()?.text()?.to_owned())).collect();
    for name in &names {
        writing.told("item_gained", now + 0.01, gained(name, 1, tab));
    }
    names
}

fn look(places: &[Json], tab: &str, part: &Json, now: f64) -> Option<Shown> {
    let mut shown = play(now);
    let slots = places.iter().map(|place| slot(place, tab)).collect::<Option<_>>()?;
    shown.set("inventory", Value::Inventory(Inventory { tab: Some(tab.to_owned().into()), slots, mesos: None }));
    match (part.text(), part.whole()) {
        (Some(whole), _) => shown.set("inventory_part", Value::Text(whole.to_owned())),
        (_, Some(row)) => shown.set("inventory_part", Value::Whole(row)),
        _ => {} // it does not read
    }
    shown.area("inventory", WINDOW, "");
    Some(shown)
}

fn run(name: &str, arguments: &Json, besides: Besides) -> Option<Run> {
    let (tab, steps) = (arguments.get("tab")?.text()?, arguments.get("steps")?.list()?);
    let mut writing = Writing::new(Of::Tracker, name);
    writing.beside().date = Some("2026-12-27T19:58:07-05:00".to_owned());
    let kept = kept(steps, tab);
    let begins = if kept.is_some() { "Resume" } else { "Start session" };
    kept.into_iter().for_each(|kept| writing.beside().laid.set("current.json", kept));
    writing.hello(settings(false, 2));
    // Some of those runs begin after their first look, which no player can do
    let first = steps.iter().filter_map(|step| step.list()?.get(1)?.number()).next();
    let start = arguments.get("start")?.number()?;
    let start = first.map_or(start, |first| first.min(start));
    let mut now = ZERO + start;
    writing.picture(play(now - 0.25));
    writing.same_picture(now); // the session begins at the time of the first look
    writing.click(begins);
    if besides == Besides::OtherTabs {
        for other in ["equip", "use", "etc"].into_iter().filter(|other| *other != tab) {
            for _ in 0..2 {
                writing.picture(look(&vec![0.into(); 30], other, &"whole".into(), now)?);
                now += 0.25;
            }
        }
    }
    let begun = now - ZERO - start;
    let mut earlier = 0.0;
    let (mut places, mut ended, mut out_of_sight) = (vec![Json::Null; 30], false, false);
    let (mut more, mut looks, mut part_then) = (BTreeSet::new(), 0, Json::Null);
    for step in steps {
        let (what, given) = step.list()?.split_first()?;
        match (what.text()?, given) {
            ("look", [time, part, changes]) => {
                if besides == Besides::OneMore(looks) {
                    more = tell_one_more(&mut writing, &places, tab, now);
                }
                if besides == Besides::End(looks) && !ended {
                    writing.click_on_nothing("End");
                    ended = true;
                }
                looks += 1;
                // Those runs show the tab a minute after End, when the plugin has kept the session and looks no more
                let time = ZERO + begun + time.number()?;
                if ended && time - earlier - now > 50.0 {
                    earlier += 60.0;
                }
                now = time - earlier;
                for (place, told) in changes.object()?.iter() {
                    *places.get_mut(place.parse::<usize>().ok()?)? = told.clone();
                }
                (part_then, out_of_sight) = (part.clone(), false);
                writing.picture(look(&with_more(&places, &more), tab, part, now)?);
            }
            ("told", [time, name, count]) => {
                let time = ZERO + begun + time.number()? - earlier;
                writing.told("item_gained", time, gained(name.text()?, count.whole()?, tab));
                writing.same_picture(time);
            }
            // Those runs say it at every picture, without a time
            ("closed", []) => {
                if !std::mem::replace(&mut out_of_sight, true) {
                    writing.picture(play(now + 0.01));
                }
            }
            ("forget", _) => ["Pause", "Resume"].into_iter().for_each(|button| writing.click_on_nothing(button)),
            ("ending", []) => {
                if !ended {
                    writing.click_on_nothing("End");
                }
                ended = true;
            }
            ("keep", _) => {}
            _ => return None,
        }
    }
    if besides == Besides::OneMore(looks) {
        more = tell_one_more(&mut writing, &places, tab, now);
        for later in [0.5, 1.0] {
            writing.picture(look(&with_more(&places, &more), tab, &part_then, now + later)?);
        }
        now += 1.0;
    }
    if ended {
        writing.picture(play(now + 61.0)); // by now the session is in the file
    }
    writing.message(send::goodbye());
    Some(writing.done())
}
