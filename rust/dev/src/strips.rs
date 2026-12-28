//! What a player's host makes of the check strips of a browser that sends only what changed: message by message, on a host whose engine reads a picture when the test
//! says so. Follows the second half of `tests/test_check_strip.py`; the first half, about `check_strip` itself, is the run "strips" of `engine_runs.jsonl.gz`.

use std::path::Path;
use std::sync::Arc;

use engine::png_files;
use frames::parts::checksum;
use picture::{Area, Pixels};
use types::{Json, Object};

use crate::plugins::books::protocol::AllSilent;
use crate::process::Stepped;

type Tried = Result<(), Box<dyn std::error::Error>>;
type Found<T> = Result<T, Box<dyn std::error::Error>>;

fn picture(name: &str) -> Found<Pixels> {
    let path = Path::new(env!("CARGO_MANIFEST_DIR")).join("../books/pictures").join(name);
    Ok(png_files::decoded(&std::fs::read(path)?).ok_or("this is no picture")?)
}

fn doubled(pixels: &Pixels) -> Pixels {
    let of = pixels.view();
    Pixels::by_rows(2 * pixels.height(), 2 * pixels.width(), |row, into| into.iter_mut().enumerate().for_each(|(n, to)| *to = of.pixel(row / 2, n / 2).unwrap_or_default()))
}

/// As the sender halves an exact double.
fn halved(pixels: &Pixels) -> Pixels {
    let of = pixels.view();
    Pixels::by_rows(pixels.height() / 2, pixels.width() / 2, |row, into| into.iter_mut().enumerate().for_each(|(n, to)| *to = of.pixel(2 * row, 2 * n).unwrap_or_default()))
}

/// The interface at normal size in a window as large as the doubled one: the same picture at the middle of its lower edge.
fn at_normal_size(small: &Pixels) -> Pixels {
    let (of, top, left) = (small.view(), small.height(), small.width() / 2);
    Pixels::by_rows(2 * small.height(), 2 * small.width(), |row, into| {
        for (to, from) in into.iter_mut().skip(left).zip(of.row(row.wrapping_sub(top))) {
            *to = *from;
        }
    })
}

fn strip_of(full: &Pixels) -> Pixels {
    full.view().cut(Area { top: full.height() - 128, left: (full.width() - 1584) / 2, height: 128, width: 1584 }).copied()
}

/// The same with one pixel of the last row but one changed, one of those that halving takes.
fn damaged(mut strip: Pixels) -> Pixels {
    strip.row_mut(126).iter_mut().skip(700).take(1).for_each(|pixel| *pixel = pixel.map(|value| !value));
    strip
}

/// A host, and a sender that does what it is asked.
struct Page {
    stepped: Stepped,
    folder: std::path::PathBuf,
    now: f64,
    number: i64,
    held: Option<Pixels>,
    /// The last `W`.
    asked: Json,
}

impl Drop for Page {
    fn drop(&mut self) {
        self.stepped.stop();
        _ = std::fs::remove_dir_all(&self.folder);
    }
}

impl Page {
    fn new(name: &str) -> Found<Self> {
        let folder = std::env::temp_dir().join(format!("leafpeek-strips-{}-{name}", std::process::id()));
        let words = ["--less".to_owned(), folder.display().to_string()];
        let mut page = Self { stepped: Stepped::new(&words, Arc::new(AllSilent::default()))?, folder, now: 100.0, number: 0, held: None, asked: Json::Null };
        page.look()?;
        Ok(page)
    }

    /// What it answers with, as each message's kind and content.
    fn written(&self) -> Found<Vec<(char, Json)>> {
        let out = self.stepped.out();
        let (mut rest, mut found) = (out.as_slice(), Vec::new());
        while let Some((kind, content)) = host::process::read_message(&mut rest).map_err(|over| format!("{over:?}"))? {
            found.push((char::from(kind), Json::parse_bytes(&content)?));
        }
        Ok(found)
    }

