//! Counts how often what the overlay shows goes away and comes back within a second, while a recording is played through the real engine, the real host and the
//! real plugins at a made clock. It prints no name, no text and no price of the pictures.
//!
//! Pictures come as `leafpeek run` takes them: looks, and between them pictures that are for showing alone. A recording has fewer pictures than that, so the one
//! that was last taken by then is given. What passes over the shop's window for a moment can be laid over the pictures (`--cover`), always at the same times,
//! whatever the pace.

use std::collections::BTreeMap;
use std::hash::{DefaultHasher, Hash, Hasher};
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex, OnceLock, Weak};

use engine::engine::{Engine, Options as Reading};
use engine::inputs::{FrameInput, Stopped};
use engine::now::Between;
use engine::observation::{Look, Observation, Picture};
use engine::png_files::decoded;
use engine::seen::Around as Seen;
use engine::view::Wakes;
use files::{Files, Memory};
use host::core::{Host, Options, Reads, Refused, locked};
use host::driven::InProgram;
use host::given::{Clock, Log};
use host::held::Shelf;
use host::joining::{CoreLogs, Places, Prints, Reader, Sentences};
use picture::Pixels;
use system::{GameWindow, Rect, Size, System};
use telling::logs::Moment;
use types::{Json, Object, Value};
use web::plugins::{Clocks, made, manifests};

pub const HELP: &str = "leafpeek-dev blinks <folder of a recording> [--still <number>] [--from <seconds>] [--to <seconds>] [--cover <part>:<seconds>:<every>]... [--show]
    How often what the overlay shows goes away and comes back within a second, for each plugin and each pace. --still gives one picture of the recording all the
    time. --cover lays something over a part of the shop's window for so many seconds, every so many seconds: coin, title, seller, bar, list, window or row1 to
    row6. With --show it tells of each time that all of a plugin's shapes were gone. No text of the pictures is printed.";

/// Gone for longer than this is no blink.
const BLINK: f64 = 1.0;
/// Seconds from a picture to the moment at which the display asks.
const ASKED: f64 = 0.03;
/// With `--still`, so many seconds are played.
const STILL: f64 = 60.0;
const PLUGINS: [&str; 2] = ["market_analyzer", "debugger"];
/// What is laid over a part has one colour that the game's window does not have there.
const COVER: [u8; 3] = [140, 30, 90];

/// Seconds from one look to the next, and the pictures between two.
const PACES: [(&str, f64, usize); 4] = [("4 looks", 0.25, 0), ("5 looks", 0.2, 0), ("10 a second", 0.2, 1), ("20 a second", 0.2, 3)];

/// A part of the shop's window: column, row, width and height from its corner.
fn part(name: &str) -> Option<(i64, i64, i64, i64)> {
    Some(match name {
        "coin" => (108, 130, 16, 16),
        "title" => (17, 10, 493, 11),
        "seller" => (13, 137, 85, 11),
        "bar" => (204, 154, 25, 240),
        "list" => (5, 156, 224, 236),
        "window" => (0, 0, 512, 400),
        _ => {
            let row: i64 = name.strip_prefix("row")?.parse().ok().filter(|row| (1..=6).contains(row))?;
            (5, 156 + 40 * (row - 1), 199, 36)
        }
    })
}

#[derive(Debug, Clone)]
struct Cover {
    part: (i64, i64, i64, i64),
    lasts: f64,
    every: f64,
}

impl Cover {
    fn of(word: &str) -> Option<Self> {
        let [name, lasts, every] = word.split(':').collect::<Vec<_>>()[..] else { return None };
        let (lasts, every) = (lasts.parse().ok()?, every.parse().ok()?);
        (lasts > 0.0 && every > lasts).then_some(Self { part: part(name)?, lasts, every })
    }

    fn lies(&self, since: f64) -> bool {
        since >= self.every && since % self.every < self.lasts
    }
}

#[derive(Default)]
struct Asked {
    folder: PathBuf,
    still: Option<usize>,
    from: f64,
    to: Option<f64>,
    covers: Vec<Cover>,
    show: bool,
}

