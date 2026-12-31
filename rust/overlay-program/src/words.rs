//! The words behind `leafpeek-overlay`: five options, and no command.

use link::page_link::{NOT_A_PAGE, PORT, page_address};

/// What the program is asked to do.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Asked {
    /// To print this and end.
    Print(String),
    /// To draw what this page reads.
    Draw {
        /// As a browser writes it in `Origin`: scheme, name and port alone.
        page: String,
        join: bool,
        port: u16,
    },
}

const USAGE: &str = "usage: leafpeek-overlay [--page ADDRESS] [--join] [--port PORT] [--version] [--help]";

/// The help. `site`: the page that this copy was built for.
fn help(site: Option<&str>) -> String {
    let page = site.map_or_else(|| "needed, since this copy was built for no page".to_owned(), |site| format!("without it: {site}"));
    format!(
        "{USAGE}

Draws on top of the game what a page in your browser on this computer reads.
It takes no pictures, reads nothing of the game but where its window is, and
speaks with this computer's browser alone.

options:
  --page ADDRESS  the page to draw for, such as https://example.org
                  ({page})
  --join          join the page anew, as in another browser or when it does not
                  know this overlay any more
  --port PORT     another port than {PORT}, where a page looks for the overlay
                  (for tests)
  --version       show the version and end
  -h, --help      show this help and end
"
    )
}

/// What the words ask for. `site`: the page that this copy was built for, if any. The error is what to print; the exit code is 2 then.
pub fn read(words: &[String], site: Option<&str>) -> Result<Asked, String> {
    let wrong = |why: &str| format!("{USAGE}\nleafpeek-overlay: error: {why}\n");
    let (mut page, mut join, mut port) = (None, false, PORT);
    let mut words = words.iter();
    while let Some(word) = words.next() {
        let (name, own) = word.split_once('=').map_or((word.as_str(), None), |(name, value)| (name, Some(value)));
        let mut value = || own.or_else(|| words.next().map(String::as_str)).ok_or_else(|| wrong(&format!("{name} needs a value behind it")));
        match name {
            "--page" => page = Some(value()?),
            "--port" => {
                let given = value()?;
                port = given.parse().map_err(|_| wrong(&format!("a port is a number from 0 to {}, not {}", u16::MAX, python::json::repr_text(given))))?;
            }
            "--join" if own.is_none() => join = true,
            "--version" if own.is_none() => return Ok(Asked::Print(format!("leafpeek-overlay {}\n", env!("CARGO_PKG_VERSION")))),
            "-h" | "--help" if own.is_none() => return Ok(Asked::Print(help(site))),
            // It is not repeated: somebody may have pasted an address with a code in it
            _ => return Err(wrong("one of the words is not known")),
        }
    }
    let page = match (page, site) {
        (Some(page), _) => page_address(page).ok_or_else(|| format!("{NOT_A_PAGE}\n"))?,
        (None, Some(site)) => page_address(site).ok_or_else(|| wrong("this copy was built for an address that is no page's, so it needs --page and the page's address"))?,
        (None, None) => return Err(wrong("this copy was built for no page, so it needs --page and the page's address, for example --page https://example.org")),
    };
    Ok(Asked::Draw { page, join, port })
}

#[cfg(test)]
#[allow(clippy::unwrap_used)]
mod tests {
    use super::*;

    const SITE: Option<&str> = Some("https://play.example/");

    fn given(words: &[&str], site: Option<&str>) -> Result<Asked, String> {
        read(&words.iter().map(|word| (*word).to_owned()).collect::<Vec<_>>(), site)
    }

    fn draws(page: &str, join: bool, port: u16) -> Result<Asked, String> {
        Ok(Asked::Draw { page: page.to_owned(), join, port })
    }

    #[test]
    fn without_a_word_it_draws_for_the_page_that_it_was_built_for() {
        assert_eq!(given(&[], SITE), draws("https://play.example", false, 8773));
        assert_eq!(given(&["--join"], SITE), draws("https://play.example", true, 8773));
    }

    #[test]
    fn built_for_no_page_it_says_that_page_is_needed() {
        for words in [&[][..], &["--join"], &["--port", "0"]] {
            assert!(given(words, None).unwrap_err().contains("it needs --page"), "{words:?}");
        }
        assert!(given(&[], Some("play.example")).unwrap_err().contains("it needs --page"), "it was built for something else");
    }

    #[test]
    fn a_page_that_is_named_goes_before_the_one_that_it_was_built_for() {
        for site in [None, SITE] {
            assert_eq!(given(&["--page", "http://localhost:3000/a?b#c"], site), draws("http://localhost:3000", false, 8773));
            assert_eq!(given(&["--page=https://Example.org", "--port=0", "--join"], site), draws("https://example.org", true, 0));
            assert_eq!(given(&["--port", "65535", "--page", "https://example.org"], site), draws("https://example.org", false, 65535));
        }
    }

    #[test]
    fn what_is_no_page_is_refused_and_not_repeated() {
        for page in ["", "example.org", "http://example.org", "ftp://example.org", "https://", "https://user:word@example.org", "https://exa mple.org", "file:///etc/hosts"] {
            assert_eq!(given(&["--page", page], SITE), Err(format!("{NOT_A_PAGE}\n")), "{page:?}");
        }
        assert!(!given(&["https://example.org/#/overlay/secret"], SITE).unwrap_err().contains("secret"));
    }

    #[test]
    fn wrong_words_are_refused() {
        for words in [&["--fly"][..], &["run"], &["overlay"], &["--page"], &["--port"], &["--join=1"], &["--port", "-1"], &["--port", "65536"], &["--port", "many"], &["--port="]] {
            let why = given(words, SITE).unwrap_err();
            assert!(why.starts_with(USAGE) && why.contains("\nleafpeek-overlay: error: ") && why.ends_with('\n'), "{words:?}: {why}");
        }
    }

    #[test]
    fn the_version_and_the_help_are_printed() {
        assert_eq!(given(&["--version"], None), Ok(Asked::Print(format!("leafpeek-overlay {}\n", env!("CARGO_PKG_VERSION")))));
        for word in ["-h", "--help"] {
            let Ok(Asked::Print(help)) = given(&[word], SITE) else { unreachable!() };
            assert!(["--page", "--join", "--port", "--version", "--help", "https://play.example/"].iter().all(|part| help.contains(part)), "{help}");
        }
    }
}
