//! What the pictures of a recording show, and what rests on it.

#![allow(clippy::indexing_slicing)]

mod common;

use std::collections::{BTreeMap, BTreeSet};
use std::path::Path;

use common::{World, pixels, window, words as said};
use files::Files;
use leafpeek_frames::cutting::{self, Purpose};
use leafpeek_frames::recording::{Folder, Writer, read_entries};
use leafpeek_frames::shown::{Shown, pictures, ranges};
use leafpeek_frames::{Problem, labels};
use types::Json;

const WHOLE: &str = "/recordings/whole";
const PART: &str = "/recordings/part";

fn set<T: Ord + From<&'static str>>(words: &[&'static str]) -> BTreeSet<T> {
    words.iter().map(|word| T::from(word)).collect()
}

/// A recording with ten pictures, one a second.
fn whole() -> Result<World, Problem> {
    let world = World::new();
    let mut writer = Writer::new(&world.tools, Path::new(WHOLE), "", Some(0.0), Folder::New)?;
    for second in 0..10_u8 {
        writer.frame(&pixels(second), second.into(), &window(), None)?;
    }
    writer.close()?;
    Ok(world)
}

/// The header with all that was said later, and what it shows.
fn told(world: &World, path: &str) -> Result<(Json, Option<Shown>), Problem> {
    let header = read_entries(&*world.files, Path::new(path)).next().transpose()?.unwrap_or(Json::Null);
    let shown = Shown::of(&header)?;
    Ok((header, shown))
}

fn change(world: &World, path: &str, change: impl FnOnce(&mut Shown)) -> Result<Shown, Problem> {
    Shown::change(&*world.files, Path::new(path), change)
}

/// Own shop in the pictures 1 to 8, equipment in 2 and 3, and, said by somebody, the window To sell in 4 to 6.
fn kept(world: &World) -> Result<Shown, Problem> {
    let found = BTreeMap::from([("own-shop".to_owned(), (1..=8).collect()), ("equipment".to_owned(), BTreeSet::from([2, 3])), ("inventory".to_owned(), BTreeSet::new())]);
    change(world, WHOLE, |shown| {
        shown.read_again("0.5.0", &found);
        shown.add(&set(&["to-sell"]), &(4..=6).collect());
    })
}

fn numbered(world: &World, path: &str) -> Result<Vec<leafpeek_frames::shown::Numbered>, Problem> {
    let entries = read_entries(&*world.files, Path::new(path)).collect::<Result<Vec<_>, _>>()?;
    pictures(&entries[1..])
}

#[test]
fn words_are_shown_together_only_where_one_picture_has_them_all() -> Result<(), Problem> {
    let world = whole()?;
    let shown = kept(&world)?;
    assert_eq!(told(&world, WHOLE)?.1.as_ref(), Some(&shown));
    let among = numbered(&world, WHOLE)?;
    assert_eq!((among.len(), among[3].number, among[3].time, among[3].size), (10, 4, 3.0, (4, 3)));
    assert_eq!(shown.together(["own-shop", "to-sell"], &among), BTreeSet::from([4, 5, 6]));
    // Both are in the recording, but in no picture together
    assert_eq!(shown.together(["equipment", "to-sell"], &among), BTreeSet::new());
    assert!(shown.looked_for("inventory") && !shown.shows("inventory", 1));
    assert!(!shown.looked_for("bundles"));
    Ok(())
}

