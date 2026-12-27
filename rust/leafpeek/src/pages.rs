//! The commands that show a page or listen for one: what they refuse before anything starts. Follows the functions `_run` of `run`, `overlay`,
//! `browser-share` and `browser-app` in `leafpeek/tools/`.

use std::net::Ipv4Addr;

use server::page_link::{NOT_A_PAGE, page_address};
use server::quiet_server::network_list;

use crate::arguments::Given;
use crate::around::{Around, Done, Ended};
use crate::ports;
use crate::words::{LINK_PORT, PAGE_PORT, SHARE_PORT};

const NOT_YET: &str = "this version of LeafPeek cannot do this yet";

fn port(given: &Given, what: &str, default: u16) -> Result<u16, Ended> {
    ports::checked(given.whole("port").unwrap_or(default.into()), what, default).map_err(Ended)
}

/// The computers that `--network` lets in; none without it.
fn peers(given: &Given, what: &str, share: Option<&str>) -> Result<Vec<Ipv4Addr>, Ended> {
    let Some(named) = given.texts("network") else { return Ok(Vec::new()) };
    let named: Vec<String> = named.into_iter().map(str::to_owned).collect();
    network_list(&named, what, share).map_err(Ended)
}

pub fn run(given: &Given, _around: &Around) -> Done {
    port(given, "LeafPeek cannot show its page", PAGE_PORT)?;
    Err(Ended(NOT_YET.to_owned()))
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

pub fn browser_share(given: &Given, _around: &Around) -> Done {
    port(given, "browser-share cannot show its page", SHARE_PORT)?;
    peers(given, "browser-share cannot start", None)?;
    Err(Ended(NOT_YET.to_owned()))
}

pub fn browser_app(given: &Given, _around: &Around) -> Done {
    port(given, "browser-app cannot show the plugins' page", PAGE_PORT)?;
    peers(given, "browser-app cannot start", Some(given.text("share").unwrap_or_default()))?;
    Err(Ended(NOT_YET.to_owned()))
}