fn asked(words: &[String]) -> Result<Asked, String> {
    let (mut found, mut words) = (Asked::default(), words.iter());
    while let Some(word) = words.next() {
        let mut next = || words.next().ok_or(format!("{word} needs a value\n\n{HELP}"));
        let number = |text: &String| text.parse::<f64>().map_err(|_| format!("{text} is no number"));
        match word.as_str() {
            "--show" => found.show = true,
            "--still" => found.still = Some(next()?.parse().map_err(|_| "--still needs a picture's number".to_owned())?),
            "--from" => found.from = number(next()?)?,
            "--to" => found.to = Some(number(next()?)?),
            "--cover" => {
                let one = next()?;
                found.covers.push(Cover::of(one).ok_or(format!("{one} is no cover\n\n{HELP}"))?);
            }
            option if option.starts_with("--") => return Err(format!("unknown option {option}\n\n{HELP}")),
            _ => found.folder = word.into(),
        }
    }
    Ok(found)
}

struct Recorded {
    from: System,
    frames: Vec<(f64, PathBuf)>,
}

impl Recorded {
    fn read(folder: &Path) -> Result<Self, String> {
        let text = std::fs::read_to_string(folder.join("recording.jsonl")).map_err(|why| format!("the recording cannot be read: {}", why.kind()))?;
        let lines: Vec<Json> = text.lines().filter_map(|line| Json::parse(line).ok()).collect();
        let windows = lines.first().and_then(|first| first.get("platform")?.text()) == Some("windows");
        let frame = |line: &Json| {
            let name = Path::new(line.get("file")?.text()?).file_name()?.to_owned();
            Some((line.get("t")?.number()?, folder.join("frames").join(name)))
        };
        let frames: Vec<_> = lines.iter().filter_map(frame).collect();
        if frames.is_empty() { Err("the recording has no pictures".to_owned()) } else { Ok(Self { from: if windows { System::Windows } else { System::Mac }, frames }) }
    }
}

/// One picture that is to be given.
#[derive(Debug, Clone, Copy)]
struct Turn {
    at: f64,
    look: bool,
}

fn turns(length: f64, (_, every, between): (&str, f64, usize)) -> Vec<Turn> {
    let apart = every / (between + 1) as f64;
    let many = (length / apart) as usize;
    (0..=many).map(|number| Turn { at: number as f64 * apart, look: number % (between + 1) == 0 }).collect()
}

/// What a display was shown at one moment.
#[derive(Debug, Clone, Default)]
struct Moments {
    at: f64,
    /// By the plugin's place in `PLUGINS`: its shapes as text, and the panel's.
    shapes: Vec<Vec<String>>,
    panels: Vec<Vec<String>>,
    /// The shop is in the last look, and in what is shown now.
    shop: (bool, bool),
    /// Of the newest shop: whether its seller reads, and how many rows do.
    seller: bool,
    rows: usize,
    /// What the rows are that read, as a number that says nothing of them, and where the scroll bar is.
    list: Option<(Vec<Option<u64>>, Option<i64>)>,
    covered: bool,
    look: bool,
}

struct Going {
    next: usize,
    /// The frame's number, and whether something lay over it.
    given: Option<(usize, bool)>,
    picture: Option<(usize, Arc<Pixels>)>,
    last: Option<Turn>,
    /// Where the shop's window stands, and its scale: the last place at which it was read.
    place: Option<(i64, i64, i64)>,
    moments: Vec<Moments>,
    failed: Option<String>,
}

struct Playing {
    recorded: Arc<Recorded>,
    still: Option<usize>,
    from: f64,
    covers: Vec<Cover>,
    turns: Vec<Turn>,
    going: Mutex<Going>,
    host: OnceLock<Weak<Host>>,
    reader: OnceLock<Weak<Reader<Self>>>,
    now: Arc<Mutex<f64>>,
}

/// The made clock when the first picture is taken.
const START: f64 = 1000.0;

