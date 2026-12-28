//! Asking a web site over https, for the items' icons (docs/design.md, section 2, "The one exception: item icons"). Rust has no https of its own, so each
//! system's own is used. The limits are those of `leafpeek/host/item_icons.py`.

/// The one site that is asked. No other without the owner's decision.
pub const SITE: &str = "https://osmsdataexplorer.com/";
/// Seconds without anything arriving before a download is given up.
pub const ANSWER: f64 = 5.0;
/// Seconds a whole download may take, from looking up the site's name to the last byte.
pub const WHOLE: f64 = 10.0;
/// Bytes that a file may have; the largest icon of 2026-12-22 has 3,646.
pub const MOST: usize = 64 * 1024;
/// What every request says: nothing of the player, and no version.
pub const HEADERS: [(&str, &str); 2] = [("User-Agent", "LeafPeek"), ("Accept", "image/png")];

/// What a site answered.
#[derive(Debug, Clone, PartialEq, Eq, Default)]
pub struct Answer {
    pub status: u16,
    /// The size that the answer says it has.
    pub length: Option<u64>,
    /// The first `MOST` + 1 bytes at most. Empty for any status but 200.
    pub data: Vec<u8>,
}

/// Asks a web site over https. Whoever writes one keeps to this:
///
/// - It asks nothing but `SITE`.
/// - It sends `GET` with `HEADERS` and nothing else that tells of the player or of LeafPeek: no cookies, no language, no other name of the program.
/// - It checks the site's certificate and its name, and uses the system's proxy.
/// - It follows no redirect: the answer is then the redirect's own.
/// - It reads no more than `MOST` + 1 bytes, and none when the answer says that it has more than `MOST`.
/// - It refuses a 200 with a `Content-Encoding` other than `identity` at its head, and hands on nothing of its body: "the answer is packed, which was not
///   asked for". Unpacked, a small answer can fill the memory. Any other status is told as it is, so that a packed 404 still means "no such icon".
/// - It takes one answer to a request. Where the system hands on each part of `multipart/x-mixed-replace` as an answer of its own, the second is refused
///   ("more than one answer came"), so that `MOST` holds for all of them together.
/// - It gives up after `ANSWER` seconds in which nothing arrives, and `WHOLE` seconds in all.
/// - Nothing of the answer is kept by the system.
/// - The error is in LeafPeek's own words or the name of an error's kind, and holds nothing that the site or a proxy sent: "no answer in time" for one that
///   took too long, "the site's certificate is not accepted: ..." with the system's own words.
pub trait Web: Send + Sync {
    fn get(&self, address: &str) -> Result<Answer, String>;
}
