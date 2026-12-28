//! The writing of samples: a slow disk, a folder that cannot be written, a sample cut short. Follows `tests/test_samples.py`. What a sample says is
//! compared with Python by f:engine_samples.

use std::path::Path;
use std::sync::mpsc::channel;
use std::sync::{Arc, Mutex, PoisonError};
use std::time::Duration;

use files::{Files, Memory};
use leafpeek_engine::samples::Samples;
use leafpeek_engine::seen::Around;
use leafpeek_engine::{Level, Log, png_files};
use picture::{LetterSet, Pixels};
use reader::analysis::{ALL, Asked, analyse_in_steps};
use types::Json;

type Done = Result<(), String>;
type Lines = Arc<Mutex<Vec<(Level, String)>>>;

const PATIENCE: Duration = Duration::from_secs(20);

/// A picture in which a description that cannot be read lies over the row that names it.
fn pixels(number: usize) -> Result<Pixels, String> {
    let path = Path::new(env!("CARGO_MANIFEST_DIR")).join(format!("../books/pictures/story-samples-{number:03}-own-windows.png"));
    let data = std::fs::read(&path).map_err(|error| error.to_string())?;
    png_files::decoded(&data).ok_or_else(|| "it is no picture".to_owned())
}

struct Kept {
    files: Arc<Memory>,
    lines: Lines,
    samples: Samples,
}

impl Kept {
    /// `now`: called on the writing thread, between the sample's picture and its description.
    fn new(files: Arc<Memory>, now: impl Fn() -> String + Send + Sync + 'static) -> Self {
        let lines = Lines::default();
        let (said, read) = (lines.clone(), files.clone());
        let log = Log::to(move |level, line| said.lock().unwrap_or_else(PoisonError::into_inner).push((level, line.to_owned())));
        let around = Around { files: files.clone(), read: Arc::new(move |path| read.read(path)), now: Arc::new(now), log };
        Self { files, lines, samples: Samples::new(Path::new("/samples"), around) }
    }

    /// Shows a picture so often, and says each time whether something is being written.
    fn show(&mut self, pixels: &Pixels, times: usize, wait: bool) -> Result<Vec<bool>, String> {
        let mut found = Vec::new();
        for _ in 0..times {
            let asked = Asked { browser: false, letters: LetterSet::Windows, kept: None, panels: ALL };
            let read = analyse_in_steps(pixels, &asked, &mut |_| ());
            found.push(self.samples.keep(pixels, &read.readings, &read.areas, LetterSet::Windows).map_err(|fault| fault.0.to_owned())?);
            if wait {
                self.samples.wait(PATIENCE);
            }
        }
        Ok(found)
    }

    fn texts(&self) -> Vec<String> {
        let all = self.files.list(Path::new("/samples/bold14")).unwrap_or_default().into_iter().filter(|path| path.extension().is_some_and(|ending| ending == "json"));
        let text = |data: Vec<u8>| Json::parse(&String::from_utf8(data).ok()?).ok()?.get("text")?.text().map(str::to_owned);
        all.filter_map(|path| text(self.files.read(&path).ok()?)).collect()
    }

    fn said(&self) -> Vec<(Level, String)> {
        std::mem::take(&mut self.lines.lock().unwrap_or_else(PoisonError::into_inner))
    }
}

fn memory() -> Arc<Memory> {
    Arc::new(Memory::new(|| 0.0))
}

#[test]
fn a_line_is_kept_when_two_pictures_in_a_row_show_it_and_once() -> Done {
    let (blue, pink) = (pixels(0)?, pixels(1)?);
    let mut kept = Kept::new(memory(), String::new);
    assert_eq!(kept.show(&blue, 1, true)?, [false]);
    assert_eq!(kept.show(&pink, 1, true)?, [false]);
    assert_eq!(kept.show(&blue, 1, true)?, [false]);
    kept.samples.no_picture();
    assert_eq!(kept.show(&blue, 3, true)?, [false, true, false]);
    let mut again = Kept::new(kept.files.clone(), String::new); // after a start
    assert_eq!(again.show(&blue, 2, true)?, [false, true]); // the folder is read by the writing thread, which finds it there
    assert_eq!((kept.texts(), kept.said()), (vec!["Blue Cap".to_owned()], Vec::new()));
    Ok(())
}

