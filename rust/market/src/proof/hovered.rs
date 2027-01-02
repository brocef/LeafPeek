//! Questions on hovers and on the item under the mouse that no answer book asks by themselves: what the numbers of a description fit, whether two sights are the same, and what `Places` and `UnderMouse` are asked between two
//! pictures. `leafpeek-dev market-questions` makes them by chance, and the Market Analyzer that is written with the plugin kit is held to the answers (`plugins/test/market-hovers.test.ts`).

use types::Json;

use super::{
    Box, Hovers, Its, Run, Wrong, all, at_row, check, field, list, number, numbers, on_rows, opened, page_at, rows, spot, told_codes, told_numbers, told_row, truth, unread,
};
use crate::checks::{Checks, Picture};
use crate::hovers::{Numbers, Open};
use crate::spot::Spot;
use crate::under_mouse::{self, UnderMouse};

const NOT_ITS_FORM: &str = "the question has another form";

fn asked_of_hovers(places: &Hovers, step: &Json) -> Option<Json> {
    let row = |at: &Json| Some(places.row_at(spot(at)?).map_or(Json::Null, told_row));
    let waits = |one: &Json| if let [its, on] = one.list()? { Some(places.waits(&numbers(its)?, &on_rows(on)?).into()) } else { None };
    let found: Option<Vec<Json>> = step.get("spots")?.list()?.iter().map(row).collect();
    let waiting: Option<Vec<Json>> = step.get("hovers")?.list()?.iter().map(waits).collect();
    Some(all([all(found?), all(waiting?)]))
}

fn asked_of_under(under: &UnderMouse, step: &Json, now: f64) -> Option<Json> {
    let its = |name: &str| step.get(name)?.list();
    let spoke = |one: &Json| under.spoke_against(check(one).as_ref()).into();
    let told = |one: &Json| Some(under.told_of(&at_row(one)?, now).into());
    let spots: Vec<Option<Spot>> = its("spots")?.iter().map(spot).collect();
    let is_of = |one: &Json| numbers(one).map(|numbers| all(spots.iter().map(|spot| under.is_of(&numbers, *spot).into())));
    let told: Option<Vec<Json>> = its("rows")?.iter().map(told).collect();
    let is_of: Option<Vec<Json>> = its("numbers")?.iter().map(is_of).collect();
    Some(all([under.name(now).into(), all(its("checks")?.iter().map(spoke)), all(told?), all(is_of?)]))
}

impl Run {
    /// A question that no book has to all hovers of a list, or to what is under the mouse.
    pub(super) fn ask_of_the_mouse(&self, step: &Json) -> Result<Json, Wrong> {
        let found = match &self.its {
            Its::Hovers(places) => asked_of_hovers(places, step),
            Its::Under(under) => asked_of_under(under, step, number(step, "now")?),
            _ => None,
        };
        found.ok_or_else(|| NOT_ITS_FORM.to_owned())
    }
}

/// `Checks::one_named`, asked as a hover asks it, after each picture of the shop.
fn one_named(looks: &[Json], its: &Numbers) -> Result<Json, Wrong> {
    let mut checks = Checks::default();
    let mut found = Vec::new();
    for look in looks {
        let read = rows(field(look, "rows")?).ok_or("no rows")?;
        let spots: Vec<Option<Spot>> = list(look, "spots")?.iter().map(spot).collect();
        checks.see(&Picture {
            rows: &read,
            whole: truth(look, "whole")?,
            spots: &spots,
            now: number(look, "now")?,
            page: page_at(field(look, "page")?),
            pages: field(look, "pages")?.whole(),
            number: field(look, "number")?.whole(),
            followed: truth(look, "followed")?,
            taken: truth(look, "taken")?,
        });
        found.push(checks.one_named(|name| its.may_be_called(name)).into());
    }
    Ok(all(found))
}

/// The answer to one of these questions.
pub(super) fn answer(name: &str, given: &Json) -> Result<Json, Wrong> {
    let sight =
        |name: &str| -> Result<std::boxed::Box<Box>, Wrong> { if let Some(Open::Sight(sight)) = opened(field(given, name)?) { Ok(sight) } else { Err(NOT_ITS_FORM.to_owned()) } };
    Ok(match name {
        "numbers" => {
            let its = Numbers::of(field(given, "value")?);
            let fits = |name: &Json| name.text().map(|name| all([its.fit(name).into(), its.may_be_called(name).into()]));
            all([told_numbers(&its), its.read().into(), its.needs_check().into(), all(list(given, "names")?.iter().filter_map(fits))])
        }
        "agree" => {
            let its = numbers(field(given, "numbers")?).ok_or(NOT_ITS_FORM)?;
            all(list(given, "checks")?.iter().filter_map(check).map(|check| its.agree(&check).into()))
        }
        "two_sights" => {
            let (one, other) = (sight("one")?, sight("other")?);
            all([(one == other).into(), (one.numbers == other.numbers).into()])
        }
        "codes" => {
            let unread = unread(field(given, "unread")?).ok_or(NOT_ITS_FORM)?;
            told_codes(&under_mouse::codes(&under_mouse::numbers_unread(&unread)))
        }
        "one_named" => one_named(list(given, "looks")?, &numbers(field(given, "numbers")?).ok_or(NOT_ITS_FORM)?)?,
        _ => return Err(format!("the function {name} is not known")),
    })
}
