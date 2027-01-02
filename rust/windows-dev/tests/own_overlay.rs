//! The overlay's own windows over a window that these tests make in place of the game's. All are shown on the screen, without taking the keyboard, so these
//! tests run only with LEAFPEEK_LIVE=1, and best while nobody moves the mouse. No key and no movement of the mouse is made: what Windows would tell of the
//! mouse is handed to the overlay's window directly.
//!
//! How the windows lie among others, and that the game's program hears nothing of them, is checked by Python's own live tests with this canvas, beside a
//! stand-in in another process: `tests/platform_contract/test_win_overlay_rust.py`.

#![cfg(windows)]
#![allow(clippy::unwrap_used)]
// Every call here either only asks, and takes any number for a window, or hands a message to a window of this thread's own. What is written goes into a value
// that lives until the call is over.
#![allow(clippy::undocumented_unsafe_blocks)]

mod made;

use std::cell::RefCell;
use std::rc::Rc;
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::mpsc::channel;
use std::thread::JoinHandle;
use std::time::{Duration, Instant};

use around::given::{CoreLog, Line};
use leafpeek_windows_dev::{WinCanvas, WinWindowFinder, frame_source};
use overlay::Ask;
use overlay::settings::OverlaySettings;
use screen::{Answer, Around, Opens, Screen, Tells};
use system::{Action, Button, Canvas, Colour, Drag, Dragged, Event, FrameSource, GameWindow, Outline, RoundedBox, ScrollArea, Shape, Wheel, WindowAction, WindowFinder};
use types::Json;
use windows::Win32::Foundation::{COLORREF, HWND, LPARAM, POINT, RECT, WPARAM};
use windows::Win32::Graphics::Gdi::{CLR_INVALID, GetDC, GetPixel, ReleaseDC};
use windows::Win32::UI::WindowsAndMessaging::{
    CreateWindowExW, DestroyWindow, DispatchMessageW, GW_HWNDPREV, GWL_EXSTYLE, GetForegroundWindow, GetWindow, GetWindowLongPtrW, GetWindowRect, HWND_TOPMOST, IsWindow,
    IsWindowVisible, LWA_ALPHA, MA_NOACTIVATE, MSG, MWMO_INPUTAVAILABLE, MsgWaitForMultipleObjectsEx, PM_REMOVE, PeekMessageW, QS_ALLINPUT, SW_SHOWNOACTIVATE, SWP_NOACTIVATE,
    SWP_NOMOVE, SWP_NOSIZE, SetLayeredWindowAttributes, SetWindowPos, ShowWindow, WM_LBUTTONDOWN, WM_LBUTTONUP, WM_MOUSEACTIVATE, WM_MOUSEWHEEL, WS_EX_LAYERED, WS_EX_NOACTIVATE,
    WS_EX_TOOLWINDOW, WS_EX_TOPMOST, WS_EX_TRANSPARENT, WS_POPUP, WindowFromPoint,
};
use windows::core::w;

use made::{BACKGROUND, Do, LONG, Own, may_show};

fn handle(number: isize) -> HWND {
    HWND(number as *mut _)
}

/// The game's stand-in at (300, 200), 1000 x 700, and a canvas.
struct Scene {
    /// One scene at a time: all stand at the same place.
    _alone: std::sync::MutexGuard<'static, ()>,
    game: Own,
    finder: WinWindowFinder,
    canvas: WinCanvas,
    drawing: HWND,
    controls: HWND,
}

impl Scene {
    fn new(class: &'static str) -> Self {
        static ALONE: std::sync::Mutex<()> = std::sync::Mutex::new(());
        let alone = ALONE.lock().unwrap_or_else(std::sync::PoisonError::into_inner);
        // Every measurement of the test is in the screen's own pixels
        leafpeek_windows_dev::scaling::prepare_process();
        let canvas = WinCanvas::new().unwrap();
        let (drawing, controls) = canvas.numbers().unwrap();
        Self { _alone: alone, game: Own::new(class), finder: WinWindowFinder { class: class.to_owned() }, canvas, drawing: handle(drawing), controls: handle(controls) }
    }