impl Playing {
    /// Everybody else goes on with the picture before, and the display asks. Twice, since a drawing can come to the view a step late.
    fn shown(&self) {
        let last = locked(&self.going).last.take();
        let Some(host) = self.host.get().and_then(Weak::upgrade) else { return };
        let Some(turn) = last else {
            if locked(&self.going).moments.is_empty() {
                host.one_step(); // the plugins start
            }
            return;
        };
        for later in [ASKED, ASKED + 0.005] {
            *locked(&self.now) = START + turn.at + later;
            host.one_step();
        }
        let mut moment = self.moment(&host.view(), turn);
        if let Some(reader) = self.reader.get().and_then(Weak::upgrade) {
            let (look, showing) = reader.both();
            let visible = |values: &types::Snapshot| values.get("player_shop").is_some_and(|shop| shop.visible);
            moment.shop = (visible(&look.values), visible(&showing.values));
            if let Some(Value::PlayerShop(shop)) = showing.values.get("player_shop").and_then(|shop| shop.value.as_ref()) {
                (moment.seller, moment.rows) = (shop.seller.is_some(), shop.rows.iter().flatten().count());
                let number = |row: &types::PlayerShopRow| {
                    let mut hash = DefaultHasher::new();
                    (&row.name, row.price, row.per_bundle, row.sold).hash(&mut hash);
                    hash.finish()
                };
                moment.list = Some((shop.rows.iter().map(|row| row.as_ref().map(number)).collect(), shop.scroll_position));
            }
            if let Some(area) = showing.looked.area("player_shop") {
                locked(&self.going).place = Some((area.x, area.y, area.scale));
            }
        }
        locked(&self.going).moments.push(moment);
    }

    fn moment(&self, view: &Object, turn: Turn) -> Moments {
        let texts = |plugin: &str, what: &str| -> Vec<String> {
            let all = view.get("plugins").and_then(Json::list).unwrap_or_default();
            let its = all.iter().find(|one| one.get("name").and_then(Json::text) == Some(plugin));
            its.and_then(|its| its.get(what)?.list()).unwrap_or_default().iter().map(Json::written).collect()
        };
        let covered = self.covers.iter().any(|cover| cover.lies(turn.at));
        let of = |what: &str| PLUGINS.iter().map(|plugin| texts(plugin, what)).collect();
        Moments { at: turn.at, shapes: of("shapes"), panels: of("panel"), covered, look: turn.look, ..Moments::default() }
    }

    /// The next picture, when it is the kind that is asked for. A picture between two looks that shows what the one before did is not given.
    fn turn(&self, look: bool) -> Result<Option<(Turn, Arc<Pixels>)>, String> {
        let mut going = locked(&self.going);
        loop {
            let Some(turn) = self.turns.get(going.next).copied().filter(|turn| turn.look == look) else { return Ok(None) };
            going.next += 1;
            let at = self.from + turn.at + 1e-9;
            let number = self.still.unwrap_or_else(|| self.recorded.frames.iter().rposition(|(time, _)| *time <= at).unwrap_or_default());
            let covered = self.covers.iter().any(|cover| cover.lies(turn.at));
            if !look && !covered && going.given == Some((number, false)) {
                continue;
            }
            let plain = match &going.picture {
                Some((kept, pixels)) if *kept == number => pixels.clone(),
                _ => {
                    let (_, file) = self.recorded.frames.get(number).ok_or("the recording has no such picture")?;
                    let data = std::fs::read(file).map_err(|why| format!("a picture cannot be read: {}", why.kind()))?;
                    Arc::new(decoded(&data).ok_or("a picture is damaged")?)
                }
            };
            going.picture = Some((number, plain.clone()));
            let place = going.place;
            (going.given, going.last) = (Some((number, covered)), Some(turn));
            return Ok(Some((turn, if covered { self.with_covers(&plain, turn.at, place) } else { plain })));
        }
    }

    fn with_covers(&self, plain: &Pixels, at: f64, place: Option<(i64, i64, i64)>) -> Arc<Pixels> {
        let Some((x, y, scale)) = place else { return Arc::new(plain.clone()) };
        let places: Vec<_> = self.covers.iter().filter(|cover| cover.lies(at)).map(|cover| cover.part).collect();
        let view = plain.view();
        Arc::new(Pixels::by_rows(plain.height(), plain.width(), |down, row| {
            row.copy_from_slice(view.row(down));
            for (left, top, width, height) in &places {
                let (top, bottom) = (y + top * scale, y + (top + height) * scale);
                if (top..bottom).contains(&(down as i64)) {
                    let (from, to) = ((x + left * scale).max(0) as usize, (x + (left + width) * scale).max(0) as usize);
                    row.iter_mut().take(to).skip(from).for_each(|pixel| *pixel = COVER);
                }
            }
        }))
    }
}

