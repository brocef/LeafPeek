//! What the answer book of `tools/answers_tracker.py` cannot say, since its files are texts in memory: bytes that are no text, and files and folders that
//! the computer does not let the tracker read or change. After the tests of `tests/test_progression_tracker.py` with the same names.

use std::path::{Path, PathBuf};
use std::sync::Arc;
use std::sync::atomic::{AtomicUsize, Ordering};

#[cfg(unix)]
use files::Disk;
use files::{Files, Memory};
use leafpeek_tracker::{Outside, Progression};
use plugin::{Around, Runner};
use types::Json;

type Tried = Result<(), Box<dyn std::error::Error>>;

/// Seconds after which the tracker saves again, and tries again what it could not save.
const SAVED: f64 = 11.0;

struct Player {
    runner: Runner<Progression>,
    time: f64,
    /// The panel of the last drawing, as it is sent.
    panel: String,
}

impl Player {
    fn new(files: Arc<dyn Files>, folder: &Path) -> Result<Self, String> {
        // Another second at each asking, or two sessions would be taken for one
        static ASKED: AtomicUsize = AtomicUsize::new(0);
        let outside = Outside { date: Arc::new(|| format!("2026-12-27T19:58:07.{:06}-05:00", ASKED.fetch_add(1, Ordering::Relaxed))), web_page: false };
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

    /// So many seconds later, so much EXP.
    fn gain(&mut self, seconds: f64, amount: i64) -> Result<(), String> {
        self.after(seconds)?;
        let time = self.time;
        self.send(&format!(r#"{{"type": "event", "event": {{"kind": "exp_progress", "stint": 1, "time": {time}, "sequence": 1, "data": {{"amount": {amount}}}}}}}"#))
    }

    /// A session of 20 seconds in which 10 EXP were gained.
    fn play(&mut self) -> Result<(), String> {
        self.press("Start session")?;
        self.gain(20.0, 10)?;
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

/// The sessions in the file of sessions: the EXP of each whole line.
fn sessions(files: &dyn Files, folder: &Path) -> Result<Vec<i64>, Box<dyn std::error::Error>> {
    let data = String::from_utf8(files.read(&folder.join("sessions.jsonl"))?)?;
    Ok(data.lines().filter_map(|line| Json::parse(line).ok()?.get("exp").and_then(Json::whole)).collect())
}

/// Files in memory with the folder of the tracker's data.
fn begun() -> std::io::Result<(Memory, PathBuf)> {
    let (memory, folder) = (Memory::new(|| 0.0), PathBuf::from("/data"));
    memory.make_folders(&folder)?;
    Ok((memory, folder))
}

// A program that is killed says no goodbye: a `Player` that is dropped, and a new one with the same files.

#[test]
fn a_crash_keeps_the_session_and_pauses_it() -> Tried {
    let (memory, folder) = begun()?;
    let mut player = Player::new(Arc::new(memory.clone()), &folder)?;
    player.press("Start session")?;
    player.gain(30.0, 70)?;
    player.after(SAVED)?;
    drop(player);
    let mut again = Player::new(Arc::new(memory.clone()), &folder)?;
    assert!(again.panel.contains("kept from before; click Resume to go on") && again.panel.contains("paused"), "{}", again.panel);
    assert_eq!(exp_in(&memory, &folder.join("current.json"))?, Some(70));
    again.press("Resume")?;
    again.gain(30.0, 30)?;
    again.press("Pause")?;
    assert_eq!(exp_in(&memory, &folder.join("current.json"))?, Some(100));
    Ok(())
}

/// After two minutes without EXP the session goes back to its last EXP, and is saved so at once.
#[test]
fn a_crash_while_it_waits_for_the_player_keeps_the_time_until_the_last_exp() -> Tried {
    let (memory, folder) = begun()?;
    let mut player = Player::new(Arc::new(memory.clone()), &folder)?;
    player.press("Start session")?;
    for _ in 0..6 {
        player.gain(10.0, 10)?;
    }
    for _ in 0..300 {
        player.after(1.0)?;
    }
    drop(player);
    let again = Player::new(Arc::new(memory.clone()), &folder)?;
    assert!(again.panel.contains("1 min 00 s") && again.panel.contains("kept from before; click Resume to go on"), "{}", again.panel);
    Ok(())
}

#[test]
fn a_session_that_cannot_be_saved_is_not_lost() -> Tried {
    let (memory, folder) = begun()?;
    let mut player = Player::new(Arc::new(memory.clone()), &folder)?;
    player.press("Start session")?;
    // In the files' places, like a disk that is full
    memory.make_folder(&folder.join("sessions.jsonl"))?;
    memory.make_folder(&folder.join("current.json.new"))?;
    player.gain(30.0, 5000)?;
    player.after(SAVED)?;
    assert!(player.panel.contains("could not save"), "{}", player.panel);
    player.press("Pause")?;
    player.press("End")?;
    player.after(5.0)?;
    player.press("Start session")?;
    assert!(player.panel.contains("could not save") && player.panel.contains("5,000"), "no other session takes its place: {}", player.panel);
    memory.remove_folder(&folder.join("sessions.jsonl"))?;
    player.press("Start session")?;
    assert_eq!(sessions(&memory, &folder)?, [5000]);
    assert!(!player.panel.contains("5,000"), "{}", player.panel);
    Ok(())
}

#[test]
fn a_session_that_cannot_be_saved_after_the_wait_is_tried_again() -> Tried {
    let (memory, folder) = begun()?;
    memory.make_folder(&folder.join("sessions.jsonl"))?;
    let mut player = Player::new(Arc::new(memory.clone()), &folder)?;
    player.play()?;
    player.press("End")?;
    player.after(5.0)?;
    assert!(player.panel.contains("could not save"), "{}", player.panel);
    memory.remove_folder(&folder.join("sessions.jsonl"))?;
    player.after(SAVED)?;
    assert!(!player.panel.contains("could not save"), "{}", player.panel);
    assert_eq!(sessions(&memory, &folder)?, [10]);
    Ok(())
}

/// The next start writes it, once, and has no session to go on with.
#[test]
fn a_crash_after_the_end_and_before_the_file_of_sessions_leaves_an_ended_session() -> Tried {
    let (memory, folder) = begun()?;
    for (gained, exp) in [(10, [10].as_slice()), (20, &[10, 20])] {
        let mut player = Player::new(Arc::new(memory.clone()), &folder)?;
        player.press("Start session")?;
        player.gain(20.0, gained)?;
        player.press("Pause")?;
        player.press("End")?;
        drop(player);
        assert!(memory.exists(&folder.join("current.json")));
        for _ in 0..2 {
            let again = Player::new(Arc::new(memory.clone()), &folder)?;
            assert!(again.panel.contains("Start session") && !again.panel.contains("Resume"), "{}", again.panel);
            assert_eq!(sessions(&memory, &folder)?, exp);
            assert!(!memory.exists(&folder.join("current.json")));
        }
    }
    Ok(())
}

#[test]
fn a_crash_between_the_two_files_writes_no_second_line() -> Tried {
    let (memory, folder) = begun()?;
    let mut player = Player::new(Arc::new(memory.clone()), &folder)?;
    player.play()?;
    player.press("End")?;
    let left = memory.read(&folder.join("current.json"))?;
    player.after(5.0)?;
    assert_eq!(sessions(&memory, &folder)?, [10]);
    drop(player);
    memory.write(&folder.join("current.json"), &left)?;
    Player::new(Arc::new(memory.clone()), &folder)?;
    assert_eq!(sessions(&memory, &folder)?, [10]);
    assert!(!memory.exists(&folder.join("current.json")));
    Ok(())
}

const HALF: &str = r#"{"started": "2026-12-24T20:00:00+00:00", "seconds": 60, "exp"#;

/// The computer stopped while the line before was written.
#[test]
fn after_a_half_written_line_the_next_sessions_have_their_own() -> Tried {
    let (memory, folder) = begun()?;
    let before = format!("{{\"exp\": 1}}\n{HALF}");
    memory.write(&folder.join("sessions.jsonl"), before.as_bytes())?;
    let mut player = Player::new(Arc::new(memory.clone()), &folder)?;
    for _ in 0..2 {
        player.play()?;
        player.press("End")?;
        player.after(5.0)?;
    }
    assert!(memory.read(&folder.join("sessions.jsonl"))?.starts_with(format!("{before}\n").as_bytes()));
    assert_eq!(sessions(&memory, &folder)?, [1, 10, 10]);
    Ok(())
}

#[test]
fn the_session_whose_line_was_half_written_is_written_again() -> Tried {
    let (memory, folder) = begun()?;
    let mut player = Player::new(Arc::new(memory.clone()), &folder)?;
    player.play()?;
    player.press("End")?;
    drop(player);
    memory.write(&folder.join("sessions.jsonl"), HALF.as_bytes())?;
    Player::new(Arc::new(memory.clone()), &folder)?;
    assert!(memory.read(&folder.join("sessions.jsonl"))?.starts_with(format!("{HALF}\n").as_bytes()));
    assert_eq!(sessions(&memory, &folder)?, [10]);
    Ok(())
}

#[test]
fn an_ended_session_that_cannot_be_written_at_the_start_is_not_lost() -> Tried {
    let (memory, folder) = begun()?;
    let mut player = Player::new(Arc::new(memory.clone()), &folder)?;
    player.play()?;
    player.press("End")?;
    drop(player);
    memory.make_folder(&folder.join("sessions.jsonl"))?;
    let mut again = Player::new(Arc::new(memory.clone()), &folder)?;
    assert!(again.panel.contains("could not save") && !again.panel.contains("Resume"), "{}", again.panel);
    memory.remove_folder(&folder.join("sessions.jsonl"))?;
    again.after(SAVED)?;
    assert_eq!(sessions(&memory, &folder)?, [10]);
    Ok(())
}

#[test]
fn a_second_damaged_kept_session_does_not_replace_the_first() -> Tried {
    let (memory, folder) = begun()?;
    memory.write(&folder.join("current-damaged.json"), b"first")?;
    memory.write(&folder.join("current.json"), br#"{"mesos": "x"}"#)?;
    Player::new(Arc::new(memory.clone()), &folder)?;
    assert_eq!(memory.read(&folder.join("current-damaged-2.json"))?, br#"{"mesos": "x"}"#);
    assert_eq!(memory.read(&folder.join("current-damaged.json"))?, b"first");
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
