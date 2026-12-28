//! What the answer book of `tools/answers_tracker.py` cannot say, since its files are texts in memory: bytes that are no text, and files and folders that
//! the computer does not let the tracker read or change. After the tests of `tests/test_progression_tracker.py` with the same names.

use std::path::{Path, PathBuf};
use std::sync::Arc;

#[cfg(unix)]
use files::Disk;
use files::{Files, Memory};
use leafpeek_tracker::{Outside, Progression};
use plugin::{Around, Runner};
use types::Json;

type Tried = Result<(), Box<dyn std::error::Error>>;

struct Player {
    runner: Runner<Progression>,
    time: f64,
    /// The panel of the last drawing, as it is sent.
    panel: String,
}

impl Player {
    fn new(files: Arc<dyn Files>, folder: &Path) -> Result<Self, String> {
        let outside = Outside { date: Arc::new(|| "2026-12-27T19:58:07-05:00".to_owned()), web_page: false };
        let runner = Runner::new(Progression::new(outside), Around { files, ..Around::for_tests() });
        let mut player = Self { runner, time: 100.0, panel: String::new() };
        player.send(&format!(r#"{{"type": "hello", "settings": {{}}, "data_folder": {}}}"#, Json::from(folder.to_string_lossy().into_owned()).written()))?;
        player.after(0.0)?;
        Ok(player)
    }

    fn send(&mut self, message: &str) -> Result<(), String> {
        if let [drawing] = self.runner.receive(&Json::parse(message)?)?.as_slice() {
            self.panel = drawing.get("panel").map(Json::written_in_letters).unwrap_or_default();
        }
        Ok(())
    }

    fn press(&mut self, id: &str) -> Result<(), String> {
        self.send(&format!(r#"{{"type": "click", "id": "{id}"}}"#))
    }

    fn after(&mut self, seconds: f64) -> Result<(), String> {
        self.time += seconds;
        let time = self.time;
        self.send(&format!(r#"{{"type": "state", "time": {time}, "picture_time": {time}, "values": {{}}, "areas": {{}}, "scale": 1, "text_size": 1.0}}"#))
    }

    /// A session of 20 seconds in which 10 EXP were gained.
    fn play(&mut self) -> Result<(), String> {
        self.press("Start session")?;
        self.after(20.0)?;
        let time = self.time;
        self.send(&format!(r#"{{"type": "event", "event": {{"kind": "exp_progress", "stint": 1, "time": {time}, "sequence": 1, "data": {{"amount": 10}}}}}}"#))?;
        self.press("Pause")
    }
}

fn exp_in(files: &dyn Files, path: &Path) -> Result<Option<i64>, Box<dyn std::error::Error>> {
    Ok(Json::parse(std::str::from_utf8(&files.read(path)?)?)?.get("exp").and_then(Json::whole))
}

#[test]
fn a_kept_session_that_is_not_utf8_is_set_aside_and_not_written_over() -> Tried {
    let (memory, folder) = (Memory::new(|| 0.0), PathBuf::from("/data"));
    memory.make_folders(&folder)?;
    let damaged = b"{\"started\": \"\xff\"}";
    memory.write(&folder.join("current.json"), damaged)?;
    let mut player = Player::new(Arc::new(memory.clone()), &folder)?;
    assert!(player.panel.contains("could not be read; it is kept as current-damaged.json"), "{}", player.panel);
    assert!(!memory.exists(&folder.join("current.json")));
    player.play()?;
    assert_eq!(exp_in(&memory, &folder.join("current.json"))?, Some(10));
    assert_eq!(memory.read(&folder.join("current-damaged.json"))?, damaged);
    Ok(())
}

/// LeafPeek stopped between the two files, and the file of sessions was since saved by an editor that puts a mark before the text.
#[test]
fn a_session_after_an_editor_s_mark_is_not_written_a_second_time() -> Tried {
    let (memory, folder) = (Memory::new(|| 0.0), PathBuf::from("/data"));
    memory.make_folders(&folder)?;
    let mut player = Player::new(Arc::new(memory.clone()), &folder)?;
    player.play()?;
    player.press("End")?;
    let ended = memory.read(&folder.join("current.json"))?;
    let line = [b"\xef\xbb\xbf".as_slice(), &ended, b"\r\n"].concat();
    memory.write(&folder.join("sessions.jsonl"), &line)?;
    Player::new(Arc::new(memory.clone()), &folder)?;
    assert_eq!(memory.read(&folder.join("sessions.jsonl"))?, line);
    assert!(!memory.exists(&folder.join("current.json")));
    Ok(())
}

#[cfg(unix)]
mod rights {
    use std::fs::{Permissions, set_permissions};
    use std::os::unix::fs::PermissionsExt;

    use super::*;

    fn in_a_folder(name: &str, case: impl Fn(&Path) -> Tried) -> Tried {
        let folder = std::env::temp_dir().join(format!("leafpeek-tracker-{}-{name}", std::process::id()));
        Disk.make_folders(&folder)?;
        let done = case(&folder);
        set_permissions(&folder, Permissions::from_mode(0o700))?;
        Disk.remove_all(&folder)?;
        done
    }

    #[test]
    fn a_kept_session_that_cannot_be_opened_is_not_written_over() -> Tried {
        in_a_folder("opened", |folder| {
            let kept = folder.join("current.json");
            Disk.write(&kept, b"what it holds")?;
            set_permissions(&kept, Permissions::from_mode(0o000))?;
            if Disk.read(&kept).is_ok() {
                return Ok(()); // this user may read everything
            }
            let mut player = Player::new(Arc::new(Disk), folder)?;
            assert!(player.panel.contains("could not be opened (Permission denied); it is not written over this run"), "{}", player.panel);
            player.play()?;
            player.press("End")?;
            player.after(5.0)?;
            assert_eq!(exp_in(&Disk, &folder.join("sessions.jsonl"))?, Some(10));
            set_permissions(&kept, Permissions::from_mode(0o600))?;
            assert_eq!(Disk.read(&kept)?, b"what it holds");
            Ok(())
        })
    }

    #[test]
    fn a_kept_session_that_cannot_be_moved_aside_is_not_written_over() -> Tried {
        in_a_folder("aside", |folder| {
            let kept = folder.join("current.json");
            Disk.write(&kept, br#"{"mesos": "x"}"#)?;
            Disk.write(&folder.join("sessions.jsonl"), b"")?;
            set_permissions(folder, Permissions::from_mode(0o500))?;
            if Disk.write(&folder.join("new"), b"").is_ok() {
                return Ok(()); // this user may write everywhere
            }
            let mut player = Player::new(Arc::new(Disk), folder)?;
            assert!(player.panel.contains("could not be read or moved aside (Permission denied); it is not written over this run"), "{}", player.panel);
            set_permissions(folder, Permissions::from_mode(0o700))?;
            player.play()?;
            player.press("End")?;
            player.after(5.0)?;
            assert_eq!(Disk.read(&kept)?, br#"{"mesos": "x"}"#);
            assert_eq!(exp_in(&Disk, &folder.join("sessions.jsonl"))?, Some(10));
            Ok(())
        })
    }
}
