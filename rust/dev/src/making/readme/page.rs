//! Pictures of LeafPeek's web page, made by a browser without a window.

use std::path::Path;
use std::process::{Command, Stdio};

use picture::{Area, Pixels};

use super::FINE;
use super::scenes::Box;
use super::shown::Shown;
use crate::making::repository::Repository;

pub struct Page {
    pub route: &'static str,
    /// The browser's window, in the page's pixels.
    pub size: (usize, usize),
    /// What the player searched in the Market Analyzer.
    pub item: &'static str,
    /// What the picture keeps of the page, in the page's pixels.
    pub part: Option<Box>,
}

/// Starts the browser that `tools/browser.mjs` finds, waits until it has made its picture, and ends it after a minute. The page's own clock runs ahead (`--virtual-time-budget`):
/// it has drawn everything long before.
const SCRIPT: &str = "
const [tool, profile, address, file, size, fine] = process.argv.slice(1);
const { program, start } = await import(tool);
const chromium = program();
if (chromium === null) { console.error('There is no Chromium, Chrome or Edge on this computer. LEAFPEEK_CHROMIUM can name one.'); process.exit(1); }
const more = [`--screenshot=${file}`, `--window-size=${size}`, `--force-device-scale-factor=${fine}`, '--hide-scrollbars', '--virtual-time-budget=5000'];
const browser = start(chromium, profile, address, { more });
const limit = setTimeout(() => browser.kill('SIGKILL'), 60000);
await browser.ended;
clearTimeout(limit);
";

impl Page {
    pub fn picture(&self, shown: &mut Shown, repository: &Repository, folder: &Path) -> Result<Pixels, String> {
        shown.search(self.item)?;
        let address = format!("{}/#/{}", shown.address(repository)?, self.route);
        let (file, profile) = (folder.join("page.png"), folder.join("profile"));
        _ = std::fs::remove_file(&file); // of the picture before
        _ = std::fs::remove_dir_all(&profile);
        let tool = repository.top().join("tools/browser.mjs");
        let tool = format!("file://{}{}", if cfg!(windows) { "/" } else { "" }, tool.display().to_string().replace('\\', "/").replace(' ', "%20"));
        let mut node = Command::new("node");
        node.args(["--input-type=module", "-e", SCRIPT, "--", &tool]).arg(&profile).arg(&address).arg(&file);
        node.args([format!("{},{}", self.size.0, self.size.1), FINE.to_string()]).env("TZ", "UTC").stdin(Stdio::null());
        let ended = node.status().map_err(|error| format!("Node cannot be started, which starts the browser: {error}"))?;
        if !ended.success() {
            return Err("The browser was not started.".to_owned());
        }
        let made = std::fs::read(&file).map_err(|_| format!("The browser made no picture of {}.", self.route))?;
        let made = engine::png_files::decoded(&made).ok_or("the browser's picture cannot be read")?;
        let (left, top, right, bottom) = self.part.unwrap_or((0, 0, self.size.0, self.size.1));
        Ok(made.view().cut(Area { top: top * FINE, left: left * FINE, height: (bottom - top) * FINE, width: (right - left) * FINE }).copied())
    }
}
