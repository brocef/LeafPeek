//! What another program holds, on a stand-in for a disk of Windows: `held.rs` beside it asks the same of Windows itself.

use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex, PoisonError};

use files::{AsWindows, Files, Refusal};
use leafpeek_host::held::{Problem, Shelf, TRIES};

/// What was read, or why not, and how long each pause was.
type Found = (Result<Vec<u8>, Problem>, Vec<f64>);

fn read(why: Refusal, freed_after: Option<usize>) -> Result<Found, Box<dyn std::error::Error>> {
    let files = AsWindows::new(|| 0.0);
    let file = PathBuf::from("/settings/core.yaml");
    files.make_folders(Path::new("/settings"))?;
    files.write(&file, b"font_set: windows\n")?;
    files.refuse(&file, Some(why));
    let mut shelf = Shelf::plain(Arc::new(files.clone()), Arc::new(String::new));
    shelf.may_not_read = Arc::new(move |_, last| last && why == Refusal::Denied);
    let pauses = Mutex::new(Vec::new());
    let found = shelf.read(&file, TRIES, &|seconds| {
        let mut pauses = pauses.lock().unwrap_or_else(PoisonError::into_inner);
        pauses.push(seconds);
        if Some(pauses.len()) == freed_after {
            files.refuse(&file, None);
        }
    });
    Ok((found, pauses.into_inner().unwrap_or_else(PoisonError::into_inner)))
}

#[test]
fn a_held_file_is_tried_again_and_then_told_as_held() -> Result<(), Box<dyn std::error::Error>> {
    for why in [Refusal::Held, Refusal::Locked] {
        let (found, pauses) = read(why, None)?;
        assert!(matches!(&found, Err(Problem::StillHeld(_, text)) if text.contains("open in another program")), "{found:?}");
        assert_eq!(pauses.len(), TRIES - 1);
        let (found, pauses) = read(why, Some(1))?;
        assert!(matches!(&found, Ok(data) if data == b"font_set: windows\n"), "{found:?}");
        assert_eq!(pauses.len(), 1);
    }
    Ok(())
}

#[test]
fn a_file_that_the_player_may_not_read_is_no_held_one() -> Result<(), Box<dyn std::error::Error>> {
    let (found, _) = read(Refusal::Denied, None)?;
    assert!(matches!(&found, Err(Problem::Other(error)) if files::windows_number(error) == Some(5)), "{found:?}");
    Ok(())
}