#[test]
fn a_part_shows_the_same_words_in_the_same_pictures_and_nothing_rests_on_it() -> Result<(), Problem> {
    let world = whole()?;
    kept(&world)?;
    cutting::needed(&*world.files, Path::new(WHOLE), "leafpeek.work/x")?;
    let purpose = Purpose { category: "shop", notes: "" };
    assert_eq!(cutting::cut(&*world.files, Path::new(WHOLE), Path::new(PART), (4.0, 9.0), purpose)?, 6);
    let (header, shown) = told(&world, PART)?;
    let (shown, among) = (shown.unwrap_or_default(), numbered(&world, PART)?);
    assert_eq!((among[0].number, among[0].time), (5, 0.0));
    assert_eq!(shown.together(["own-shop", "to-sell"], &among), BTreeSet::from([5, 6]));
    assert_eq!(shown.together(["equipment"], &among), BTreeSet::new());
    assert_eq!(header.get("needed_by"), None);
    // A word added to the part keeps those that it has from the recording it was cut from
    change(&world, PART, |shown| shown.add(&set(&["bundles"]), &BTreeSet::from([9])))?;
    assert_eq!(told(&world, PART)?.1.unwrap_or_default().together(["own-shop", "to-sell"], &among), BTreeSet::from([5, 6]));
    Ok(())
}

#[test]
fn reading_again_keeps_what_somebody_said_and_describing_keeps_all() -> Result<(), Problem> {
    let world = whole()?;
    let path = Path::new(WHOLE);
    kept(&world)?;
    change(&world, WHOLE, |shown| shown.read_again("0.6.0", &BTreeMap::from([("own-shop".to_owned(), BTreeSet::from([1]))])))?;
    cutting::needed(&*world.files, path, "leafpeek.work/x")?;
    cutting::needed(&*world.files, path, "tests/one.rs")?;
    cutting::needed(&*world.files, path, "leafpeek.work/x")?;
    cutting::describe(&*world.files, path, "shop", Some("Two rows"))?;
    let (header, found) = told(&world, WHOLE)?;
    let found = found.unwrap_or_default();
    assert_eq!((found.read_with.as_deref(), found.words()), (Some("0.6.0"), set(&["own-shop", "to-sell"])));
    assert!(found.shows("to-sell", 5) && found.shows("own-shop", 1) && !found.shows("own-shop", 2));
    assert_eq!((header.get("category").and_then(Json::text), header.get("notes").and_then(Json::text)), (Some("shop"), Some("Two rows")));
    let listed = |world: &World| cutting::listing(&*world.files, Path::new("/recordings")).map(|all| all.found[0].needed_by.clone());
    assert_eq!(listed(&world)?, Ok(vec!["leafpeek.work/x".to_owned(), "tests/one.rs".to_owned()]));
    assert_eq!(cutting::not_needed(&*world.files, path)?, ["leafpeek.work/x", "tests/one.rs"]);
    assert_eq!(listed(&world)?, Ok(Vec::new()));
    assert!(labels::read(&*world.files, path)?.is_empty());
    Ok(())
}

#[test]
fn what_was_looked_for_and_not_seen_is_kept_and_takes_back_what_was_added() -> Result<(), Problem> {
    let world = whole()?;
    kept(&world)?;
    change(&world, WHOLE, |shown| shown.not_seen(&set(&["to-sell", "bundles", "equipment"])))?;
    let found = told(&world, WHOLE)?.1.unwrap_or_default();
    assert!(found.looked_for("bundles") && found.looked_for("to-sell"));
    assert!(!found.shows("to-sell", 5) && found.shows("own-shop", 5));
    assert!(!found.shows("equipment", 2), "somebody looked, and LeafPeek was wrong");
    Ok(())
}

#[test]
fn a_damaged_list_of_words_is_told_as_a_damaged_recording() -> Result<(), Problem> {
    for shows in ["3", "{\"read\": []}", "{\"added\": {\"to-sell\": 4}}", "{\"read\": {\"own-shop\": [[1]]}}", "{\"read\": {\"own-shop\": [[-1, 2]]}}"] {
        let world = whole()?;
        world.put(&format!("{WHOLE}/about.json"), &format!("{{\"shows\": {shows}}}")).map_err(|why| Problem::Fault(why.to_string()))?;
        let why = told(&world, WHOLE).err().map(said);
        assert_eq!(why.as_deref(), Some("the recording is damaged: shows in its about.json is not as LeafPeek writes it"), "{shows}");
    }
    Ok(())
}

