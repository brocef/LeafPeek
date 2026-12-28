//! Cutting on the computer's own disk, where a picture can have two names: whatever happens meanwhile, no recording loses a picture, and a part that is reported
//! as good is whole. Python has no such tests.

mod common;

use std::fs;
use std::io;
use std::path::PathBuf;
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
use std::thread;

use common::{Gate, Watched, locked};
use files::{Disk, Files};
use leafpeek_frames::Problem;
use leafpeek_frames::cutting::{Purpose, cut};
use leafpeek_frames::labels;
use types::Json;

type Done = Result<(), Box<dyn std::error::Error>>;

const PURPOSE: Purpose = Purpose { category: "checking", notes: "" };
const PICTURES: [&str; 3] = ["frames/000001.png", "frames/000002.png", "frames/000003.png"];

/// A folder of a test's own, which goes with it.
struct Folder(PathBuf);

impl Folder {
    /// With the recordings `a` and `b` in it, whose pictures differ in size too.
    fn new() -> io::Result<Self> {
        static MADE: AtomicUsize = AtomicUsize::new(0);
        let folder = std::env::temp_dir().join(format!("leafpeek-cutting-{}-{}", std::process::id(), MADE.fetch_add(1, Ordering::SeqCst)));
        let made = Self(folder);
        for name in ["a", "bb"] {
            let path = made.0.join(name);
            fs::create_dir_all(path.join("frames"))?;
            let mut lines = "{\"type\": \"header\", \"format\": 1}\n".to_owned();
            for (second, picture) in PICTURES.iter().enumerate() {
                fs::write(path.join(picture), format!("{name} {second}"))?;
                lines += &format!("{{\"type\": \"frame\", \"t\": {second}.0, \"file\": \"{picture}\"}}\n");
            }
            fs::write(path.join("recording.jsonl"), lines)?;
        }
        Ok(made)
    }

    fn at(&self, name: &str) -> PathBuf {
        self.0.join(name)
    }

    fn cut(&self, files: &dyn Files, source: &str, target: &str) -> Result<usize, Problem> {
        cut(files, &self.at(source), &self.at(target), (0.0, 2.0), PURPOSE)
    }

    /// The names in it, `.` and all.
    fn names(&self) -> io::Result<Vec<String>> {
        Ok(Disk.list(&self.0)?.iter().map(|path| path.file_name().unwrap_or_default().to_string_lossy().into_owned()).collect())
    }

    /// Whether the recording at `name` has all pictures of the recording `whose`.
    fn holds(&self, name: &str, whose: &str) -> bool {
        PICTURES.iter().enumerate().all(|(second, picture)| fs::read(self.at(name).join(picture)).is_ok_and(|data| data == format!("{whose} {second}").as_bytes()))
    }
}

impl Drop for Folder {
    fn drop(&mut self) {
        _ = fs::remove_dir_all(&self.0);
    }
}

/// The first cut is held just before its first picture, and again before its entries, while another does all its work.
#[test]
fn two_cuts_to_one_name_at_once_harm_neither_recording_nor_the_part() -> Done {
    for held_at in [("link", "000001.png"), ("link", "000003.png"), ("write", "recording.jsonl")] {
        for other in ["a", "bb"] {
            let folder = Arc::new(Folder::new()?);
            let (files, gate) = (Watched::of(Disk), Arc::new(Gate::default()));
            let held = gate.clone();
            files.when(move |_, what, path| {
                if what == held_at.0 && path.ends_with(held_at.1) {
                    held.come();
                }
                Ok(())
            });
            let of_first = folder.clone();
            let first = thread::spawn(move || of_first.cut(&files, "a", "part"));
            gate.wait_for_it();
            let second = folder.cut(&Disk, other, "part");
            gate.open();
            let first = first.join().map_err(|_| "the first cut broke")?;
            assert!(matches!(second, Ok(3)), "{held_at:?}, {other}: {second:?}");
            assert!(first.as_ref().is_err_and(Problem::is_exists), "{held_at:?}, {other}: {first:?}");
            assert!(folder.holds("a", "a") && folder.holds("bb", "bb"), "a recording lost a picture: {held_at:?}, {other}");
            assert!(folder.holds("part", other), "{held_at:?}, {other}");
            assert_eq!(folder.names()?, ["a", "bb", "part"]);
        }
    }
    Ok(())
}