fn window(pixels: &Pixels) -> GameWindow {
    let (width, height) = (pixels.width(), pixels.height());
    let screen = Rect { x: 0.0, y: 0.0, width: width as f64, height: height as f64 };
    GameWindow { id: 7, owner: "wine".to_owned(), title: "MapleStory".to_owned(), screen, drawing: Size { width: width as u32, height: height as u32 }, frame: None }
}

impl FrameInput for Playing {
    fn pictures_from(&self) -> Option<System> {
        Some(self.recorded.from)
    }

    fn now(&self) -> f64 {
        *locked(&self.now)
    }

    fn next(&self, _: &Stopped) -> Result<Option<Observation>, String> {
        self.shown();
        let found = match self.turn(true) {
            Ok(found) => found,
            Err(why) => {
                locked(&self.going).failed = Some(why);
                None
            }
        };
        Ok(found.map(|(turn, pixels)| {
            *locked(&self.now) = START + turn.at;
            let picture = Picture { window: window(&pixels), pixels, again: false, parts: None, surface: None };
            Observation { time: START + turn.at, look: Look::Picture(picture) }
        }))
    }

    fn between(&self, _: &Stopped) -> Option<Between> {
        if self.turns.get(locked(&self.going).next).is_none_or(|turn| turn.look) {
            return None; // `next` shows the last one
        }
        self.shown();
        let (turn, pixels) = match self.turn(false) {
            Ok(found) => found?,
            Err(why) => {
                locked(&self.going).failed = Some(why);
                return None;
            }
        };
        *locked(&self.now) = START + turn.at;
        Some(Between { time: START + turn.at, window: window(&pixels), pixels })
    }
}

/// The engine as the host asks it. What the pictures showed of the shop is noted on the way.
struct Noted(Arc<Reader<Playing>>);

impl Reads for Noted {
    fn now(&self) -> engine::view::Shown {
        self.0.now()
    }

    fn both(&self) -> (engine::view::Shown, engine::now::Showing) {
        self.0.both()
    }

    fn wake(&self, _: Wakes) {}

    fn subscribe(&self, kinds: &[String]) -> Arc<dyn host::core::Subscribed> {
        self.0.subscribe(kinds)
    }

    fn need(&self, panels: Option<std::collections::BTreeSet<String>>) {
        Reads::need(&*self.0, panels);
    }

    fn set_rate(&self, _: i64) {}

    fn start(&self) -> Result<(), String> {
        Ok(())
    }

    fn stop(&self) {}
}