#[test]
fn numbers_become_ranges() {
    assert_eq!(ranges(&BTreeSet::from([1, 2, 3, 7, 9, 10])), [(1, 3), (7, 7), (9, 10)]);
    assert_eq!(ranges(&BTreeSet::new()), []);
}

fn about(world: &World) -> String {
    let data = world.files.files.read(&Path::new(WHOLE).join("about.json")).unwrap_or_default();
    String::from_utf8_lossy(&data).into_owned()
}

#[test]
fn what_a_later_leafpeek_keeps_stays() -> Result<(), Problem> {
    let world = whole()?;
    world.put(&format!("{WHOLE}/about.json"), r#"{"shows": {"later": {"a": [1]}, "read": {}}, "other": 5}"#).map_err(|why| Problem::Fault(why.to_string()))?;
    kept(&world)?;
    let said = Json::parse(&about(&world)).map_err(Problem::Value)?;
    assert_eq!(said.get("other").and_then(Json::whole), Some(5));
    assert_eq!(said.get("shows").and_then(|shows| shows.get("later")).map(Json::written).as_deref(), Some(r#"{"a": [1]}"#));
    Ok(())
}

#[test]
fn two_programs_that_say_something_at_once_both_keep_it() -> Result<(), Problem> {
    let folder = std::env::temp_dir().join(format!("leafpeek-abouts-{}", std::process::id()));
    let path = folder.join("one");
    let fault = |why: std::io::Error| Problem::Fault(why.to_string());
    std::fs::create_dir_all(&path).map_err(fault)?;
    std::fs::write(path.join("recording.jsonl"), "{\"type\": \"header\", \"format\": 1}\n").map_err(fault)?;
    std::thread::scope(|scope| {
        let program = |who: usize| {
            let path = &path;
            move || (0..25).try_for_each(|number| cutting::needed(&files::Disk, path, &format!("{who}-{number}")))
        };
        let all: Vec<_> = (0..4).map(|who| scope.spawn(program(who))).collect();
        all.into_iter().try_for_each(|one| one.join().unwrap_or_else(|_| Err(Problem::Fault("a program broke off".to_owned()))))
    })?;
    let header = read_entries(&files::Disk, &path).next().transpose()?.unwrap_or(Json::Null);
    let names: Vec<_> = files::Disk.list(&path).map_err(fault)?.iter().filter_map(|path| Some(path.file_name()?.to_string_lossy().into_owned())).collect();
    std::fs::remove_dir_all(&folder).map_err(fault)?;
    assert_eq!(cutting::needed_by(&header)?.len(), 100);
    assert_eq!(names, ["about.json", "recording.jsonl"]);
    Ok(())
}

#[test]
fn what_is_said_is_on_the_disk_before_it_takes_the_place_of_the_old() -> Result<(), Problem> {
    let world = whole()?;
    kept(&world)?;
    let before = about(&world);
    world.files.done.lock().unwrap_or_else(std::sync::PoisonError::into_inner).clear();
    world.files.when(|_, what, _| if what == "rename" { Err(std::io::ErrorKind::PermissionDenied.into()) } else { Ok(()) });
    assert!(cutting::needed(&*world.files, Path::new(WHOLE), "leafpeek.work/x").is_err());
    let done = world.files.done.lock().unwrap_or_else(std::sync::PoisonError::into_inner).clone();
    assert_eq!(done.iter().filter_map(|line| line.split(' ').next()).collect::<Vec<_>>(), ["held", "write", "sync", "rename", "remove"]);
    assert_ne!(done[1], "write about.json.new", "its name is its own");
    assert_eq!((about(&world), world.names(WHOLE)), (before, vec!["about.json".to_owned(), "frames".to_owned(), "recording.jsonl".to_owned()]));
    Ok(())
}