    fn window(&self) -> GameWindow {
        self.finder.find_game_window().unwrap().unwrap()
    }

    fn show(&mut self) {
        let window = self.window();
        self.canvas.show(&window, &shapes());
    }

    fn game(&self) -> HWND {
        handle(self.window().id as isize)
    }

    /// What the player's mouse did, told as Windows tells it.
    fn told(&mut self, message: u32, keys: usize, x: i32, y: i32) -> Vec<Event> {
        let place = LPARAM(((y as u32) << 16 | x as u32 & 0xFFFF) as isize);
        unsafe { DispatchMessageW(&MSG { hwnd: self.controls, message, wParam: WPARAM(keys), lParam: place, ..MSG::default() }) };
        let mut events = Vec::new();
        self.canvas.wait(Duration::ZERO, &mut |event| events.push(event));
        events
    }
}

fn topmost(window: HWND) -> bool {
    unsafe { GetWindowLongPtrW(window, GWL_EXSTYLE) as u32 & WS_EX_TOPMOST.0 != 0 }
}

const RED: Colour = Colour::new(255, 0, 0);

/// A red outline of 10 pixels, a green surface, a button that can be dragged, and a scroll area with nothing in it.
fn shapes() -> Vec<Shape> {
    let drag = Some(Drag { what: Dragged::Dock, x: 0.0, y: 0.0, scale: 1.0 });
    vec![
        Outline { colour: RED, thickness: Some(10.0), ..Outline::new(100.0, 100.0, 200.0, 100.0) }.into(),
        RoundedBox { fill: Some(Colour::GREEN), ..RoundedBox::new(400.0, 100.0, 50.0, 50.0) }.into(),
        Button {
            drag,
            drawn: vec![RoundedBox { fill: Some(RED), ..RoundedBox::new(500.0, 100.0, 80.0, 40.0) }.into()],
            ..Button::new(500.0, 100.0, 80.0, 40.0, "", Action::Capture)
        }
        .into(),
        ScrollArea { x: 600.0, y: 300.0, width: 100.0, height: 100.0, wheel: Wheel { card: "card".to_owned(), most: 3 } }.into(),
    ]
}

/// What the screen shows at a place, as soon as it is this colour, or one step beside it: an area that takes the mouse is laid over the game at 1 of 255. The system puts the windows together a moment after each change.
fn on_screen(x: i32, y: i32, wanted: [u8; 3]) {
    let begun = Instant::now();
    loop {
        let screen = unsafe { GetDC(None) };
        let found = unsafe { GetPixel(screen, x, y) };
        unsafe { ReleaseDC(None, screen) };
        assert_ne!(found.0, CLR_INVALID);
        let [red, green, blue, _] = found.0.to_le_bytes();
        if [blue, green, red].iter().zip(wanted).all(|(found, wanted)| found.abs_diff(wanted) <= 1) {
            return;
        }
        assert!(begun.elapsed() < Duration::from_secs(2), "at {x}, {y}: {:?}, not {wanted:?}", [blue, green, red]);
        std::thread::yield_now();
    }
}