#[test]
fn a_slow_disk_never_holds_up_the_reading() -> Done {
    let (go, held) = channel::<()>();
    let held = Mutex::new(held);
    let mut kept = Kept::new(memory(), move || {
        let _ = held.lock().unwrap_or_else(PoisonError::into_inner).recv_timeout(PATIENCE);
        String::new()
    });
    assert_eq!(kept.show(&pixels(0)?, 2, false)?, [false, true]);
    assert_eq!(kept.show(&pixels(1)?, 2, false)?, [false, false]); // dropped, not waited for
    drop(go);
    kept.samples.wait(PATIENCE);
    assert_eq!(kept.texts(), ["Blue Cap"]);
    Ok(())
}

#[test]
fn a_folder_that_cannot_be_written_is_tried_once_and_said_once() -> Done {
    let files = memory();
    files.write(Path::new("/samples"), b"not a folder").map_err(|error| error.to_string())?;
    let mut kept = Kept::new(files, String::new);
    assert_eq!(kept.show(&pixels(0)?, 2, true)?, [false, true]);
    assert_eq!(kept.show(&pixels(1)?, 3, true)?, [false; 3]);
    let said = kept.said();
    assert!(matches!(said.as_slice(), [(Level::Error, line)] if line.contains("the bold letters could not be kept") && line.contains("no more are tried")), "{said:?}");
    Ok(())
}

#[test]
fn a_defect_is_said_once_and_samples_go_on_being_kept() -> Done {
    let broken = Mutex::new(false);
    let mut kept = Kept::new(memory(), move || {
        assert!(std::mem::replace(&mut *broken.lock().unwrap_or_else(PoisonError::into_inner), true), "on purpose");
        String::new()
    });
    kept.show(&pixels(0)?, 2, true)?;
    kept.show(&pixels(1)?, 2, true)?;
    assert_eq!(kept.texts(), ["Pink Bow"]);
    let said = kept.said();
    assert!(matches!(said.as_slice(), [(Level::Error, line)] if line.contains("because of a defect in LeafPeek")), "{said:?}");
    Ok(())
}

#[test]
fn a_broken_sample_is_skipped_and_said() -> Done {
    let (files, folder) = (memory(), Path::new("/samples/bold14"));
    files.make_folders(folder).and_then(|()| files.write(&folder.join("4.json"), b"{\"text\": \"Blue")).map_err(|error| error.to_string())?;
    let mut kept = Kept::new(files, String::new);
    kept.show(&pixels(0)?, 2, true)?;
    assert_eq!(kept.texts(), ["Blue Cap"]);
    assert!(kept.files.read(&folder.join("5.json")).is_ok() && kept.files.read(&folder.join("5.json.part")).is_err());
    let said = kept.said();
    assert!(matches!(said.as_slice(), [(Level::Warning, line)] if line.contains("4.json")), "{said:?}");
    Ok(())
}

#[test]
fn no_more_than_five_hundred_are_kept() -> Done {
    for (before, more) in [(499, 1), (500, 0)] {
        let files = memory();
        files.make_folders(Path::new("/samples/bold14")).map_err(|error| error.to_string())?;
        for number in 1..=before {
            let about = format!("{{\"key\": \"{number}\"}}");
            files.write(Path::new(&format!("/samples/bold14/{number}.json")), about.as_bytes()).map_err(|error| error.to_string())?;
        }
        let mut kept = Kept::new(files, String::new);
        assert_eq!(kept.show(&pixels(0)?, 2, true)?, [false, true]); // how many there are is found out by the writing thread
        assert_eq!(kept.show(&pixels(1)?, 2, true)?, [false, false]);
        assert_eq!((kept.texts().len(), kept.said()), (more, Vec::new()));
    }
    Ok(())
}

#[test]
fn only_the_letters_of_windows_are_kept() -> Done {
    let (kept, pixels) = (Kept::new(memory(), String::new), pixels(0)?);
    let mut samples = kept.samples;
    let asked = Asked { browser: false, letters: LetterSet::Windows, kept: None, panels: ALL };
    let read = analyse_in_steps(&pixels, &asked, &mut |_| ());
    for (letters, writes) in [(LetterSet::Crossover, false), (LetterSet::Windows, true)] {
        let found = [0, 1].map(|_| samples.keep(&pixels, &read.readings, &read.areas, letters).unwrap_or_default());
        assert_eq!(found, [false, writes]);
    }
    samples.wait(PATIENCE);
    Ok(())
}
