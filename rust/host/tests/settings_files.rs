//! Settings files that a power cut left empty, and how a new one comes to its place. What Python answers too is in the books `settings.jsonl.gz` and
//! `host-plugins.jsonl.gz`.

use std::io;
use std::path::Path;
use std::sync::{Arc, Mutex, PoisonError};

use files::{Files, Memory};
use leafpeek_host::data_folder::{chosen, data_folder};
use leafpeek_host::given::Pause;
use leafpeek_host::held::Shelf;
use leafpeek_host::settings::{File, Setting, Value, core_declarations, core_setting};

mod hooked;
use hooked::{Hook, Hooked};

type Tried = Result<(), Box<dyn std::error::Error>>;

const CORE: &str = "/player/settings/core.yaml";
const COPY: &str = "/player/settings/core.broken-20261227-174500.yaml";

fn shelf(files: Arc<dyn Files>) -> Shelf {
    Shelf::plain(files, Arc::new(|| "20261227-174500".to_owned()))
}

fn quick() -> Pause {
    Arc::new(|_| ())
}

fn core(files: Arc<dyn Files>) -> File {
    File::new(Path::new(CORE), "settings/core.yaml", "LeafPeek", core_declarations().0, shelf(files), quick(), false)
}

fn text(text: &str) -> Value {
    Value::Text(text.to_owned())
}

/// The core's file in memory with this content, if any.
fn disk(content: Option<&[u8]>) -> io::Result<Arc<Memory>> {
    let files = Arc::new(Memory::new(|| 0.0));
    files.make_folders(Path::new("/player/settings"))?;
    if let Some(content) = content {
        files.write(Path::new(CORE), content)?;
    }
    Ok(files)
}

/// The names of the calls that the files heard, but for those that only look.
type Heard = Arc<Mutex<Vec<String>>>;

/// Files that note each call that changes something, and refuse `sync` as often as there are errors for it.
fn noted(files: Arc<Memory>, errors: Vec<io::Error>) -> (Arc<Hooked>, Heard) {
    let (heard, errors) = (Heard::default(), Mutex::new(errors));
    let notes = heard.clone();
    let hook: Hook = Box::new(move |what, path| {
        if !matches!(what, "read" | "about" | "make_folders") {
            let name = path.file_name().unwrap_or_default().to_string_lossy();
            notes.lock().unwrap_or_else(PoisonError::into_inner).push(format!("{what} {name}"));
        }
        let mut errors = errors.lock().unwrap_or_else(PoisonError::into_inner);
        if what == "sync" && !errors.is_empty() { Err(errors.remove(0)) } else { Ok(()) }
    });
    (Arc::new(Hooked { files, hook }), heard)
}

fn calls(heard: &Heard) -> Vec<String> {
    std::mem::take(&mut *heard.lock().unwrap_or_else(PoisonError::into_inner))
}

#[test]
fn an_empty_file_at_the_start_is_told_and_stays_until_a_change_sets_it_aside() -> Tried {
    let files = disk(Some(b""))?;
    let mut file = core(files.clone());
    assert_eq!(file.open(1, None), ["settings/core.yaml cannot be read: it is empty; using the defaults"]);
    assert_eq!(files.read(Path::new(CORE))?, b"", "nothing is written over it");
    let (_, told) = file.set("font_set", text("windows"));
    assert_eq!(told, ["settings/core.yaml cannot be read, so it is kept as core.broken-20261227-174500.yaml"]);
    assert_eq!(files.read(Path::new(COPY))?, b"");
    assert!(String::from_utf8(files.read(Path::new(CORE))?)?.contains("font_set: windows"));
    assert!(core(files).open(1, None).is_empty(), "the next start finds a good file");
    Ok(())
}

/// What a power cut can leave as well, on Windows above all.
#[test]
fn a_file_of_nothing_but_zeros_is_told_too() -> Tried {
    let told = core(disk(Some(&[0; 300]))?).open(1, None);
    assert!(matches!(told.as_slice(), [told] if told.starts_with("settings/core.yaml cannot be read: ")), "{told:?}");
    Ok(())
}

#[test]
fn a_file_that_is_not_there_is_an_ordinary_first_start() -> Tried {
    let files = disk(None)?;
    assert!(core(files.clone()).open(1, None).is_empty());
    assert!(!files.read(Path::new(CORE))?.is_empty() && !files.exists(Path::new(COPY)));
    Ok(())
}

