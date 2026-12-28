//! Plays a guided collection for the comparison with Python (`tools/answers_making_collect.py` says what a case holds): a made game, and a clock that moves
//! only when the command waits.

use std::io;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::mpsc::{Sender, channel};
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};
use std::time::Duration;

use commands::around::{Around, Print};
use files::Disk;
use host::given::Pause;
use host::held::Shelf;
use picture::Pixels;
use system::web::{Answer, Web};
use system::{CaptureFailure, CaptureReason, Child, Frame, FrameSource, GameWindow, Permissions, Platform, Processes, Program, Rect, Size, StopRequests, System, WindowFinder};
use telling::logs::Moment;
use types::{Json, Object};

use super::collect::collect;

/// Here nobody stops reading.
static ENDS_UNHEARD: AtomicBool = AtomicBool::new(false);

const BEGAN: f64 = 1000.0;
/// Grabs in a row that give the same picture.
const ALIKE: usize = 4;

fn held<T>(value: &Mutex<T>) -> MutexGuard<'_, T> {
    value.lock().unwrap_or_else(PoisonError::into_inner)
}

struct State {
    now: f64,
    /// What happens and when, in seconds from the beginning, the next one last.
    later: Vec<(f64, Json)>,
    /// What the next grabs give in place of a picture.
    script: Vec<Json>,
    present: bool,
    size: (u32, u32),
    grabs: usize,
}

struct Game {
    state: Mutex<State>,
    typed: Mutex<Sender<String>>,
    asked: &'static AtomicBool,
}

fn size(of: &Json) -> Option<(u32, u32)> {
    match of.list()? {
        [width, height] => Some((width.whole()?.try_into().ok()?, height.whole()?.try_into().ok()?)),
        _ => None,
    }
}

fn window((width, height): (u32, u32)) -> GameWindow {
    let screen = Rect { x: 100.0, y: 50.0, width: width.into(), height: height.into() };
    GameWindow { id: 7, owner: "wine".into(), title: "MapleStory".into(), screen, drawing: Size { width, height }, frame: None }
}

impl Game {
    fn wait(&self, seconds: f64) {
        let mut state = held(&self.state);
        state.now += seconds.max(0.0);
        let passed = state.now - BEGAN;
        while let Some((_, what)) = state.later.pop_if(|(at, _)| passed >= *at) {
            if let Some(line) = what.get("type").and_then(Json::text) {
                _ = held(&self.typed).send(line.to_owned());
            }
            state.size = what.get("size").and_then(size).unwrap_or(state.size);
            state.present = what.get("present").and_then(Json::truth).unwrap_or(state.present);
            if what.get("stop").is_some() {
                self.asked.store(true, Ordering::SeqCst);
            }
        }
    }
}

impl WindowFinder for Game {
    fn find_game_window(&self) -> io::Result<Option<GameWindow>> {
        let state = held(&self.state);
        Ok(state.present.then(|| window(state.size)))
    }

    fn refresh(&self, _: &GameWindow) -> io::Result<Option<GameWindow>> {
        self.find_game_window()
    }
}

impl FrameSource for Game {
    fn grab(&self, _: &GameWindow, _: Duration) -> Result<Frame, CaptureFailure> {
        let mut state = held(&self.state);
        state.grabs += 1;
        let next = state.script.pop();
        if let Some(reason) = next.as_ref().and_then(Json::text) {
            let reason = [CaptureReason::Minimized, CaptureReason::Failed].into_iter().find(|own| own.word() == reason);
            if let Some(reason) = reason {
                return Err(CaptureFailure::new(reason, "made"));
            }
        }
        let (width, height) = state.size;
        let seed = state.grabs / ALIKE;
        let pixels = Pixels::by_rows(height as usize, width as usize, |row, pixels| {
            for (column, pixel) in pixels.iter_mut().enumerate() {
                *pixel = [0, 1, 2].map(|channel| ((seed * 31 + row * 7 + column * 13 + channel * 5) % 256) as u8);
            }
        });
        Frame::new(pixels, state.now, window(state.size)).map_err(|wrong| CaptureFailure::new(CaptureReason::Failed, wrong.to_string()))
    }
}

impl Permissions for Game {
    fn missing(&self) -> Option<String> {
        None
    }
}

struct Nobody;

impl StopRequests for Nobody {
    fn handle(&self, _: &'static AtomicBool) -> io::Result<()> {
        Ok(())
    }

    fn ignore(&self) -> io::Result<()> {
        Ok(())
    }
}

impl Processes for Nobody {
    fn start(&self, _: Program) -> io::Result<Box<dyn Child>> {
        Err(io::Error::other("no program is started here"))
    }
}

impl Web for Nobody {
    fn get(&self, _: &str) -> Result<Answer, String> {
        Err("no web site is asked here".to_owned())
    }
}

/// What a command has around it in this game: a folder of its own, and a clock that moves only when the command waits.
fn surroundings(folder: &Path, game: &Arc<Game>, told: &Arc<Mutex<String>>, wrong: &Arc<Mutex<String>>) -> Around {
    let print = |to: &Arc<Mutex<String>>| {
        let to = to.clone();
        Print(Arc::new(move |line: &str| held(&to).push_str(line)))
    };
    let (reads, waits) = (game.clone(), game.clone());
    let pause: Pause = Arc::new(move |seconds| waits.wait(seconds));
    Around {
        out: print(told),
        errors: print(wrong),
        leafpeek: folder.join("data"),
        home: folder.join("home"),
        shelf: Shelf::plain(Arc::new(Disk), Arc::new(|| "20270115-080000".to_owned())),
        clock: Arc::new(move || held(&reads.state).now),
        ends_unheard: &ENDS_UNHEARD,
        hear_breaks: |_| (),
        sleep: pause.clone(),
        pause,
        now: Arc::new(|| Moment { seconds: 1_800_000_000.0, offset: 0 }),
        ahead: Arc::new(|_| Some(0)),
        input: Box::new(|| Box::new(io::empty())),
        messages: Box::new(|| Box::new(io::sink())),
        system: System::HERE,
        platform: Box::new(|| Err("the game is handed over".to_owned())),
        details: "a book".to_owned(),
        processes: Arc::new(Nobody),
        opener: None,
        ports: Arc::new(commands::ports::Own),
        web: Arc::new(Nobody),
        program: PathBuf::new(),
        environment: Vec::new(),
        stops: Arc::new(Nobody),
        alone: false,
        asked: game.asked,
    }
}

