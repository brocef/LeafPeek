//! A damaged list of learned items is kept for a person to look at, and never written over. Follows `tests/test_items.py`; what the list says otherwise
//! is compared with Python by f:engine_learner.

use std::path::Path;
use std::sync::Arc;

use files::{Files, Memory};
use leafpeek_engine::Log;
use leafpeek_engine::seen::{Around, SeenItems};

const HALF: &[u8] = b"{\"names\": {\"Half";

fn around(files: &Arc<Memory>, read: impl Fn(&Path) -> std::io::Result<Vec<u8>> + Send + Sync + 'static) -> Around {
    Around { files: files.clone(), read: Arc::new(read), now: Arc::new(|| "2026-01-02T03:04:05+00:00".to_owned()), log: Log::default() }
}

#[test]
fn an_earlier_damaged_list_is_never_replaced() -> std::io::Result<()> {
    let (files, folder) = (Arc::new(Memory::new(|| 0.0)), Path::new("/items"));
    files.make_folders(folder)?;
    files.write(&folder.join("seen-damaged.json"), b"old")?;
    files.write(&folder.join("seen.json"), HALF)?;
    let read = files.clone();
    let mut seen = SeenItems::new(folder, around(&files, move |path| read.read(path)))?;
    assert_eq!((files.read(&folder.join("seen-damaged.json"))?, files.read(&folder.join("seen-damaged-2.json"))?), (b"old".to_vec(), HALF.to_vec()));
    assert!(files.read(&folder.join("seen.json")).is_err());
    seen.add("Other Thing", Some("Etc"), "shop");
    assert!(seen.save().is_ok() && files.read(&folder.join("seen.json")).is_ok()); // a new one is begun
    Ok(())
}

#[test]
fn a_damaged_list_that_cannot_be_moved_aside_is_not_written_over() -> std::io::Result<()> {
    let (files, folder) = (Arc::new(Memory::new(|| 0.0)), Path::new("/items"));
    let mut seen = SeenItems::new(folder, around(&files, |_| Ok(HALF.to_vec())))?; // it is read and is not there to be moved
    seen.add("Other Thing", Some("Etc"), "shop");
    assert!(seen.save().is_ok() && files.read(&folder.join("seen.json")).is_err());
    Ok(())
}