#[test]
fn it_lies_over_the_game_and_takes_only_its_own_clicks() {
    if !may_show() {
        return;
    }
    let mut scene = Scene::new("LeafPeekOverlayOver");
    let active = unsafe { GetForegroundWindow() };
    scene.show();
    let style = |window| unsafe { GetWindowLongPtrW(window, GWL_EXSTYLE) } as u32;
    for (window, through) in [(scene.drawing, true), (scene.controls, false)] {
        assert_ne!(style(window) & WS_EX_LAYERED.0, 0);
        assert_ne!(style(window) & WS_EX_NOACTIVATE.0, 0);
        assert_eq!(style(window) & WS_EX_TRANSPARENT.0 != 0, through);
        let mut place = RECT::default();
        unsafe { GetWindowRect(window, &mut place) }.unwrap();
        assert_eq!((place.left, place.top, place.right, place.bottom), (300, 200, 1300, 900));
        assert!(topmost(window));
    }
    // What the player sees
    on_screen(300 + 100, 200 + 150, [0, 0, 255]);
    on_screen(300 + 425, 200 + 125, [0, 255, 0]);
    on_screen(300 + 540, 200 + 120, [0, 0, 255]);
    on_screen(300 + 200, 200 + 150, BACKGROUND);
    on_screen(300 + 650, 200 + 350, BACKGROUND);
    // Where a click goes
    let at = |x: i32, y: i32| unsafe { WindowFromPoint(POINT { x: 300 + x, y: 200 + y }) };
    let game = scene.game();
    assert_eq!([at(100, 150), at(425, 125), at(540, 120), at(650, 350), at(599, 350), at(5, 5)], [game, game, scene.controls, scene.controls, game, game]);
    assert_eq!(unsafe { GetForegroundWindow() }, active);
    // Windows' own picture of the game has nothing of it
    let source = frame_source(std::sync::Arc::new(|| 0.0));
    let frame = source.grab(&scene.window(), LONG).unwrap();
    assert_eq!([(150, 100), (125, 425), (120, 540)].map(|(row, column)| frame.pixels().view().pixel(row, column).unwrap()), [BACKGROUND; 3]);
    source.close();
    // It follows the game, and goes when the game is minimized
    scene.game.does(Do::Place(340, 230, 1000, 700));
    scene.show();
    on_screen(340 + 100, 230 + 150, [0, 0, 255]);
    let window = scene.window();
    scene.game.does(Do::Minimize);
    scene.canvas.show(&scene.finder.refresh(&window).unwrap().unwrap(), &shapes());
    let shown = |window| unsafe { IsWindowVisible(window) }.as_bool();
    assert!(!shown(scene.drawing) && !shown(scene.controls));
    scene.game.does(Do::Restore);
    scene.show();
    assert!(shown(scene.drawing) && shown(scene.controls));
    scene.canvas.close();
    assert!(![scene.drawing, scene.controls].iter().any(|&window| unsafe { IsWindow(Some(window)) }.as_bool()));
}

#[test]
fn the_mouse_on_its_buttons() {
    if !may_show() {
        return;
    }
    let mut scene = Scene::new("LeafPeekOverlayMouse");
    scene.show();
    let answer = unsafe { DispatchMessageW(&MSG { hwnd: scene.controls, message: WM_MOUSEACTIVATE, ..MSG::default() }) };
    assert_eq!(answer.0, MA_NOACTIVATE as isize);
    assert_eq!(scene.told(WM_LBUTTONDOWN, 1, 499, 120), []);
    assert_eq!(scene.told(WM_LBUTTONDOWN, 1, 500, 120), [Event::Pressed(Action::Capture)]);
    // While the button is held, the whole window takes the mouse
    let at = |x: i32, y: i32| unsafe { WindowFromPoint(POINT { x: 300 + x, y: 200 + y }) };
    assert_eq!(at(5, 5), scene.controls);
    let ended = scene.told(WM_LBUTTONUP, 0, 510, 130);
    assert!(matches!(ended.as_slice(), [Event::Dragged { done: true, .. }]), "{ended:?}");
    assert_eq!(at(5, 5), scene.game());
    // The wheel's place is on the screen
    let (towards, away) = ((-120_i32 as u32 as usize) << 16 & 0xFFFF_0000, 240 << 16);
    let wheel = |steps| Event::Turned { wheel: Wheel { card: "card".to_owned(), most: 3 }, steps };
    assert_eq!(scene.told(WM_MOUSEWHEEL, towards, 300 + 650, 200 + 350), [wheel(1.0)]);
    assert_eq!(scene.told(WM_MOUSEWHEEL, away, 300 + 650, 200 + 350), [wheel(-2.0)]);
    assert_eq!(scene.told(WM_MOUSEWHEEL, away, 300 + 5, 200 + 5), []);
    // Hiding ends a drag, which is told at the next wait
    assert_eq!(scene.told(WM_LBUTTONDOWN, 1, 500, 120).len(), 1);
    scene.canvas.hide();
    let mut events = Vec::new();
    scene.canvas.wait(Duration::ZERO, &mut |event| events.push(event));
    assert!(matches!(events.as_slice(), [Event::Dragged { done: true, .. }]), "{events:?}");
}

