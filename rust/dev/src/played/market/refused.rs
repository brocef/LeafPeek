//! Evenings on a database that refuses each visit of one shop, as `rust/books/market-held.jsonl.gz` has them: a plugin has to say so in its log, and to hold no other
//! visit up for it. The database has a trigger that refuses such a row, which lies in it from the start. So a player of this book, in whatever language, needs nothing
//! but to lay it.
//!
//! That older book also has another program that holds the database now and then. A plugin of the kit has its database for itself, so this is left out here.

use std::path::Path;
use std::rc::Rc;
use std::sync::Arc;

use market::store::{Outside, Store};
use types::{Json, Object};

use super::evening::ME;
use super::{chance, earlier};
use crate::played::Run;

/// The evenings of the older book in which the refused shop is opened. In its others nobody comes by it, so they say nothing of it.
const BEFORE: [&str; 6] = ["held 1:", "held 1002:", "held 1003:", "held 1004:", "held 1005:", "held 1010:"];

/// The numbers of the evenings by chance: the first 30 with at most 75 messages in which the shop is refused and a visit of another one is written afterwards.
const KEPT: [u64; 30] = [22, 38, 56, 168, 311, 345, 352, 365, 422, 430, 513, 549, 573, 614, 629, 646, 654, 661, 689, 705, 728, 760, 795, 842, 983, 989, 1020, 1028, 1063, 1090];

/// The shops that such an evening comes by, of which one is refused.
const SHOPS: [&str; 4] = ["SellerA", "SellerB", "SellerC", ME];

/// The database as today's plugin makes it, empty, which refuses the visits of this seller.
fn refusing(seller: &str) -> Result<Json, String> {
    let store = Store::in_memory(Outside::new(Rc::new(|| 0.0), Arc::new(files::Memory::new(|| 0.0)))).map_err(|why| format!("{why:?}"))?;
    let mut schema = store.schema().map_err(|why| why.to_string())?;
    // A table goes before its indexes
    schema.sort_by_key(|[kind, ..]| kind != "table");
    let trigger = format!("create trigger refuses before insert on visits when new.seller = '{seller}' begin select raise(abort, 'no visits of this seller'); end");
    let schema: Json = schema.into_iter().map(|[.., sql]| sql).chain([trigger]).map(Json::from).collect();
    Ok(Object::new().with("schema", schema).with("rows", Object::new()).into())
}

pub fn by_chance(number: u64) -> Result<Run, String> {
    let seller = SHOPS.get((number % 4) as usize).copied().unwrap_or(ME);
    Ok(chance::on(format!("refused by chance {number}: {seller}"), number, Some(refusing(seller)?)))
}

pub fn runs() -> Result<Vec<Run>, String> {
    let file = Path::new(env!("CARGO_MANIFEST_DIR")).join("../books/market-held.jsonl.gz");
    let mut found = Vec::new();
    for (name, mut begun, mut steps) in earlier::evenings(&file, "market-held")? {
        if !BEFORE.iter().any(|before| name.starts_with(before)) {
            continue;
        }
        let seller = begun.get("refuses").and_then(Json::text).ok_or(format!("{name}: nobody is refused"))?.to_owned();
        if let Json::Object(begun) = &mut begun {
            begun.set("database", refusing(&seller)?);
        }
        // Every evening here ends with a goodbye anyway
        steps.pop_if(|step| step.get("message").and_then(|message| message.get("type")?.text()) == Some("goodbye"));
        found.push(earlier::run(&format!("before: {name}"), &begun, &steps).ok_or(format!("{name}: a message has another form than is known here"))?);
    }
    if found.len() != BEFORE.len() {
        return Err(format!("{} of {} evenings of the older book are there", found.len(), BEFORE.len()));
    }
    for number in KEPT {
        found.push(by_chance(number)?);
    }
    Ok(found)
}