    /// Whether it asks for something new now.
    fn look(&mut self) -> Found<bool> {
        self.stepped.process.ask()?;
        let found = self.written()?;
        if let Some((kind, wanted)) = found.into_iter().next() {
            assert_eq!(kind, 'W');
            self.asked = wanted;
            return Ok(true);
        }
        Ok(false)
    }

    /// Half a second later a message. The problem that it is refused for, or None.
    fn say(&mut self, kind: u8, head: Object, rest: &[&[u8]]) -> Found<Option<String>> {
        self.now += 0.5;
        self.stepped.set_time(self.now);
        let head = Json::from(head).written().into_bytes();
        let content = [&(head.len() as u32).to_be_bytes()[..], &head, &rest.concat()].concat();
        self.stepped.process.handle(kind, &content).map_err(|over| format!("{over:?}"))?;
        Ok(match self.written()?.as_slice() {
            [] => None,
            [('E', told)] => {
                assert_eq!(told.get("about").and_then(Json::text), Some(char::from(kind).to_string().as_str()));
                Some(told.get("problem").and_then(Json::text).ok_or("no problem")?.to_owned())
            }
            other => return Err(format!("{other:?}").into()),
        })
    }

    fn read(&mut self) -> Found<()> {
        self.stepped.read();
        self.look()?;
        Ok(())
    }

    /// A full-size picture, not read yet.
    fn hand_over(&mut self, full: &Pixels, again: bool) -> Tried {
        self.number += i64::from(!again);
        let refused = self.say(b'P', Object::new().with("picture", self.number), &[&png_files::encoded(full)?])?;
        self.held = None;
        assert_eq!(refused, None);
        Ok(())
    }

    fn show(&mut self, full: &Pixels) -> Tried {
        self.hand_over(full, false)?;
        self.read()
    }

    /// A whole of a halved picture (at normal size, of the picture as it is), with these bytes as its strip.
    fn whole(&mut self, small: Pixels, start: Json, strip: &[u8]) -> Found<Option<String>> {
        self.number += 1;
        let before = self.held.take().filter(|held| held.height() == small.height());
        let sent = before.as_ref().map(|before| {
            let (new, old) = (small.view(), before.view());
            Pixels::by_rows(small.height(), small.width(), |row, into| {
                for ((to, new), old) in into.iter_mut().zip(new.row(row)).zip(old.row(row)) {
                    *to = [new[0].wrapping_sub(old[0]), new[1].wrapping_sub(old[1]), new[2].wrapping_sub(old[2])];
                }
            })
        });
        let on = before.as_ref().map(|before| i64::from(checksum(before)));
        let head = Object::new()
            .with("picture", self.number)
            .with("on", on)
            .with("exact", !start.is_null())
            .with("start", start)
            .with("places", Json::Null)
            .with("strip", strip.len() as i64);
        let png = png_files::encoded(sent.as_ref().unwrap_or(&small))?;
        self.held = Some(small);
        self.say(b'H', head, &[&png, strip])
    }

    /// A whole of this doubled picture right after a full-size one, with these bytes as its strip.
    fn with_strip(&mut self, full: &Pixels, strip: &[u8]) -> Found<Option<String>> {
        self.whole(halved(full), vec![Json::from(0), Json::from(0)].into(), strip)
    }

    /// The same with its own strip.
    fn sent(&mut self, full: &Pixels) -> Found<Option<String>> {
        self.with_strip(full, &png_files::encoded(&strip_of(full))?)
    }

    /// The size of the interface that it goes by, and what kind of picture it wishes for.
    fn wanted(&self) -> (Option<i64>, Option<&str>) {
        (self.asked.get("scale").and_then(Json::whole), self.asked.get("wish").and_then(|wish| wish.get("for")).and_then(Json::text))
    }