struct Nobody;

impl CoreLog for Nobody {
    fn take(&self, _: Line) {}
}

impl Opens for Nobody {
    fn local(&self) -> bool {
        true
    }

    fn page(&self) -> bool {
        false
    }

    fn of(&self, _: &str, _: &str) -> Result<Answer, String> {
        Err("nothing opens here".to_owned())
    }

    fn open(&self, _: system::place::Target, _: Tells) {}
}

/// Shows what the overlay draws of this view, and gives its buttons.
fn bar(scene: &mut Scene, screen: &mut Screen, view: &Json) -> Vec<Button> {
    let canvas = RefCell::new(&mut scene.canvas);
    let measure = |text: &str, size: f64, face, weight| canvas.borrow_mut().measure(text, size, face, weight, 1.0);
    let shapes = screen.shapes(view, &[], &Ask { measure: &measure, pointer: &|| None }).unwrap();
    let window = scene.window();
    scene.canvas.show(&window, &shapes);
    shapes.into_iter().filter_map(|shape| if let Shape::Button(button) = shape { Some(button) } else { None }).collect()
}

/// The overlay's real bar on its real window: what lies on the screen at a plugin's name and at its power sign is the overlay's, and a press there does what it says.
#[test]
fn a_press_on_a_plugins_name_hides_it_and_one_on_its_power_sign_turns_it_off() {
    if !may_show() {
        return;
    }
    let mut scene = Scene::new("LeafPeekOverlayBar");
    let sent = Rc::<RefCell<Vec<Json>>>::default();
    let sends = Rc::clone(&sent);
    let around = Around {
        send: Box::new(move |message| sends.borrow_mut().push(message)),
        capture: None,
        opens: Box::new(Nobody),
        pixels: None,
        log: Arc::new(Nobody),
        clock: Arc::new(|| 0.0),
        time: Arc::new(|| 0.0),
        ahead: Box::new(|_| Some(0)),
    };
    let mut screen = Screen::new(around, OverlaySettings::unkept());
    let view = r#"{"picture": [1000, 700], "scale": 1, "elements": 1, "plugins": [{"name": "tracker", "title": "Tracker", "short_title": null, "from": "leafpeek", "on": true,
        "problem": "", "groups": [], "shapes": [], "panel": [{"type": "row", "pieces": [{"text": "some EXP"}]}]}]}"#;
    let view = Json::parse(view).unwrap();
    let card = |buttons: &[Button]| buttons.iter().any(|button| button.action == Action::Fold("tracker".to_owned()));
    let (name, power) = (Action::ShowOrHide("tracker".to_owned()), Action::Window(WindowAction::Start { plugin: "tracker".to_owned(), on: false }));

    let mut buttons = bar(&mut scene, &mut screen, &view);
    assert!(card(&buttons));
    // On the letters, on the dot, which does the same, and on the power sign, which lies on the name's button
    for (wanted, part, has_card, messages) in [(&name, 0.8, false, 0), (&name, 0.1, true, 0), (&power, 0.5, true, 1)] {
        let button = buttons.iter().find(|button| button.action == *wanted).unwrap();
        let (x, y) = ((button.x + button.width * part) as i32, (button.y + button.height / 2.0) as i32);
        assert_eq!(unsafe { WindowFromPoint(POINT { x: 300 + x, y: 200 + y }) }, scene.controls, "{wanted:?}");
        let mut events = scene.told(WM_LBUTTONDOWN, 1, x, y);
        events.extend(scene.told(WM_LBUTTONUP, 0, x, y));
        assert_eq!(events, [Event::Pressed(wanted.clone())]);
        for event in &events {
            screen.act(event);
        }
        buttons = bar(&mut scene, &mut screen, &view);
        assert_eq!((card(&buttons), sent.borrow().len()), (has_card, messages), "{wanted:?}");
    }
    let wanted = Json::parse(r#"{"type": "setting", "owner": "tracker", "name": "started", "value": false}"#).unwrap();
    assert_eq!(*sent.borrow(), [wanted]);
}