/// In the place of a picture there is a second name of another recording's.
#[test]
fn a_picture_that_is_there_is_never_written_into() -> Done {
    // The second time on a disk that knows no second names
    for refuses in [false, true] {
        let folder = Folder::new()?;
        let (files, others) = (Watched::of(Disk), folder.at("bb").join(PICTURES[0]));
        files.when(move |_, what, path| {
            if what == "link" && path.ends_with("000001.png") {
                fs::hard_link(&others, path)?;
                if refuses {
                    return Err(io::ErrorKind::Unsupported.into());
                }
            }
            Ok(())
        });
        let done = folder.cut(&files, "a", "part");
        assert!(done.as_ref().is_err_and(Problem::is_exists), "{done:?}");
        assert!(folder.holds("a", "a") && folder.holds("bb", "bb"));
        assert_eq!(folder.names()?, ["a", "bb"]);
    }
    Ok(())
}

#[test]
fn a_part_is_copied_where_a_disk_knows_no_second_names() -> Done {
    let folder = Folder::new()?;
    let files = Watched::of(Disk);
    files.when(|_, what, _| if what == "link" { Err(io::ErrorKind::Unsupported.into()) } else { Ok(()) });
    assert_eq!(folder.cut(&files, "a", "part")?, 3);
    assert!(folder.holds("part", "a"));
    assert_eq!(Disk.names(&folder.at("part").join(PICTURES[0]))?, 1);
    Ok(())
}

/// Something takes a picture of the part away, or half of it, at the last moment.
#[test]
fn a_part_that_lost_a_picture_is_not_reported_as_good() -> Done {
    for cut_off in [false, true] {
        let folder = Folder::new()?;
        let (files, once) = (Watched::of(Disk), AtomicBool::new(false));
        files.when(move |_, what, path| {
            if what == "sync" && path.ends_with("frames") && !once.swap(true, Ordering::SeqCst) {
                let picture = path.join("000002.png");
                fs::remove_file(&picture)?;
                if cut_off {
                    fs::write(&picture, "a")?;
                }
            }
            Ok(())
        });
        let done = folder.cut(&files, "a", "part");
        let why = done.err().map(|why| why.to_string());
        assert_eq!(why.as_deref(), Some("1 pictures of this part were lost while it was made, such as frames/000002.png; nothing was cut"));
        assert_eq!(folder.names()?, ["a", "bb"]);
        assert!(folder.holds("a", "a"));
    }
    Ok(())
}

#[test]
fn every_file_of_a_part_is_on_the_disk_before_the_cut_is_done() -> Done {
    let folder = Folder::new()?;
    fs::write(folder.at("a/labels.jsonl"), "{\"frame\": \"frames/000001.png\", \"checked_by\": null}\n")?;
    let files = Watched::of(Disk);
    folder.cut(&files, "a", "part")?;
    let done = locked(&files.done).clone();
    let last = |what: &str| done.iter().rposition(|one| one == what).ok_or_else(|| format!("no {what}: {done:?}"));
    let named = done.iter().position(|one| one.starts_with("rename .part.unfinished-")).ok_or("no rename")?;
    for (made, name) in [("link", "000001.png"), ("link", "000002.png"), ("link", "000003.png"), ("write", "recording.jsonl"), ("write", "labels.jsonl.tmp")] {
        let synced = last(&format!("sync {name}"))?;
        assert!(last(&format!("{made} {name}"))? < synced && synced < named, "{name}: {done:?}");
    }
    assert!(last("sync frames")? < named);
    let of_all = format!("sync {}", folder.0.file_name().unwrap_or_default().to_string_lossy());
    assert!(named < last(&of_all)?, "its name is on the disk too: {done:?}");

    // What the disk refuses to keep is no part
    for refused in ["000002.png", "recording.jsonl"] {
        files.when(move |_, what, path| if what == "sync" && path.ends_with(refused) { Err(io::Error::other("the disk fails")) } else { Ok(()) });
        assert!(folder.cut(&files, "a", "other").is_err(), "{refused}");
        assert_eq!(folder.names()?, ["a", "bb", "part"]);
    }
    // Under its name already: it stays, and the player is told to keep the other one
    let all = folder.0.clone();
    files.when(move |_, what, path| if what == "sync" && path == all { Err(io::Error::other("the disk fails")) } else { Ok(()) });
    let why = folder.cut(&files, "a", "other").err().map(|why| why.to_string()).unwrap_or_default();
    assert!(why.contains("do not delete a (the disk fails)"), "{why}");
    assert!(folder.holds("other", "a"));
    Ok(())
}

