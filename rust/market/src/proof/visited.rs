//! Questions on visits that no answer book asks by themselves: looks at shops whose seller does not read, which Python never had, what sold since an earlier record, and whose shop it is. `leafpeek-dev market-questions` makes
//! them by chance, and the Market Analyzer that is written with the plugin kit is held to the answers (`plugins/test/market-visits.test.ts`).

use std::rc::Rc;

use types::{Json, Object};

use super::{Run, Wrong, context_of, counted, field, number, place, sight, text_of, told_counted, told_sales, told_text, truth, whole};
use crate::looks::{Looks, OneLook, Shared};
use crate::rows::Look;
use crate::visit::own;
use crate::visits::{Record, sold_since, stock_of};

const NOT_ITS_FORM: &str = "the question has another form";

/// A run of looks: the object, and the looks that it has shown.
#[derive(Default)]
pub(super) struct Looked {
    looks: Looks,
    shown: Vec<Shared>,
}

fn told_look(look: &OneLook) -> Object {
    Object::new()
        .with("title", look.title.clone())
        .with("server", told_text(look.server.as_ref()))
        .with("channel", look.channel)
        .with("map", told_text(look.map.as_ref()))
        .with("started", look.started)
        .with("seen", look.seen)
        .with("rows", told_counted(&look.rows))
        .with("number", look.number)
}

impl Looked {
    pub fn told(&self, look: usize) -> Option<Object> {
        self.shown.get(look).map(|look| told_look(&look.borrow()))
    }

    pub fn play(&mut self, what: &str, step: &Json) -> Result<Object, Wrong> {
        let out = match what {
            "see" => {
                let value = field(step, "value")?;
                let look = value.object().map(|_| Look::of(value));
                self.looks.see(look.as_ref(), &context_of(field(step, "context")?), number(step, "now")?, step.get("picture").and_then(Json::number))
            }
            "end" => self.looks.end(),
            "stored" => {
                let look = self.shown.get(place(step, "look")?).ok_or("a look that is not known")?;
                look.borrow_mut().number = step.get("number").and_then(Json::whole);
                None
            }
            _ => return Err(format!("{what} is no step of looks")),
        };
        let out = out.map(|out| {
            self.shown.iter().position(|one| Rc::ptr_eq(one, &out)).unwrap_or_else(|| {
                self.shown.push(out);
                self.shown.len() - 1
            })
        });
        Ok(Object::new().with("out", out.map_or(Json::Null, whole)).with("recorded", self.looks.recorded()).with("title", self.looks.title()))
    }
}

impl Run {
    /// What sold in a visit since a record of the same shop.
    pub(super) fn sold_since(&self, step: &Json) -> Result<Object, Wrong> {
        let visit = self.visits.get(place(step, "visit")?).ok_or("a visit that is not known")?;
        let record = field(step, "record")?;
        let record = match record.object() {
            None => None,
            Some(_) => Some(Record {
                rows: counted(field(record, "rows")?).ok_or(NOT_ITS_FORM)?,
                sight: sight(field(record, "sight")?).ok_or(NOT_ITS_FORM)?,
                by_places: truth(record, "by_places")?,
            }),
        };
        Ok(Object::new().with("found", told_sales(&sold_since(record.as_ref(), &visit.borrow()))))
    }
}

/// The answer to one of these questions.
pub(super) fn answer(name: &str, given: &Json) -> Result<Json, Wrong> {
    match name {
        "own" => {
            let text = |name: &str| given.get(name).and_then(text_of);
            Ok(own(text("seller").as_deref(), text("player").as_deref()).into())
        }
        _ => {
            let rows = counted(field(given, "rows")?).ok_or(NOT_ITS_FORM)?;
            Ok(stock_of(&rows, field(given, "name")?.text().unwrap_or_default(), number(given, "each")?).into())
        }
    }
}