/// Whether one window lies above another, by the walk that the overlay makes too.
fn lies_above(one: HWND, other: HWND) -> bool {
    let mut at = other;
    for _ in 0..1000 {
        match unsafe { GetWindow(at, GW_HWNDPREV) } {
            Ok(next) if next == one => return true,
            Ok(next) if !next.is_invalid() => at = next,
            _ => return false,
        }
    }
    false
}

/// Windows may put other windows of the computer above these meanwhile, so only the order of the test's own is looked at.
#[test]
fn it_rises_only_above_a_window_that_touches_the_game() {
    if !may_show() {
        return;
    }
    let mut scene = Scene::new("LeafPeekOverlayRises");
    let in_order = |scene: &Scene| {
        [scene.drawing, scene.controls].iter().all(|&window| topmost(window)) && lies_above(scene.drawing, scene.game()) && lies_above(scene.controls, scene.drawing)
    };
    for _ in 0..2 {
        scene.show(); // the second time the same shapes, at the same place
        assert!(in_order(&scene));
    }
    // Another topmost window over 4 pixels of the game's corner, which is too little to cover it, and then one that begins where the game ends
    for (left, touches) in [(1296, true), (1300, false)] {
        let style = WS_EX_TOPMOST | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW;
        let other = unsafe { CreateWindowExW(style, w!("STATIC"), w!("LeafPeek own-window test"), WS_POPUP, left, 896, 60, 60, None, None, None, None) }.unwrap();
        let _ = unsafe { ShowWindow(other, SW_SHOWNOACTIVATE) };
        assert!(lies_above(other, scene.controls), "a new topmost window lies above the older ones");
        scene.show();
        assert_eq!(lies_above(scene.drawing, other), touches, "at {left}");
        assert!(in_order(&scene));
        unsafe { DestroyWindow(other) }.unwrap();
    }
}

/// A see-through window of another thread over the whole game, which lets clicks through and puts itself on top again every few milliseconds until it is dropped.
struct Insists {
    window: isize,
    ends: Arc<AtomicBool>,
    thread: Option<JoinHandle<()>>,
}

impl Insists {
    fn new() -> Self {
        let (ends, (tell, made)) = (Arc::new(AtomicBool::new(false)), channel());
        let end = ends.clone();
        let thread = std::thread::spawn(move || {
            let _pixels = leafpeek_windows_dev::scaling::PhysicalPixels::new().unwrap();
            let style = WS_EX_TOPMOST | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW | WS_EX_LAYERED | WS_EX_TRANSPARENT;
            let window = unsafe { CreateWindowExW(style, w!("STATIC"), w!("LeafPeek own-window test"), WS_POPUP, 300, 200, 1000, 700, None, None, None, None) }.unwrap();
            unsafe { SetLayeredWindowAttributes(window, COLORREF(0), 0, LWA_ALPHA) }.unwrap(); // nothing of it is seen
            let _ = unsafe { ShowWindow(window, SW_SHOWNOACTIVATE) };
            tell.send(window.0 as isize).unwrap();
            while !end.load(Ordering::SeqCst) {
                let _ = unsafe { SetWindowPos(window, Some(HWND_TOPMOST), 0, 0, 0, 0, SWP_NOACTIVATE | SWP_NOMOVE | SWP_NOSIZE) };
                let mut message = MSG::default();
                unsafe { MsgWaitForMultipleObjectsEx(None, 5, QS_ALLINPUT, MWMO_INPUTAVAILABLE) };
                while unsafe { PeekMessageW(&mut message, None, 0, 0, PM_REMOVE) }.as_bool() {
                    unsafe { DispatchMessageW(&message) };
                }
            }
            unsafe { DestroyWindow(window) }.unwrap();
        });
        Self { window: made.recv_timeout(LONG).unwrap(), ends, thread: Some(thread) }
    }
}

impl Drop for Insists {
    fn drop(&mut self) {
        self.ends.store(true, Ordering::SeqCst);
        let _ = self.thread.take().map(JoinHandle::join);
    }
}

