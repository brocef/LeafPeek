//! The overlay's own windows over a window that these tests make in place of the game's. All are shown on the screen, without taking the keyboard, so these
//! tests run only with LEAFPEEK_LIVE=1, and best while nobody moves the mouse. No key and no movement of the mouse is made: what Windows would tell of the
//! mouse is handed to the overlay's window directly. Follows `tests/platform_contract/test_win_overlay.py`.

#![cfg(windows)]
#![allow(clippy::unwrap_used)]
// Every call here either only asks, and takes any number for a window, or hands a message to a window of this thread's own. What is written goes into a value
// that lives until the call is over.
#![allow(clippy::undocumented_unsafe_blocks)]

mod made;

use std::time::{Duration, Instant};

use leafpeek_windows::{WinCanvas, WinWindowFinder, frame_source};
use system::{Action, Button, Canvas, Colour, Drag, Dragged, Event, FrameSource, GameWindow, Outline, RoundedBox, ScrollArea, Shape, Wheel, WindowFinder};
use windows::Win32::Foundation::{HWND, LPARAM, POINT, RECT, WPARAM};
use windows::Win32::Graphics::Gdi::{CLR_INVALID, GetDC, GetPixel, ReleaseDC};
use windows::Win32::UI::WindowsAndMessaging::{
    DispatchMessageW, GW_HWNDPREV, GWL_EXSTYLE, GetForegroundWindow, GetWindow, GetWindowLongPtrW, GetWindowRect, IsWindow, IsWindowVisible, MA_NOACTIVATE, MSG, WM_LBUTTONDOWN,
    WM_LBUTTONUP, WM_MOUSEACTIVATE, WM_MOUSEWHEEL, WS_EX_LAYERED, WS_EX_NOACTIVATE, WS_EX_TOPMOST, WS_EX_TRANSPARENT, WindowFromPoint,
};

use made::{BACKGROUND, Do, LONG, Own, may_show};

fn handle(number: isize) -> HWND {
    HWND(number as *mut _)
}

/// The game's stand-in at (300, 200), 1000 x 700, and a canvas.
struct Scene {
    game: Own,
    finder: WinWindowFinder,
    canvas: WinCanvas,
    drawing: HWND,
    controls: HWND,
}

impl Scene {
    fn new(class: &'static str) -> Self {
        // Every measurement of the test is in the screen's own pixels
        leafpeek_windows::scaling::prepare_process();
        let canvas = WinCanvas::new().unwrap();
        let (drawing, controls) = canvas.numbers().unwrap();
        Self { game: Own::new(class), finder: WinWindowFinder { class: class.to_owned() }, canvas, drawing: handle(drawing), controls: handle(controls) }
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

    /// Our two windows and the game's, or a covering one, from the lowest up. Windows that can be seen alone.
    fn above_game(&self, many: usize) -> Vec<HWND> {
        let up = |from: &HWND| unsafe { GetWindow(*from, GW_HWNDPREV) }.ok().filter(|found| !found.is_invalid());
        std::iter::successors(up(&self.game()), up).filter(|&window| unsafe { IsWindowVisible(window) }.as_bool()).take(many).collect()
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

/// What the screen shows at a place, as soon as it is this colour. The system puts the windows together a moment after each change.
fn on_screen(x: i32, y: i32, wanted: [u8; 3]) {
    let begun = Instant::now();
    loop {
        let screen = unsafe { GetDC(None) };
        let found = unsafe { GetPixel(screen, x, y) };
        unsafe { ReleaseDC(None, screen) };
        assert_ne!(found.0, CLR_INVALID);
        let [red, green, blue, _] = found.0.to_le_bytes();
        if [blue, green, red] == wanted {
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
fn what_covers_the_game_covers_it_too() {
    if !may_show() {
        return;
    }
    let mut scene = Scene::new("LeafPeekOverlayUnder");
    scene.show();
    assert!(topmost(scene.drawing) && topmost(scene.controls));
    let cover = Own::new("LeafPeekOverlayCover");
    let covering = handle(WinWindowFinder { class: "LeafPeekOverlayCover".to_owned() }.find_game_window().unwrap().unwrap().id as isize);
    cover.does(Do::Raise);
    let both = [scene.drawing, scene.controls];
    for _ in 0..3 {
        scene.show();
        assert_eq!(scene.above_game(3), [scene.drawing, scene.controls, covering]);
        assert!(!both.iter().any(|&window| topmost(window)));
        on_screen(300 + 540, 200 + 120, BACKGROUND);
    }
    // A click raises the game above all of them
    scene.game.does(Do::Raise);
    scene.show();
    assert!(both.iter().all(|&window| topmost(window)));
    on_screen(300 + 540, 200 + 120, [0, 0, 255]);
    cover.does(Do::Raise);
    scene.show();
    assert_eq!(scene.above_game(3), [scene.drawing, scene.controls, covering]);
    // It no longer covers the game
    cover.does(Do::Place(300, 1000, 1000, 100));
    scene.show();
    assert!(both.iter().all(|&window| topmost(window)));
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