/// Plays the case in its folder, in which its files are already. Gives the exit code and what was printed, or None for a case that cannot be read.
pub fn play(case: &Json, folder: &Path) -> Option<Object> {
    let text = |name: &str| case.get(name).and_then(Json::text);
    let list = |name: &str| case.get(name).and_then(Json::list).unwrap_or_default();
    let event = |event: &Json| match event.list()? {
        [at, what] => Some((at.number()?, what.clone())),
        _ => None,
    };
    let mut later = list("later").iter().map(event).collect::<Option<Vec<_>>>()?;
    later.reverse();
    let script = list("script").iter().rev().cloned().collect();
    let present = case.get("present").and_then(Json::truth).unwrap_or(true);
    let size = case.get("size").and_then(size)?;
    let (send, typed) = channel();
    let asked: &'static AtomicBool = Box::leak(Box::default());
    let game = Arc::new(Game { state: Mutex::new(State { now: BEGAN, later, script, present, size, grabs: 0 }), typed: Mutex::new(send), asked });
    let platform = Platform { windows: game.clone(), frames: game.clone(), permissions: game.clone(), overlay: || Err("no window opens here".to_owned()) };
    let (told, wrong) = (Arc::new(Mutex::new(String::new())), Arc::new(Mutex::new(String::new())));
    let around = surroundings(folder, &game, &told, &wrong);
    let exit = collect(&around, &platform, &folder.join("guide.yaml"), text("name"), text("set"), &typed).unwrap_or_else(|why| {
        held(&wrong).push_str(&format!("{why}\n"));
        1
    });
    let (told, wrong) = (held(&told).clone(), held(&wrong).clone());
    Some(Object::new().with("exit", i64::from(exit)).with("out", told).with("errors", wrong))
}

#[cfg(test)]
mod tests {
    use files::Files;

    use super::super::tables::Temporary;
    use super::super::{run, words};
    use super::*;

    const GUIDE: &str = "purpose: a test\nsteps:\n- id: one\n  instructions: Stand still.\n  duration: 60\n";

    /// The player presses Ctrl+C as soon as the command listens for it.
    struct AtOnce;

    impl StopRequests for AtOnce {
        fn handle(&self, asked: &'static AtomicBool) -> io::Result<()> {
            asked.store(true, Ordering::SeqCst);
            Ok(())
        }

        fn ignore(&self) -> io::Result<()> {
            Ok(())
        }
    }

    /// The command runs on a thread of its own, so that one that never listens makes the test fail and not wait for ever.
    fn stopped(folder: &Path, words: &[&str]) -> Result<(Result<i32, String>, String), Box<dyn std::error::Error>> {
        let (folder, words, (done, ended)) = (folder.to_owned(), words.iter().map(|word| (*word).to_owned()).collect::<Vec<_>>(), channel());
        std::thread::spawn(move || {
            let state = State { now: BEGAN, later: Vec::new(), script: Vec::new(), present: true, size: (64, 48), grabs: 0 };
            let game = Arc::new(Game { state: Mutex::new(state), typed: Mutex::new(channel().0), asked: Box::leak(Box::default()) });
            let (told, wrong) = (Arc::default(), Arc::default());
            let mut around = surroundings(&folder, &game, &told, &wrong);
            around.stops = Arc::new(AtOnce);
            around.platform =
                Box::new(move || Ok(Platform { windows: game.clone(), frames: game.clone(), permissions: game.clone(), overlay: || Err("no window opens here".to_owned()) }));
            let code = words::program().parse(&words, 80).map_err(|exit| exit.errors).and_then(|given| run(&given, &around));
            _ = done.send((code, held(&told).clone()));
        });
        Ok(ended.recv_timeout(Duration::from_secs(20))?)
    }

    #[test]
    fn collect_and_label_hear_ctrl_c() -> Result<(), Box<dyn std::error::Error>> {
        let folder = Temporary::new("stopped")?;
        let guide = folder.0.join("guide.yaml");
        std::fs::write(&guide, GUIDE)?;
        let (code, said) = stopped(&folder.0, &["collect", &guide.display().to_string(), "--name", "seen"])?;
        assert!(code == Ok(0) && said.contains("\nstopped during a step; finished steps are kept."), "{code:?}: {said}");
        let seen = folder.0.join("data/recordings/seen");
        std::fs::write(seen.join("frames/000001.png"), engine::png_files::encoded(&Pixels::by_rows(48, 64, |_, _| ()))?)?;
        Disk.append(&seen.join("recording.jsonl"), b"{\"type\": \"frame\", \"t\": 1.5, \"file\": \"frames/000001.png\"}\n")?;
        let (code, said) = stopped(&folder.0, &["label", "seen", "--who", "somebody"])?;
        assert!(code == Ok(0) && said.contains("Ctrl+C ends."), "{code:?}: {said}");
        Ok(())
    }
}