/// Each time the two change places the overlay can be missing for a moment. How often the screen shows that is told and not judged, since it is up to Windows.
#[test]
fn with_a_see_through_window_that_insists_on_the_top_there_is_no_contest() {
    if !may_show() {
        return;
    }
    let mut scene = Scene::new("LeafPeekOverlayContest");
    scene.show();
    let other = Insists::new();
    let (before, mut looks, mut missing, mut seen) = (scene.canvas.placed(), 0, 0, 0);
    let begun = Instant::now();
    while begun.elapsed() < Duration::from_secs(4) {
        // The other is on top again before each look, which takes it some milliseconds
        let waits = Instant::now();
        while !lies_above(handle(other.window), scene.controls) {
            assert!(waits.elapsed() < LONG, "the other window does not come back");
            std::thread::yield_now();
        }
        let window = scene.window();
        scene.canvas.show(&window, &shapes());
        looks += 1;
        let screen = unsafe { GetDC(None) };
        let next = Instant::now() + Duration::from_millis(50); // the time between two drawings
        while Instant::now() < next {
            missing += usize::from(unsafe { GetPixel(screen, 405, 305) }.0 != 0x0000_00FF);
            seen += 1;
        }
        unsafe { ReleaseDC(None, screen) };
    }
    // What was asked of Windows counts, and not the order found afterwards: the other may be on top again by then
    let rose = scene.canvas.placed() - before;
    eprintln!("{looks} drawings, {rose} times ours were placed anew; the outline was missing in {missing} of {seen} looks at the screen");
    assert!(looks > 20 && rose <= 1, "{rose} of {looks}");
    assert!([scene.drawing, scene.controls].iter().all(|&window| topmost(window)) && lies_above(scene.controls, scene.drawing));
}

#[test]
fn how_long_a_drawing_takes() {
    if !may_show() {
        return;
    }
    let mut scene = Scene::new("LeafPeekOverlayTime");
    let window = scene.window();
    let mut took = |shapes: &[Shape]| {
        let begun = Instant::now();
        scene.canvas.show(&window, shapes);
        begun.elapsed()
    };
    let mut other = shapes();
    let first = took(&other);
    let same = (0..20).map(|_| took(&other)).max().unwrap();
    other.push(Outline::new(0.0, 0.0, 999.0, 699.0).into());
    eprintln!("the first drawing of 1000 x 700: {first:?}; the same again: {same:?} at worst; with the whole changed: {:?}", took(&other));
    assert!(same < Duration::from_millis(20));
}

/// These show nothing on the screen.
#[test]
fn without_a_game_it_measures_and_shows_nothing() {
    let mut canvas = WinCanvas::new().unwrap();
    let (drawing, controls) = canvas.numbers().unwrap();
    let nowhere = GameWindow {
        id: 1,
        owner: "LeafPeekNoSuchWindow".to_owned(),
        title: String::new(),
        screen: system::Rect { x: 0.0, y: 0.0, width: 100.0, height: 100.0 },
        drawing: system::Size { width: 100, height: 100 },
        frame: None,
    };
    canvas.show(&nowhere, &shapes());
    let there = |number: isize| unsafe { (IsWindow(Some(handle(number))).as_bool(), IsWindowVisible(handle(number)).as_bool()) };
    assert_eq!([there(drawing), there(controls)], [(true, false); 2]);
    let wide = canvas.measure("Meso 1,234", 12.0, system::Face::System, 500, 1.0);
    assert!((40.0..90.0).contains(&wide), "{wide}");
    assert_eq!(canvas.measure("Meso 1,234", 6.0, system::Face::System, 500, 2.0), wide / 2.0);
    let begun = Instant::now();
    canvas.wait(Duration::from_millis(40), &mut |_| {});
    assert!((Duration::from_millis(40)..Duration::from_secs(2)).contains(&begun.elapsed()));
    canvas.close();
    assert_eq!([there(drawing), there(controls)], [(false, false); 2]);
    canvas.show(&nowhere, &shapes());
    canvas.wait(Duration::ZERO, &mut |_| {});
}