fn play(asked: &Asked, recorded: &Arc<Recorded>, pace: (&'static str, f64, usize)) -> Result<Vec<Moments>, String> {
    let last = recorded.frames.last().map_or(0.0, |(time, _)| *time);
    let length = if asked.still.is_some() { asked.to.unwrap_or(STILL) } else { asked.to.unwrap_or(last).min(last) - asked.from };
    let now = Arc::new(Mutex::new(START - 1.0));
    let going = Going { next: 0, given: None, picture: None, last: None, place: None, moments: Vec::new(), failed: None };
    let playing = Arc::new(Playing {
        recorded: recorded.clone(),
        still: asked.still.map(|number| number.saturating_sub(1)),
        from: asked.from,
        covers: asked.covers.clone(),
        turns: turns(length, pace),
        going: Mutex::new(going),
        host: OnceLock::new(),
        reader: OnceLock::new(),
        now: now.clone(),
    });
    let time = now.clone();
    let clock: Clock = Arc::new(move || *locked(&time));
    let files: Arc<dyn Files> = Arc::new(Memory::new(|| 1.8e12));
    let moment = Arc::new(|| Moment { seconds: 1.8e9, offset: 0 });
    let places = Places { files: files.clone(), now: moment, clock: clock.clone(), home: None, version: "0".to_owned(), system: "a recording".to_owned(), hiding: None };
    let logs = CoreLogs::new(places, Prints::OnError(Arc::new(|_| ())));
    let log: Log = logs.clone();
    let read = files.clone();
    let around = Seen { files: files.clone(), read: Arc::new(move |path| read.read(path)), now: Arc::new(|| "2027-01-15T08:00:00+00:00".to_owned()), log: engine::Log::default() };
    let names: Vec<_> = helpers::BUILT_IN.iter().map(|helper| helper.name).collect();
    let reading = Reading { helpers: (helpers::BUILT_IN, &names), showing: true, ..Reading::new(around) };
    let reader = Arc::new(Reader { engine: Engine::new(playing.clone(), reading)?, input: playing.clone() });
    let clocks = Clocks { date: Arc::new(|| "2027-01-15T08:00:00+00:00".to_owned()), seconds: Arc::new(|| 1.8e9), web_page: false };
    let (plugin_logs, asks) = (logs.clone(), reader.clone());
    let options = Options {
        folder: PathBuf::from("/data/host"),
        settings_folder: None,
        home: PathBuf::from("/home"),
        manifests: manifests(&log)?,
        development: None,
        browser: false,
        local: false,
        checking: false,
        usual_rate: Some(10),
        log_file_kb: None,
        log_files_kept: None,
        font_set: None,
        reads: None,
        hide: None,
        collector: None,
        icons: None,
        starts: Arc::new(InProgram {
            makes: Box::new(move |manifest, around| made(&manifest.name, around, &clocks)),
            version: "0".to_owned(),
            files: files.clone(),
            time: Arc::new(|| 1.8e9),
        }),
        plugin_log: Box::new(move |name, sizes| Some(plugin_logs.plugin_log(Path::new("/data/host/logs"), name, sizes))),
        saying: Arc::new(Sentences::new(reader::analysis::ALL)),
        engine: Box::new(move |_| Ok(Arc::new(Noted(asks)))),
        shelf: Shelf::plain(files, Arc::new(|| "20270115-080000".to_owned())),
        log,
        logs,
        clock,
        pause: Arc::new(|_| ()),
        opening_pause: Arc::new(|_| ()),
    };
    let host = Host::new(options).map_err(|refused| match refused {
        Refused::Wrong(why) | Refused::StillHeld(_, why) => why,
    })?;
    host.send(&Object::new().with("type", "turn").with("plugin", "debugger").with("on", true).into())?;
    playing.host.set(Arc::downgrade(&host)).map_err(|_| "a host is there already".to_owned())?;
    playing.reader.set(Arc::downgrade(&reader)).map_err(|_| "a reader is there already".to_owned())?;
    // The engine's thread steps the host too, before each picture, so the plugins start and stay on it
    reader.engine.start()?;
    reader.engine.wait(None);
    let (failed, moments) = {
        let mut going = locked(&playing.going);
        (going.failed.take(), std::mem::take(&mut going.moments))
    };
    let error = reader.engine.last_error();
    drop(host);
    match failed {
        Some(why) => Err(why),
        None if !error.is_empty() => Err(error),
        None => Ok(moments),
    }
}

/// So often and so long was something gone that came back within a second.
#[derive(Debug, Default)]
struct Blinks(Vec<(f64, f64)>);

impl std::fmt::Display for Blinks {
    fn fmt(&self, to: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        let mut lasted: Vec<f64> = self.0.iter().map(|(_, lasted)| *lasted).collect();
        lasted.sort_by(f64::total_cmp);
        match (lasted.get(lasted.len() / 2), lasted.last()) {
            (Some(middle), Some(longest)) => write!(to, "{:4} ({middle:.2} s, at most {longest:.2})", lasted.len()),
            _ => write!(to, "   0"),
        }
    }
}

/// The times at which something was there, gone, and there again within `BLINK` seconds.
fn blinks(there: impl Iterator<Item = (f64, bool)>) -> Blinks {
    let (mut found, mut gone, mut before) = (Vec::new(), None, false);
    for (at, is) in there {
        match (before, is) {
            (true, false) => gone = Some(at),
            (false, true) => found.extend(gone.take().map(|since| (since, at - since)).filter(|(_, lasted)| *lasted <= BLINK)),
            _ => {}
        }
        before = is;
    }
    Blinks(found)
}

/// The same for each shape by itself: one that says the same at the same place.
fn each_shape(moments: &[Moments], plugin: usize) -> Blinks {
    let mut seen: BTreeMap<&str, Vec<bool>> = BTreeMap::new();
    for (number, moment) in moments.iter().enumerate() {
        for shape in moment.shapes.get(plugin).into_iter().flatten() {
            let there = seen.entry(shape).or_insert_with(|| vec![false; moments.len()]);
            if let Some(there) = there.get_mut(number) {
                *there = true;
            }
        }
    }
    Blinks(seen.values().flat_map(|there| blinks(moments.iter().map(|moment| moment.at).zip(there.iter().copied())).0).collect())
}

/// Whether the list is surely another one: it was scrolled, or a row reads as something else.
fn moved(one: &Moments, other: &Moments) -> bool {
    let (Some((rows, bar)), Some((others, other_bar))) = (&one.list, &other.list) else { return false };
    let differ = |(one, other): (&Option<u64>, &Option<u64>)| one.zip(*other).is_some_and(|(one, other)| one != other);
    bar.zip(*other_bar).is_some_and(|(one, other)| one != other) || rows.iter().zip(others).any(differ)
}

/// Those between whose ends the list is another one: the player turned a page. The others are false in any case.
fn at_a_new_list(moments: &[Moments], all: &Blinks) -> usize {
    let turned = |(from, lasted): &&(f64, f64)| {
        let before = moments.iter().rfind(|moment| moment.at < from - 1e-6);
        let after = moments.iter().find(|moment| moment.at > from + lasted - 1e-6);
        before.zip(after).is_some_and(|(before, after)| moved(before, after))
    };
    all.0.iter().filter(turned).count()
}

/// Times at which this of the panel was something else for a second at most and then the old again.
fn panel_blinks<T: PartialEq>(moments: &[Moments], of: impl Fn(&Moments) -> T) -> Blinks {
    let mut found = Vec::new();
    let mut runs: Vec<(f64, T)> = Vec::new();
    for (at, is) in moments.iter().map(|moment| (moment.at, of(moment))) {
        if runs.last().is_none_or(|(_, last)| *last != is) {
            runs.push((at, is));
        }
    }
    for three in runs.windows(3) {
        if let [(_, one), (from, _), (to, other)] = three
            && one == other
            && to - from <= BLINK
        {
            found.push((*from, to - from));
        }
    }
    Blinks(found)
}

pub fn run(words: &[String]) -> Result<bool, String> {
    let asked = asked(words)?;
    let recorded = Arc::new(Recorded::read(&asked.folder)?);
    for pace in PACES {
        let moments = play(&asked, &recorded, pace)?;
        let open = moments.iter().filter(|moment| moment.shop.1).count();
        println!("{}: {} pictures, {open} with the shop; the shop itself blinks {}", pace.0, moments.len(), blinks(moments.iter().map(|moment| (moment.at, moment.shop.1))));
        for (number, plugin) in PLUGINS.iter().enumerate() {
            let all = blinks(moments.iter().map(|moment| (moment.at, moment.shapes.get(number).is_some_and(|shapes| !shapes.is_empty()))));
            let length = panel_blinks(&moments, |moment| moment.panels.get(number).map_or(0, Vec::len));
            let words = panel_blinks(&moments, |moment| moment.panels.get(number).cloned());
            let single = each_shape(&moments, number);
            println!(
                "    {plugin}: all shapes {all}, {} of them at a new list; single shapes {single}, {}; panel's length {length}; its words {words}",
                at_a_new_list(&moments, &all),
                at_a_new_list(&moments, &single)
            );
            for (at, lasted) in all.0.iter().filter(|_| asked.show) {
                let said = moments.iter().filter(|moment| (*at - 0.101..=at + lasted + 0.001).contains(&moment.at));
                for one in said {
                    let shapes = one.shapes.get(number).map_or(0, Vec::len);
                    let kind = if one.look { "look" } else { "between" };
                    let Moments { shop, seller, rows, covered, .. } = one;
                    println!("        {:.2} {kind}: {shapes} shapes; shop in look {}, now {}; seller {seller}, {rows} rows read, covered {covered}", one.at, shop.0, shop.1);
                }
            }
        }
    }
    Ok(true)
}
