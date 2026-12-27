//! `leafpeek run`: reads the running game, runs the plugins, and shows them on a web page on this computer; with `--overlay`, also on top of the game.
//! Follows `leafpeek/tools/run.py`.

use std::sync::Arc;

use engine::inputs::LocalCapture;
use host::core::Host;
use host::joining::CoreLogs;
use server::quiet_server::{QuietServer, network_address};
use server::web_page::{WebPage, address, started};
use telling::logs::{Level, Record};
use types::Json;

use crate::arguments::Given;
use crate::around::{Around, Done, Ended};
use crate::controls::Controls;
use crate::making::{self, Running, Wants};
use crate::web_app;

/// Seconds between two steps of the loop, the overlay's own pace.
const STEP: f64 = 0.1;

/// Whether development mode is asked for. Another value than 1 is told in the log.
fn development(around: &Around, logs: &CoreLogs) -> bool {
    let value = around.variable("LEAFPEEK_DEVELOPMENT");
    if !matches!(value.as_str(), "" | "1") {
        let quoted = python::json::repr_text(&value);
        logs.write(&Record::new(Level::Warning, "tools.run", format!("LEAFPEEK_DEVELOPMENT is {quoted}; only 1 turns development mode on")));
    }
    value == "1"
}

/// What the console says of the plugins at the start: those that run, and those that are off.
fn plugins(host: &Host) -> String {
    let view = host.view();
    let all = view.get("plugins").and_then(Json::list).unwrap_or_default();
    let titles = |wanted: bool| {
        let some = all.iter().filter(|plugin| plugin.get("on").and_then(Json::truth) == Some(wanted));
        some.filter_map(|plugin| plugin.get("title").and_then(Json::text)).collect::<Vec<_>>().join(", ")
    };
    let (on, off) = (titles(true), titles(false));
    let off = if off.is_empty() { String::new() } else { format!(" Turned off: {off}.") };
    format!("Running with {}.{off}", if on.is_empty() { "no plugin" } else { &on })
}

pub fn run(given: &Given, around: &Around, server: QuietServer) -> Done {
    if given.is("overlay") {
        return Err(Ended("this version of LeafPeek cannot draw on top of the game yet".to_owned()));
    }
    if given.is("record") {
        return Err(Ended("this version of LeafPeek cannot read or write recordings yet".to_owned()));
    }
    let (page, port) = (address(server.port()), server.port());
    let logs = making::logs(around);
    let folder = around.data_folder(true)?;
    let platform = (around.platform)().map_err(Ended)?;
    let wants = Wants {
        settings: Some(around.leafpeek.join("settings")),
        input: Arc::new(LocalCapture::new(platform, None, around.clock.clone())),
        browser: false,
        local: true,
        font_set: given.text("font_set").map(str::to_owned),
        learned: None,
        icons: folder.join("item-icons"),
        folder,
    };
    let development = development(around, &logs);
    let host = making::host(around, &logs, wants)?;
    let controls = Controls::new("leafpeek run", page, &host, &logs, around);
    host.start().map_err(Ended)?;
    around.out.line(format!("{} Ctrl+C, or Shut down on the page's Controls, stops it.", plugins(&host)));
    let running = Running { around, host: host.clone(), controls: controls.clone() };
    let peers = server.peers().to_vec();
    let site = WebPage { host, controls: Some(controls.clone()), app: web_app::app(development) };
    let serving = server.start(Arc::new(site)).map_err(|error| Ended(files::reason(&error)))?;
    started(port, &peers, if peers.is_empty() { None } else { network_address() }).iter().for_each(|line| around.out.line(line));
    around.hear_stops();
    loop {
        controls.step();
        if around.is_asked() || controls.stopping() {
            break;
        }
        (around.pause)(STEP);
    }
    drop(running);
    serving.stop();
    Ok(0)
}
