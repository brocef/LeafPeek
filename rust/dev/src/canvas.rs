//! `leafpeek-dev canvas`: Windows' canvas in Rust as a program, for Python's own live tests of the overlay (`tests/platform_contract/test_win_overlay_rust.py`).
//! It answers each line of standard input with one of JSON, and takes its windows' messages all the time, as the overlay does between two drawings.

use std::io::{BufRead, Write};
use std::sync::mpsc::{TryRecvError, channel};
use std::time::Duration;

use leafpeek_windows::WinCanvas;
use serde_json::{Value, json};
use system::{Canvas, Event, GameWindow, Rect, Size};

use crate::mac::{number_of, shapes, text_of, whole};

fn window(given: &Value) -> Option<GameWindow> {
    let n = |name: &str| number_of(given, name);
    Some(GameWindow {
        id: whole(given, "id")?,
        owner: text_of(given, "owner")?.to_owned(),
        title: String::new(),
        screen: Rect { x: n("x")?, y: n("y")?, width: n("width")?, height: n("height")? },
        drawing: Size { width: whole(given, "across")?, height: whole(given, "down")? },
        frame: None,
    })
}

fn written(event: &Event) -> Value {
    match event {
        Event::Pressed(_) => json!({"pressed": true}),
        Event::Dragged { dx, dy, done, .. } => json!({"dragged": [dx, dy, done]}),
        Event::Turned { steps, .. } => json!({"turned": steps}),
    }
}

/// Does what a line asks for. None when it cannot be read.
fn does(canvas: &mut WinCanvas, asked: &Value) -> Option<()> {
    match text_of(asked, "do")? {
        "show" => canvas.show(&window(asked.get("window")?)?, &shapes(asked.get("shapes")?)?),
        "hide" => canvas.hide(),
        "close" => canvas.close(),
        "mouse" => canvas.hears(whole(asked, "message")?, whole(asked, "keys")?, (whole(asked, "x")?, whole(asked, "y")?)),
        "events" => {}
        _ => return None,
    }
    Some(())
}

pub fn run() -> Result<bool, String> {
    leafpeek_windows::scaling::prepare_process();
    let mut canvas = WinCanvas::new()?;
    let (tell, told) = channel();
    std::thread::spawn(move || std::io::stdin().lock().lines().map_while(Result::ok).try_for_each(|line| tell.send(line)));
    let answer = |value: Value| writeln!(std::io::stdout().lock(), "{value}").map_err(|error| error.to_string());
    answer(json!(canvas.numbers()))?;
    let mut events = Vec::new();
    loop {
        canvas.wait(Duration::from_millis(5), &mut |event| events.push(written(&event)));
        let line = match told.try_recv() {
            Ok(line) => line,
            Err(TryRecvError::Empty) => continue,
            Err(TryRecvError::Disconnected) => break, // whoever started it has gone
        };
        let asked = serde_json::from_str(&line).map_err(|error| error.to_string())?;
        does(&mut canvas, &asked).ok_or("a line that cannot be read")?;
        canvas.wait(Duration::ZERO, &mut |event| events.push(written(&event)));
        answer(json!(std::mem::take(&mut events)))?;
    }
    canvas.close();
    Ok(true)
}