#[test]
fn a_file_emptied_while_leafpeek_runs_keeps_the_values_that_it_had() -> Tried {
    let files = disk(Some(b"data_folder: /records\n"))?;
    let mut file = core(files.clone());
    file.open(1, None);
    files.write(Path::new(CORE), b"")?;
    file.check(1.0);
    let (changed, told) = file.check(2.0);
    assert!(changed.is_empty(), "{changed:?}");
    assert_eq!(told, ["settings/core.yaml cannot be read: it is empty; keeping the values it had"]);
    file.set("font_set", text("windows"));
    let now = String::from_utf8(files.read(Path::new(CORE))?)?;
    assert!(now.contains("data_folder: /records") && now.contains("font_set: windows"), "{now}");
    Ok(())
}

#[test]
fn a_new_file_is_on_the_disk_before_it_takes_the_old_one_s_place() -> Tried {
    let (files, heard) = noted(disk(None)?, Vec::new());
    let mut file = core(files);
    file.open(1, None);
    let whole = ["write .core.yaml.tmp", "sync .core.yaml.tmp", "replace .core.yaml.tmp"];
    assert_eq!(calls(&heard), whole);
    assert!(file.set("font_set", text("windows")).1.is_empty());
    assert_eq!(calls(&heard), whole);
    Ok(())
}

#[test]
fn a_disk_that_cannot_bring_a_file_to_itself_is_written_all_the_same() -> Tried {
    for kind in [io::ErrorKind::InvalidInput, io::ErrorKind::Unsupported] {
        let files = disk(None)?;
        let (hooked, heard) = noted(files.clone(), vec![kind.into()]);
        assert!(core(hooked).open(1, None).is_empty());
        assert_eq!(calls(&heard).len(), 3, "at the first try");
        assert!(files.exists(Path::new(CORE)));
    }
    Ok(())
}

/// A virus scanner on Windows has the new file open for a moment, or for longer.
#[test]
fn a_new_file_that_another_program_has_open_is_tried_again_and_then_saved_as_it_is() -> Tried {
    let held = || io::Error::from(io::ErrorKind::PermissionDenied);
    for (errors, syncs) in [(vec![held()], 2), (vec![held(), held(), held()], 3)] {
        let files = disk(None)?;
        let (hooked, heard) = noted(files.clone(), errors);
        assert!(core(hooked).open(1, None).is_empty());
        let heard = calls(&heard);
        assert_eq!(heard.iter().filter(|one| one.starts_with("sync")).count(), syncs, "{heard:?}");
        assert!(files.exists(Path::new(CORE)));
    }
    Ok(())
}

#[test]
fn a_new_file_that_does_not_reach_the_disk_takes_nobody_s_place() -> Tried {
    let old = b"data_folder: /records\n";
    let files = disk(Some(old))?;
    let full = || io::Error::from(io::ErrorKind::StorageFull);
    let (hooked, heard) = noted(files.clone(), vec![full(), full(), full()]);
    let told = core(hooked).open(1, None);
    assert!(matches!(told.as_slice(), [told] if told.contains("could not be saved")), "{told:?}");
    assert_eq!(files.read(Path::new(CORE))?, old);
    assert_eq!(files.list(Path::new("/player/settings"))?.len(), 1, "the new one is gone");
    assert!(!calls(&heard).iter().any(|one| one.starts_with("replace")));
    Ok(())
}

const PACE: &str = "pictures_per_second";

/// The pace as `leafpeek run` declares it: its own usual number holds until the player chooses.
fn with_the_pace(files: Arc<dyn Files>, usual: i64) -> File {
    let declared = core_declarations().0.into_iter().map(|one| if one.name == PACE { Setting { default: Value::Whole(usual.into()), automatic: true, ..one } } else { one });
    File::new(Path::new(CORE), "settings/core.yaml", "LeafPeek", declared.collect(), shelf(files), quick(), false)
}

fn whole(number: i64) -> Value {
    Value::Whole(number.into())
}