    /// How often it warned that it takes only full-size pictures from then on, and of nothing else.
    fn warnings(&self) -> usize {
        let printed = crate::plugins::locked(&self.stepped.printed);
        assert!(printed.iter().all(|line| line.contains("only full-size pictures")), "{printed:?}");
        printed.len()
    }

    /// Whether the EXP was read in the newest picture.
    fn has_exp(&self) -> bool {
        self.stepped.shown().values.get("exp").is_some_and(|exp| exp.visible && exp.read_at == self.now)
    }
}

/// The game doubled, and at normal size in the same window.
fn both() -> Found<(Pixels, Pixels)> {
    let small = picture("story-panels-003-own-mac.png")?;
    Ok((doubled(&small), at_normal_size(&small)))
}

#[test]
fn a_right_strip_and_one_that_decides_nothing_are_taken_with_their_whole() -> Tried {
    let (game, _) = both()?;
    let mut page = Page::new("right")?;
    page.show(&game)?;
    assert_eq!(page.wanted().0, Some(2));
    for _ in 0..2 {
        // A first whole, and one that builds on it
        assert_eq!(page.sent(&game)?, None);
        page.read()?;
        assert!(page.has_exp());
    }
    assert_eq!(page.wanted(), (Some(2), None));
    assert_eq!(page.sent(&doubled(&picture("story-panels-007-own-mac.png")?))?, None);
    page.read()?;
    assert_eq!((page.wanted().0, page.warnings()), (Some(2), 0));
    Ok(())
}

#[test]
fn a_wrong_strip_ends_the_halving_for_good() -> Tried {
    let (game, _) = both()?;
    let mut page = Page::new("wrong")?;
    page.show(&game)?;
    let told = page.with_strip(&game, &png_files::encoded(&damaged(strip_of(&game)))?)?;
    assert!(told.is_some_and(|told| told.contains("check strip shows other pixels")));
    page.stepped.read();
    assert!(!page.has_exp(), "a picture that is known to be wrong was read");
    page.look()?;
    assert_eq!((page.wanted(), page.asked.get("bar"), page.asked.get("places").map(Json::written)), ((None, Some("P")), Some(&Json::Null), Some("[]".to_owned())));
    page.show(&game)?;
    assert!(page.has_exp());
    assert_eq!(page.wanted(), (None, None));
    assert!(page.sent(&game)?.is_some_and(|told| told.contains("full-size picture")));
    assert_eq!(page.warnings(), 1);
    Ok(())
}

#[test]
fn a_strip_that_cannot_be_read_says_nothing_of_the_halving() -> Tried {
    let (game, _) = both()?;
    let good = png_files::encoded(&strip_of(&game))?;
    let mut broken = good.clone();
    broken.iter_mut().skip(200).take(1).for_each(|byte| *byte = !*byte);
    let short = png_files::encoded(&strip_of(&game).view().cut(Area { top: 1, left: 0, height: 127, width: 1584 }).copied())?;
    for strip in [b"GIF89a".to_vec(), broken, short, [good.as_slice(), b"x"].concat()] {
        let mut page = Page::new("unread")?;
        page.show(&game)?;
        assert!(page.with_strip(&game, &strip)?.is_some_and(|told| told.contains("check strip cannot be used")));
        page.look()?;
        assert_eq!((page.wanted(), page.warnings()), ((Some(2), Some("first")), 0));
    }
    Ok(())
}

/// The engine never saw it, so its number says nothing yet.
#[test]
fn a_picture_whose_strip_was_refused_is_new_when_it_is_sent_again() -> Tried {
    let (game, normal) = both()?;
    let strip = |of: &Pixels| png_files::encoded(&strip_of(of));
    for (what, full, strip) in [("read", &game, b"GIF89a".to_vec()), ("other", &game, png_files::encoded(&damaged(strip_of(&game)))?), ("normal", &normal, strip(&normal)?)] {
        let mut page = Page::new("again")?;
        page.show(&game)?;
        assert!(page.with_strip(full, &strip)?.is_some(), "{what}");
        for new in [true, false] {
            page.hand_over(full, true)?;
            page.read()?;
            let shown = page.stepped.shown();
            assert_eq!((shown.picture_time, shown.new_picture_time == Some(page.now)), (Some(page.now), new), "{what}");
        }
    }
    Ok(())
}

