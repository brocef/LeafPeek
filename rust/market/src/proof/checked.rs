//! Questions on checks of equipment and on price groups that no answer book asks by themselves: the steps with which the own shop's visit goes on in a new part, all that a visit's checks say without keeping it, and whether two
//! checks, two visits or two groups are the same. `leafpeek-dev market-questions` makes them by chance, and the Market Analyzer that is written with the plugin kit is held to the answers
//! (`plugins/test/market-checks.test.ts`).

use std::cmp::Ordering;

use types::{Json, Object};

use super::{Its, Run, Wrong, all, by_spot, check, counted, earlier, field, group, list, number, row, rows, sight, spot, told_check, told_held, told_row, truth, whole};
use crate::checks::Checks;
use crate::groups;
use crate::later::Name;
use crate::rows::Row;
use crate::spot::Spot;

const NOT_ITS_FORM: &str = "the question has another form";

/// What the fields of the object do not say: asked with these rows, places, names and another sight.
fn asked(checks: &Checks, step: &Json) -> Option<Json> {
    let places: Vec<Option<Spot>> = step.get("spots")?.list()?.iter().map(spot).collect();
    let read: Vec<Row> = rows(step.get("rows")?)?.into_iter().flatten().collect();
    let held = |(row, spot): (&Row, Option<Spot>)| all([checks.state(row, spot).into(), told_held(checks.held(row, spot))]);
    let named = |name: &Json| checks.one_named(|its| Some(its) == name.text()).into();
    let doubtful = checks.doubtful(&sight(step.get("sight")?)?);
    Some(
        Object::new()
            .with("all", all(checks.iter().map(told_check)))
            .with("numbers", all(checks.iter().map(|check| checks.slot(check).into())))
            .with("own", whole(checks.own().len()))
            .with("certain", checks.certain())
            .with("empty", checks.is_empty())
            .with("one_named", all(step.get("names")?.list()?.iter().map(named)))
            .with("held", all(read.iter().flat_map(|row| places.iter().map(move |spot| (row, *spot))).map(held)))
            .with("last_read", by_spot(&checks.last_read(), |(row, when)| all([told_row(row), (*when).into()])))
            .with("doubtful", all(doubtful.iter().map(|page| page.to_string().into())))
            .into(),
    )
}

impl Run {
    /// A step of a run of checks that no book has.
    pub(super) fn play_part(&mut self, what: &str, step: &Json) -> Result<Object, Wrong> {
        match what {
            "ask" => {
                let found = self.with_checks(step, |checks| asked(checks, step))?.ok_or(NOT_ITS_FORM)?;
                return Ok(Object::new().with("found", found));
            }
            "opened" => self.with_checks(step, Checks::opened)?,
            "together" => self.with_checks(step, Checks::together)?,
            "hold" => {
                let held = |one: &Json| if let [at, its] = one.list()? { Some((spot(at)?, row(its)?)) } else { None };
                let held: Vec<(Spot, Row)> = list(step, "rows")?.iter().map(held).collect::<Option<_>>().ok_or(NOT_ITS_FORM)?;
                self.with_checks(step, |checks| checks.hold(held))?;
            }
            "top now" => {
                let (read, in_place) = (rows(field(step, "rows")?).ok_or("no rows")?, truth(step, "in_place")?);
                self.with_checks(step, |checks| checks.top_now(&read, in_place))?;
            }
            "before" => {
                let (listed, began) = (counted(field(step, "listed")?).ok_or("no rows")?, number(step, "began")?);
                self.with_checks(step, |checks| checks.before(&listed, began))?;
            }
            "next part" | "part from" => {
                let Its::Checks(checks) = &mut self.its else { return Err(format!("{what} of no checks")) };
                if what == "next part" {
                    let next = std::boxed::Box::new(checks.next_part());
                    self.part = Some(std::mem::replace(checks, next));
                } else {
                    checks.part_from(self.part.as_mut().ok_or("no part before this one")?, number(step, "began")?, truth(step, "counts")?);
                }
            }
            _ => return Err(format!("{what} is not known")),
        }
        Ok(Object::new())
    }
}

/// The answer to one of these questions.
pub(super) fn answer(name: &str, given: &Json) -> Result<Json, Wrong> {
    let found = match name {
        "two_checks" => check(field(given, "one")?)
            .zip(check(field(given, "other")?))
            .map(|(one, other)| all([one.shows_as(&other).into(), (one == other).into(), (Name::of(&one) == Name::of(&other)).into()])),
        "two_visits" => earlier(field(given, "one")?)
            .zip(earlier(field(given, "other")?))
            .map(|(one, other)| all([(one == other).into(), (one.ended == other.ended).into(), (one.sold == other.sold).into()])),
        "piece" => {
            let its = check(field(given, "check")?).ok_or(NOT_ITS_FORM)?;
            Some(groups::record(field(given, "name")?.text().unwrap_or_default(), &its).map(|piece| i64::from(piece.id)).into())
        }
        "variation" => Some(all(list(given, "standards")?.iter().filter_map(Json::whole).map(|standard| groups::variation(standard).into()))),
        "groups" => {
            let them = list(given, "groups")?.iter().map(group).collect::<Option<Vec<_>>>().ok_or(NOT_ITS_FORM)?;
            let sign = |order: Ordering| Json::from(i64::from(order as i8));
            let beside = |one: &groups::Group| all(them.iter().map(|other| all([sign(groups::order(one).cmp(&groups::order(other))), (one == other).into()])));
            Some(all([all(them.iter().map(|one| groups::is_average(one).into())), all(them.iter().map(beside))]))
        }
        _ => return Err(format!("the function {name} is not known")),
    };
    found.ok_or_else(|| format!("{name}: {NOT_ITS_FORM}"))
}