#[test]
fn the_pace_goes_from_1_to_20_or_has_no_limit() -> Tried {
    let pace = core_setting(PACE).ok_or("no pace")?;
    let taken: Vec<i64> = (-30..=40).filter(|number| pace.fit(&whole(*number)).is_some()).collect();
    assert_eq!(taken, [-1].into_iter().chain(1..=20).collect::<Vec<_>>());
    assert_eq!(pace.fit(&Value::Float(1.5)), None);
    assert_eq!(pace.allowed(), "a whole number from 1 to 20, or -1 for no limit");
    assert!(pace.description.chars().count() <= 200 && !pace.description.contains('\n'), "as long as any setting's may be");
    let others = core_declarations().0.into_iter().filter(|one| one.name != PACE);
    assert!(others.into_iter().all(|one| one.no_limit.is_none() && !one.allowed().contains("no limit")));
    Ok(())
}

#[test]
fn no_limit_is_kept_in_the_file_and_a_number_that_does_not_fit_gives_the_usual_one() -> Tried {
    let files = disk(None)?;
    let mut file = with_the_pace(files.clone(), 10);
    file.open(1, None);
    assert!(file.set(PACE, whole(-1)).1.is_empty());
    let now = String::from_utf8(files.read(Path::new(CORE))?)?;
    assert!(now.contains("(a whole number from 1 to 20, or -1 for no limit, or auto; default: auto)\npictures_per_second: -1\n"), "{now}");
    for (written, holds) in [("-1", -1), ("20", 20), ("1", 1), ("0", 10), ("-2", 10), ("21", 10), ("1.5", 10)] {
        let mut file = with_the_pace(disk(Some(format!("{PACE}: {written}\n").as_bytes()))?, 10);
        let told = file.open(1, None);
        assert_eq!(file.value(PACE), Some(&whole(holds)), "{written}");
        let refused = format!("settings/core.yaml: {PACE} must be a whole number from 1 to 20, or -1 for no limit, or auto, not {written}; using 10");
        assert_eq!(told, if written == holds.to_string() { vec![] } else { vec![refused] });
    }
    Ok(())
}

/// 0.2 and 0.3 wrote `auto` until the player chose, so their usual 4 stands in no file as a number.
#[test]
fn a_file_of_an_older_leafpeek_gets_the_new_usual_pace_and_a_chosen_4_stays() -> Tried {
    let old = [
        include_str!("../../books/old-settings/0.1.0/core.yaml"),
        include_str!("../../books/old-settings/0.2.0/core.yaml"),
        include_str!("../../books/old-settings/0.3.0/core.yaml"),
    ];
    for old in old {
        let files = disk(Some(old.as_bytes()))?;
        let mut file = with_the_pace(files.clone(), 10);
        assert_eq!((file.open(1, None), file.value(PACE)), (vec![], Some(&whole(10))), "{old}");
        file.set("font_set", text("windows"));
        assert!(String::from_utf8(files.read(Path::new(CORE))?)?.contains("pictures_per_second: auto\n"), "it is still nobody's choice");
    }
    for number in [1, 4, 5] {
        let chosen = old[2].replace("pictures_per_second: auto", &format!("pictures_per_second: {number}"));
        let files = disk(Some(chosen.as_bytes()))?;
        let mut file = with_the_pace(files.clone(), 10);
        assert_eq!((file.open(1, None), file.value(PACE)), (vec![], Some(&whole(number))));
        file.set("font_set", text("windows"));
        assert!(String::from_utf8(files.read(Path::new(CORE))?)?.contains(&format!("pictures_per_second: {number}\n")));
    }
    Ok(())
}

/// Else nothing would be saved, without a word: the records would go to a folder that is not there.
#[test]
fn a_data_folder_that_cannot_be_made_is_told_and_the_leafpeek_folder_is_used() -> Tried {
    let files = disk(Some(b"data_folder: ~/records\n"))?;
    let (leafpeek, home) = (Path::new("/player"), Path::new("/home"));
    files.write(home, b"a file, not a folder")?;
    let (folder, why) = chosen("~/records", leafpeek, home, files.as_ref(), true);
    assert_eq!(folder, leafpeek);
    assert!(why.starts_with("data_folder '~/records' cannot be made (") && why.ends_with("; using /player"), "{why}");
    let found = data_folder(leafpeek, home, &shelf(files.clone()), &quick(), true).map_err(|why| format!("{why:?}"))?;
    assert_eq!(found, leafpeek);
    assert_eq!(chosen("~/records", leafpeek, home, files.as_ref(), false).0, home.join("records"), "only looked at, nothing is made");
    Ok(())
}