#[test]
fn what_broken_off_cuts_left_is_removed_and_what_a_cut_is_building_in_is_not() -> Done {
    let folder = Folder::new()?;
    let left = |digits: &str| format!(".older.unfinished-{digits}");
    let [dead, no_lock, only_lock, alive] = ["0000000000000001", "0000000000000002", "0000000000000003", "0000000000000004"].map(left);
    for name in [&dead, &no_lock, &alive, ".part.unfinished", ".older.unfinished-of-mine"] {
        fs::create_dir_all(folder.at(name).join("frames"))?;
        fs::hard_link(folder.at("bb").join(PICTURES[0]), folder.at(name).join(PICTURES[0]))?;
    }
    for name in [&dead, &only_lock] {
        fs::write(folder.at(&format!("{name}.lock")), "")?;
    }
    let held = Disk.hold(&folder.at(&format!("{alive}.lock")), true)?;
    folder.cut(&Disk, "a", "part")?;
    let lock = format!("{alive}.lock");
    assert_eq!(folder.names()?, [&*alive, &*lock, ".older.unfinished-of-mine", "a", "bb", "part"]);
    assert!(folder.at(&alive).join(PICTURES[0]).exists());
    assert!(folder.holds("bb", "bb"));
    // Its cut ended without a word, as when the program is ended by force
    drop(held);
    folder.cut(&Disk, "a", "part-2")?;
    assert_eq!(folder.names()?, [".older.unfinished-of-mine", "a", "bb", "part", "part-2"]);
    Ok(())
}

/// Another cut takes the file for a leftover just after it was made, and removes it before this cut looks.
#[test]
fn a_cut_whose_lock_is_taken_away_begins_anew() -> Done {
    let folder = Folder::new()?;
    let (files, once) = (Watched::of(Disk), AtomicBool::new(false));
    files.when(move |_, what, path| if what == "held" && !once.swap(true, Ordering::SeqCst) { fs::remove_file(path) } else { Ok(()) });
    assert_eq!(folder.cut(&files, "a", "part")?, 3);
    let done = locked(&files.done).clone();
    let begun = |what: &str| done.iter().filter(|done| done.starts_with(&format!("{what} .part.unfinished-"))).count();
    assert_eq!((begun("held"), begun("make")), (2, 1), "no folder is made without its lock: {done:?}");
    assert_eq!(folder.names()?, ["a", "bb", "part"]);
    Ok(())
}

const LABEL: &str = "{\"frame\": \"frames/000001.png\", \"checked_by\": \"me\"}\n";

/// Labels are made by hand. The source is deleted once its pictures have their second names; or its labels go first, before the cut could read them.
#[test]
fn a_part_whose_source_disappears_has_its_labels_or_is_refused() -> Done {
    let folder = Folder::new()?;
    fs::write(folder.at("a/labels.jsonl"), LABEL)?;
    let (files, gone) = (Watched::of(Disk), folder.at("a"));
    files.when(move |_, what, path| if what == "write" && path.ends_with("recording.jsonl") { fs::remove_dir_all(&gone) } else { Ok(()) });
    assert_eq!(folder.cut(&files, "a", "part")?, 3);
    let labels = labels::read(&Disk, &folder.at("part"))?;
    assert_eq!(labels.get("frames/000001.png").and_then(|label| label.get("checked_by")).and_then(Json::text), Some("me"));
    assert!(folder.holds("part", "a"));

    for gone in ["recording.jsonl", PICTURES[1]] {
        let folder = Folder::new()?; // its labels are gone already
        let (files, gone) = (Watched::of(Disk), folder.at("a").join(gone));
        files.when(move |_, what, path| if what == "write" && path.ends_with("recording.jsonl") { fs::remove_file(&gone) } else { Ok(()) });
        let why = folder.cut(&files, "a", "part").err().map(|why| why.to_string());
        assert_eq!(why.as_deref(), Some("a was deleted or moved while a part was cut from it, and its labels may be missing; nothing was cut"));
        assert_eq!(folder.names()?, ["a", "bb"]);
    }
    Ok(())
}

