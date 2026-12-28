//! What a player may see of a text, and the search patterns that this needs.

use std::collections::hash_map::Entry;

use overlay::hide::{Computer, Hide, Named};
use python::pattern::Pattern;

use super::{Json, Made, Object, count, text, truth, whole};

/// The folders with their names, and where each really lies.
fn made<'a>(given: &Json, made: &'a mut Made) -> Result<&'a Hide, String> {
    let folders = given.get("folders").ok_or("no folders")?;
    match made.hides.entry(folders.written()) {
        Entry::Occupied(found) => Ok(found.into_mut()),
        Entry::Vacant(place) => {
            let mut named = Vec::new();
            for folder in folders.list().ok_or("no list of folders")? {
                let [folder, name, ..] = folder.list().unwrap_or_default() else { return Err("a folder without a name".to_string()) };
                named.push(Named { folder: folder.text().unwrap_or_default().to_string(), name: name.text().unwrap_or_default().to_string() });
            }
            let real = |folder: &str| {
                let one = folders.list()?.iter().filter_map(Json::list).find(|one| one.first().and_then(Json::text) == Some(folder))?;
                one.get(2)?.text().map(str::to_string)
            };
            Ok(place.insert(Hide::new(&named, &real).map_err(|unknown| unknown.to_string())?))
        }
    }
}

pub fn hide(given: &Json, all: &mut Made) -> Result<Json, String> {
    let hide = made(given, all)?;
    let (words, theirs, longest) = (text(given, "text")?, truth(given, "theirs")?, count(given, "longest")?);
    let (start, cut) = hide.start(words, theirs, longest, truth(given, "cut")?);
    Ok(Json::List(vec![hide.hide(words, theirs, longest).into(), start.into(), cut.into()]))
}

pub fn patterns(given: &Json, all: &mut Made) -> Result<Json, String> {
    let hide = made(given, all)?;
    let mut patterns: Vec<(String, &Pattern)> = hide.patterns();
    patterns.sort_by(|(one, _), (other, _)| one.cmp(other));
    let patterns: Object = patterns.into_iter().map(|(name, pattern)| (name, pattern.text().into())).collect();
    Ok(Object::new().with("patterns", patterns).with("longest", whole(hide.longest())).with("legend", hide.legend()).into())
}

pub fn for_host(given: &Json) -> Result<Json, String> {
    let texts = |name: &str| -> Vec<String> { given.get(name).and_then(Json::list).unwrap_or_default().iter().filter_map(Json::text).map(str::to_string).collect() };
    let computer = Computer { package: text(given, "package")?.to_string(), program: texts("program"), home: given.get("home").and_then(Json::text).map(str::to_string) };
    let hide = Hide::for_host(text(given, "folder")?, &texts("plugins"), &computer, &|_| None).map_err(|unknown| unknown.to_string())?;
    Ok(hide.legend().into())
}

/// Where a pattern is found in a text, each time with the places of its groups.
pub fn pattern(given: &Json, made: &mut Made) -> Result<Json, String> {
    let key = (text(given, "pattern")?.to_string(), truth(given, "any_case")?);
    let pattern = match made.patterns.entry(key) {
        Entry::Occupied(found) => found.into_mut(),
        Entry::Vacant(place) => {
            let pattern = Pattern::new(&place.key().0, place.key().1).map_err(|unknown| unknown.to_string())?;
            place.insert(pattern)
        }
    };
    let letters: Vec<char> = text(given, "text")?.chars().collect();
    let groups = count(given, "groups")?;
    let place = |place: Option<std::ops::Range<usize>>| place.map_or(Json::Null, |place| Json::List(vec![whole(place.start), whole(place.end)]));
    Ok(pattern.all(&letters).map(|found| Json::List((0..=groups).map(|group| place(found.group(group))).collect())).collect())
}