/// The player changes the interface's size in a window that keeps its own.
#[test]
fn an_interface_that_goes_to_normal_size_and_back_goes_on_being_sent_less() -> Tried {
    let (game, normal) = both()?;
    let mut page = Page::new("back")?;
    page.show(&game)?;
    for _ in 0..2 {
        assert!(page.sent(&normal)?.is_some_and(|told| told.contains("normal size")));
        page.look()?;
        assert_eq!(page.wanted(), (None, Some("P")));
        page.show(&normal)?;
        assert_eq!(page.wanted(), (Some(1), None));
        assert_eq!(page.whole(normal.clone(), Json::Null, b"")?, None);
        page.read()?;
        assert!(page.has_exp());
        // Doubled again: no strip is sent at normal size, so the status bar that stays away tells it
        let mut wholes = 0;
        while page.wanted().1 != Some("P") {
            wholes += 1;
            assert!(wholes < 13, "no full-size picture is wished");
            assert_eq!(page.whole(game.clone(), Json::Null, b"")?, None);
            page.read()?;
            assert!(!page.has_exp());
        }
        page.show(&game)?;
        assert_eq!(page.wanted().0, Some(2));
        assert_eq!(page.sent(&game)?, None);
        page.read()?;
        assert!(page.has_exp());
    }
    assert_eq!(page.warnings(), 0);
    Ok(())
}

#[test]
fn strips_and_full_size_pictures_that_never_go_together_end_the_halving() -> Tried {
    let (game, normal) = both()?;
    let nothing = doubled(&picture("story-panels-007-own-mac.png")?);
    // What comes between the two strips, and whether the halving goes on
    for (between, goes_on) in [(None, false), (Some(&nothing), false), (Some(&game), true)] {
        let mut page = Page::new("never")?;
        page.show(&game)?;
        for again in [false, true] {
            assert!(page.sent(&normal)?.is_some());
            page.look()?;
            assert_eq!(page.wanted(), (None, Some("P")));
            page.show(&game)?;
            assert_eq!(page.wanted().0, if again && !goes_on { None } else { Some(2) }, "after {again}, going on {goes_on}");
            if let (Some(full), false) = (between, again) {
                assert_eq!(page.sent(full)?, None);
                page.read()?;
                page.show(&game)?;
            }
        }
        if !goes_on {
            assert_eq!(page.wanted(), (None, None));
        }
        assert_eq!(page.warnings(), usize::from(!goes_on));
    }
    Ok(())
}

#[test]
fn other_pixels_end_the_halving_also_when_the_interface_is_at_normal_size() -> Tried {
    let (game, normal) = both()?;
    let mut page = Page::new("other")?;
    page.show(&game)?;
    assert!(page.with_strip(&normal, &png_files::encoded(&damaged(strip_of(&normal)))?)?.is_some_and(|told| told.contains("other pixels")));
    page.show(&normal)?;
    assert_eq!(page.wanted().0, None);
    Ok(())
}

#[test]
fn a_picture_that_waited_since_before_the_change_does_not_bring_the_old_size_back() -> Tried {
    let (game, normal) = both()?;
    let mut page = Page::new("waited")?;
    page.show(&game)?;
    page.hand_over(&game, false)?;
    assert!(page.sent(&normal)?.is_some());
    page.look()?;
    page.stepped.read();
    assert!(!page.look()? && page.wanted().0.is_none());
    page.show(&normal)?;
    assert_eq!((page.wanted().0, page.warnings()), (Some(1), 0));
    Ok(())
}
