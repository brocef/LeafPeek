//! `leafpeek browser-app`: LeafPeek with its plugins, reading the game from `leafpeek browser-share`, shown on a page. Follows
//! `leafpeek/tools/browser_app.py`.
//!
//! It draws no overlay, and can be stopped and started again as often as needed while the game stays shared. Everything that it writes goes to
//! `<data folder>/browser-app`, so the records of `leafpeek run` are never written from a browser's pictures. What `leafpeek run` learned is only read.

use std::sync::Arc;

use server::quiet_server::{QuietServer, network_address};
use server::web_page::{WebPage, address, started};

use crate::around::{Around, Done, Ended};
use crate::controls::Controls;
use crate::ending::Ending;
use crate::making::{self, LogOpen, Running, Wants};
use crate::shared_input::SharedInput;
use crate::web_app;

/// Seconds between two steps of the loop, which looks whether it was asked to stop and does what the page asked.
const STEP: f64 = 0.5;

pub fn run(share: &str, around: &Around, server: QuietServer) -> Done {
    let (page, port, peers) = (address(server.port()), server.port(), server.peers().to_vec());
    let logs = making::logs(around);
    let folder = around.data_folder(true)?;
    let wants = Wants {
        plugins: vec![around.leafpeek.join("plugins")],
        settings: None, // its own, as a server's player would have
        input: Arc::new(SharedInput::new(share, around.clock.clone(), around.out.clone())),
        browser: true,
        local: false,
        showing: false,
        usual_rate: None,
        font_set: None,
        learned: Some(folder.join("items")),
        icons: Some(making::icons(around, &logs, folder.join("item-icons"))), // the same for everyone, so `leafpeek run` uses them too
        folder: folder.join("browser-app"),
        development: None,
        served: None,
    };
    let ending = Ending::new(around, || false); // before the rest, so that it is over last
    let (host, _, _held) = making::host(around, &logs, wants)?;
    let controls = Controls::new("leafpeek browser-app", page, &host, None, &logs, around);
    around.hear_stops(); // before the plugins start: every way of being asked to stop lets them save
    host.start().map_err(Ended)?;
    let _log = LogOpen(host.clone());
    let running = Running { around, host: host.clone(), controls: controls.clone(), ending: &ending };
    let site = WebPage { host, controls: Some(controls.clone()), app: web_app::app(around.variable("LEAFPEEK_DEVELOPMENT") == "1") };
    let serving = server.start(Arc::new(site)).map_err(|error| Ended(files::reason(&error)))?;
    started(port, &peers, if peers.is_empty() { None } else { network_address() }).iter().for_each(|line| around.out.line(line));
    around.out.line(format!("Reading the game from leafpeek browser-share at {share}. Ctrl+C stops; start it again at any time."));
    let done = making::to_its_end(&logs, || {
        while !(around.is_asked() || controls.stopping()) {
            (around.pause)(STEP);
            controls.step();
        }
        Ok(())
    });
    drop(running);
    serving.stop();
    done.map(|()| 0)
}