/// "No locks available" has no kind of error of its own in Rust.
#[test]
fn a_disk_without_locks_allows_a_cut_and_nothing_is_left_behind() -> Done {
    let folder = Folder::new()?;
    let files = Watched::of(Disk);
    let number = if cfg!(target_os = "macos") {
        77
    } else if cfg!(windows) {
        50
    } else {
        37
    };
    files.when(move |_, what, _| if what == "held" { Err(io::Error::from_raw_os_error(number)) } else { Ok(()) });
    assert_eq!(folder.cut(&files, "a", "part")?, 3);
    assert_eq!(folder.names()?, ["a", "bb", "part"]);
    // Another trouble with the file refuses the cut, and leaves none behind either
    files.when(|_, what, _| if what == "held" { Err(io::Error::other("the disk fails")) } else { Ok(()) });
    assert!(folder.cut(&files, "a", "other").is_err());
    assert_eq!(folder.names()?, ["a", "bb", "part"]);
    Ok(())
}

/// A damaged or made-up recording. A part has the picture's file under a second name, and what is then written into the part would be written into that file.
#[test]
fn a_picture_with_a_name_of_something_else_is_refused_and_everything_stays() -> Done {
    let folder = Folder::new()?;
    let outside = folder.at("bb/recording.jsonl").to_string_lossy().replace('\\', "\\\\");
    let names = [
        "recording.jsonl",
        "Recording.JSONL",
        "./recording.jsonl",
        "frames/../recording.jsonl",
        "recording.jsonl.",
        "recording.jsonl::$DATA",
        "labels.jsonl",
        "about.json",
        "../bb/recording.jsonl",
        "../bb/frames/000001.png",
        "..\\\\bb\\\\frames\\\\000001.png",
        "C:000001.png",
        "frames//000001.png",
        "frames",
        "",
        &outside,
    ];
    for name in names {
        for entry in [format!("\"file\": \"{name}\""), format!("\"crops\": [{{\"file\": \"{}\"}}, {{\"file\": \"{name}\"}}]", PICTURES[0])] {
            let list = format!(
                "{{\"type\": \"header\", \"format\": 1}}\n{{\"type\": \"frame\", \"t\": 0.0, \"file\": \"{}\"}}\n{{\"type\": \"frame\", \"t\": 1.0, {entry}}}\n",
                PICTURES[1]
            );
            fs::write(folder.at("a/recording.jsonl"), &list)?;
            fs::write(folder.at("a/labels.jsonl"), "")?;
            fs::write(folder.at("a/about.json"), "{}")?;
            let others = fs::read(folder.at("bb/recording.jsonl"))?;
            let done = folder.cut(&Disk, "a", "part");
            assert_eq!(fs::read_to_string(folder.at("a/recording.jsonl"))?, list, "{name}: the source was changed");
            assert_eq!(fs::read(folder.at("bb/recording.jsonl"))?, others, "{name}: another recording was changed");
            assert!(matches!(&done, Err(Problem::Recording(why)) if why.contains("a picture") && why.contains("nothing was cut")), "{name}: {done:?}");
            assert_eq!(folder.names()?, ["a", "bb"], "{name}");
        }
    }
    Ok(())
}

/// Older recordings can have their pictures beside the list.
#[test]
fn a_picture_beside_the_list_is_cut_as_before() -> Done {
    let folder = Folder::new()?;
    fs::write(folder.at("a/one.png"), "a picture")?;
    fs::write(folder.at("a/recording.jsonl"), "{\"type\": \"header\", \"format\": 1}\n{\"type\": \"frame\", \"t\": 0.0, \"file\": \"one.png\"}\n")?;
    assert_eq!(folder.cut(&Disk, "a", "part")?, 1);
    assert_eq!(fs::read_to_string(folder.at("part/one.png"))?, "a picture");
    Ok(())
}
