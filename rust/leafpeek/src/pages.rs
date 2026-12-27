//! The commands that show a page or listen for one: what they refuse before anything starts. Follows the functions `_run` of `run`, `overlay`,
//! `browser-share` and `browser-app` in `leafpeek/tools/`.

use std::net::Ipv4Addr;

use server::page_link::{NOT_A_PAGE, page_address};
use server::quiet_server::{QuietServer, network_list};

use crate::arguments::Given;
use crate::around::{Around, Done, Ended};
use crate::ports;
use crate::words::{CHECK_PORT, LINK_PORT, PAGE_PORT, SHARE_PORT};

const NOT_YET: &str = "this version of LeafPeek cannot do this yet";

fn port(given: &Given, what: &str, default: u16) -> Result<u16, Ended> {
    ports::checked(given.whole("port").unwrap_or(default.into()), what, default).map_err(Ended)
}

/// A server that has its port and answers nothing yet.
fn listen(given: &Given, around: &Around, what: &str, default: u16, peers: Vec<Ipv4Addr>) -> Result<QuietServer, Ended> {
    let port = port(given, what, default)?;
    QuietServer::bound(&*around.ports, port, peers).map_err(|error| Ended(ports::in_use(port, what, &error)))
}

/// The computers that `--network` lets in; none without it.
fn peers(given: &Given, what: &str, share: Option<&str>) -> Result<Vec<Ipv4Addr>, Ended> {
    let Some(named) = given.texts("network") else { return Ok(Vec::new()) };
    let named: Vec<String> = named.into_iter().map(str::to_owned).collect();
    network_list(&named, what, share).map_err(Ended)
}

pub fn run(given: &Given, around: &Around) -> Done {
    let server = listen(given, around, "LeafPeek cannot show its page", PAGE_PORT, Vec::new())?; // first: a port in use stops LeafPeek before any plugin starts
    crate::run::run(given, around, server)
}

pub fn overlay(given: &Given, _around: &Around) -> Done {
    if let Some(page) = given.text("page") {
        page_address(page).ok_or(Ended(NOT_A_PAGE.to_owned()))?;
        port(given, "leafpeek overlay cannot listen for the page", LINK_PORT)?;
    } else if given.is("join") {
        return Err(Ended("leafpeek overlay: --join needs --page and the page's address.".to_owned()));
    }
    Err(Ended(NOT_YET.to_owned()))
}

pub fn browser_share(given: &Given, around: &Around) -> Done {
    let what = "browser-share cannot show its page";
    port(given, what, SHARE_PORT)?; // refused before the addresses are looked at
    let peers = peers(given, "browser-share cannot start", None)?;
    crate::share::run(around, listen(given, around, what, SHARE_PORT, peers)?)
}

pub fn browser_app(given: &Given, around: &Around) -> Done {
    let (what, share) = ("browser-app cannot show the plugins' page", given.text("share").unwrap_or_default());
    port(given, what, PAGE_PORT)?;
    let peers = peers(given, "browser-app cannot start", Some(share))?;
    crate::browser_app::run(share, around, listen(given, around, what, PAGE_PORT, peers)?)
}

pub fn browser_check(given: &Given, around: &Around) -> Done {
    let seconds = given.whole("seconds").unwrap_or(1).clamp(1, u32::MAX.into()) as u32;
    if given.is("shared") {
        return crate::browser_check::of_share(given.text("share").unwrap_or_default(), seconds, around); // it opens no port
    }
    crate::browser_check::with_page(seconds, around, listen(given, around, "browser-check cannot show its page", CHECK_PORT, Vec::new())?)
}
