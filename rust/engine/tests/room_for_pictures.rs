//! New pictures of items when there is no room for more files: they wait, and nothing of them is forgotten.

use std::path::Path;
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};

use files::{Files, Memory};
use leafpeek_engine::Log;
use leafpeek_engine::seen::{Around, SeenItems};
use picture::Pixels;
use reader::tables::item_pictures::Fingerprint;

const FOLDER: &str = "/items";

/// `asked` counts how often it was asked for room.
fn seen(files: &Arc<Memory>, full: &Arc<AtomicBool>, asked: &Arc<AtomicUsize>) -> std::io::Result<SeenItems> {
    let (read, full, asked) = (files.clone(), full.clone(), asked.clone());
    let around = Around { files: files.clone(), read: Arc::new(move |path| read.read(path)), now: Arc::new(|| "2026-01-02T03:04:05+00:00".to_owned()), log: Log::default() };
    Ok(SeenItems::new(Path::new(FOLDER), around)?.with_room(Some(Arc::new(move |_, _| {
        asked.fetch_add(1, Ordering::Relaxed);
        !full.load(Ordering::Relaxed)
    }))))
}

/// A picture that LeafPeek does not have.
fn made_up(colour: u8) -> Option<Pixels> {
    Pixels::new(32, 32, vec![[colour, 7, 9]; 32 * 32])
}

#[test]
fn a_new_picture_waits_for_room_and_its_item_is_known_meanwhile() -> Result<(), Box<dyn std::error::Error>> {
    let (files, full) = (Arc::new(Memory::new(|| 0.0)), Arc::new(AtomicBool::new(false)));
    files.make_folders(Path::new(FOLDER))?;
    let names = || files.walk(Path::new(FOLDER)).len();
    let (one, two) = (made_up(1).ok_or("no picture")?, made_up(2).ok_or("no picture")?);
    let (first, second) = (Fingerprint::of_slot(one.view()), Fingerprint::of_slot(two.view()));
    let asked = Arc::new(AtomicUsize::new(0));
    let mut items = seen(&files, &full, &asked)?;
    assert!(items.picture(first, Some(one.view()), Some("First"), false));
    items.save()?;
    assert_eq!(names(), 2, "the list and one picture");

    full.store(true, Ordering::Relaxed);
    assert!(items.picture(second, Some(two.view()), Some("Second"), false));
    items.add("A Name", Some("Etc"), "shop");
    items.save()?;
    assert_eq!((names(), items.named(second)), (2, Some("Second")));
    // The name is kept, and the picture is not in the list: the next LeafPeek would else never take it
    let list = String::from_utf8(files.read(&Path::new(FOLDER).join("seen.json"))?)?;
    assert!(list.contains("A Name") && list.contains("First") && !list.contains("Second"), "{list}");
    assert_eq!(seen(&files, &full, &asked)?.named(second), None);
    // However many wait, only the first is asked for
    let three = made_up(3).ok_or("no picture")?;
    let third = Fingerprint::of_slot(three.view());
    assert!(items.picture(third, Some(three.view()), Some("Third"), false));
    items.save()?;
    let (before, asked_before) = (files.state(Path::new("/")).0, asked.load(Ordering::Relaxed));
    items.save()?;
    assert_eq!(asked.load(Ordering::Relaxed), asked_before + 1);
    assert_eq!(files.state(Path::new("/")).0, before, "nothing is written while it waits");

    full.store(false, Ordering::Relaxed);
    items.save()?;
    assert_eq!(names(), 4);
    let mut next = seen(&files, &full, &asked)?;
    assert_eq!((next.named(first), next.named(second), next.named(third)), (Some("First"), Some("Second"), Some("Third")));
    next.save()?;
    Ok(())
}
