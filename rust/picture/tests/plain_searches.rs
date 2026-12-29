//! The searches for texts and for small pictures against plain copies of them, which look at one place after the other. Follows `tests/test_glyphs.py` and
//! `tests/test_find.py`, whose cases are drawn by chance in the same way.

use std::collections::HashSet;

use leafpeek_picture::{Finder, Font, FontFile, Glyph, LetterSet, Mask, Pixels, Place, SPACE, View};

type Tried = Result<(), Box<dyn std::error::Error>>;

/// Numbers by chance, the same in each run (xorshift).
struct Chance(u64);

impl Chance {
    fn below(&mut self, most: usize) -> usize {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        ((self.0 >> 20) % most.max(1) as u64) as usize
    }
}

fn mask(rows: &[&str]) -> Mask {
    Mask::by_rows(rows.len(), rows.first().map_or(0, |row| row.len()), |row, into| {
        into.iter_mut().zip(rows.get(row).unwrap_or(&"").bytes()).for_each(|(into, letter)| *into = [if letter == b'#' { 255 } else { 0 }]);
    })
}

fn font(letters: &[(&str, &[&str], i32, i32)]) -> Font {
    Font::new(letters.iter().map(|&(letter, rows, before, after)| (letter.to_owned(), Glyph { ink: mask(rows), before, after })))
}

fn lit(ink: &Mask, row: usize, column: i64) -> bool {
    usize::try_from(column).ok().and_then(|column| ink.view().pixel(row, column)).is_some_and(|pixel| pixel != [0])
}

/// The ink with these pixels as `change` makes them.
fn changed(ink: &Mask, change: impl Fn(usize, usize, bool) -> bool) -> Mask {
    Mask::by_rows(ink.height(), ink.width(), |row, into| {
        into.iter_mut().enumerate().for_each(|(column, pixel)| *pixel = [if change(row, column, lit(ink, row, column as i64)) { 255 } else { 0 }]);
    })
}

const NUMBERS: [(&str, &[&str], i32, i32); 3] = [("0", &["###", "#.#", "###"], 0, 1), ("1", &["#", "#", "#"], 1, 2), ("7", &["###", "..#", "..#"], 0, 1)];

#[test]
fn a_text_with_hidden_columns_or_a_changed_pixel_never_reads_as_another() -> Tried {
    let (font, text) = (font(&NUMBERS), "10701");
    let ink = font.draw(text, None, None)?;
    for first in 0..ink.width() {
        for width in 1..6 {
            let hidden = changed(&ink, |_, column, lit| lit && !(first..first + width).contains(&column));
            if hidden != ink
                && let Some(read) = font.read(hidden.view(), Some(0))
            {
                let behind = (0..ink.height()).any(|row| (first..ink.width()).any(|column| lit(&hidden, row, column as i64)));
                assert!(text.starts_with(&read) && !behind, "{read}, with {width} columns hidden from {first} on");
            }
        }
    }
    for at in 0..ink.height() * ink.width() {
        let flipped = changed(&ink, |row, column, lit| lit != (row * ink.width() + column == at));
        assert_eq!(font.read(flipped.view(), Some(0)), None, "pixel {at}");
    }
    let moved = Mask::by_rows(ink.height(), ink.width() + 4, |row, into| into.iter_mut().skip(4).zip(ink.view().row(row)).for_each(|(to, from)| *to = *from));
    assert_eq!(font.read(moved.view(), Some(0)), None, "it starts in the wrong place");
    Ok(())
}

/// Where the pen stands behind a text is where another drawing of the rest begins.
#[test]
fn advance_is_how_far_draw_moves_the_pen() -> Tried {
    let numbers = font(&NUMBERS);
    assert_eq!((numbers.advance("1")?, numbers.advance("0")?, numbers.advance("107")?, numbers.advance(" ")?), (4, 4, 12, SPACE));
    let spaced = font(&[("1", &["#", "#", "#"], 1, 2), (" ", &["", "", ""], 0, 5)]);
    assert_eq!((spaced.advance(" ")?, spaced.advance("1 1")?), (5, 13));
    for (one, other) in [("1", "0"), ("10", " 7"), ("7 ", "1")] {
        for start in [0, 2] {
            let whole = numbers.draw(&format!("{one}{other}"), Some(40), Some(start))?;
            let parts = [numbers.draw(one, Some(40), Some(start))?, numbers.draw(other, Some(40), Some(start + numbers.advance(one)?))?];
            assert_eq!(whole, changed(&whole, |row, column, _| parts.iter().any(|part| lit(part, row, column as i64))));
        }
    }
    Ok(())
}

/// `Font.texts` as `reference_texts` in Python has it: on the pixels themselves, without a limit.
struct Plain<'a> {
    font: &'a Font,
    ink: &'a Mask,
    found: Vec<String>,
    dead: HashSet<(i64, Vec<bool>)>,
}

impl Plain<'_> {
    fn texts(font: &Font, ink: &Mask, start: Option<i32>) -> Vec<String> {
        let (rows, columns) = (ink.height(), ink.width());
        let Some(first) = (0..columns).find(|&column| (0..rows).any(|row| lit(ink, row, column as i64))) else { return Vec::new() };
        let mut pens: Vec<i64> = start.map_or_else(|| font.letters().map(|(_, glyph)| first as i64 - i64::from(glyph.before)).collect(), |start| vec![start.into()]);
        pens.sort_unstable();
        pens.dedup();
        let mut search = Plain { font, ink, found: Vec::new(), dead: HashSet::new() };
        let rest: Vec<bool> = (0..rows * columns).map(|at| lit(ink, at / columns, (at % columns) as i64)).collect();
        pens.into_iter().for_each(|pen| search.follow(pen, &rest, String::new()));
        search.found.sort_unstable();
        search.found.dedup();
        search.found
    }

    fn follow(&mut self, pen: i64, rest: &[bool], text: String) {
        let (columns, before) = (self.ink.width(), self.found.len());
        if self.dead.contains(&(pen, rest.to_vec())) {
            return;
        }
        let Some(first) = rest.iter().enumerate().filter(|(_, lit)| **lit).map(|(at, _)| (at % columns) as i64).min() else { return self.found.push(text) };
        let font = self.font;
        for (letter, glyph) in font.letters() {
            let (left, width) = (pen + i64::from(glyph.before), glyph.ink.width() as i64);
            let on_ink = (0..self.ink.height()).all(|row| (0..width).all(|column| !lit(&glyph.ink, row, column) || lit(self.ink, row, left + column)));
            if left < 0 || left + width > columns as i64 || first < left || !on_ink {
                continue;
            }
            let end = left + width + i64::from(glyph.after);
            let after: Vec<bool> = rest.iter().enumerate().map(|(at, was)| *was && !lit(&glyph.ink, at / columns, (at % columns) as i64 - left)).collect();
            if !after.iter().enumerate().any(|(at, lit)| *lit && ((at % columns) as i64) < end - 1) {
                self.follow(end, &after, format!("{text}{letter}"));
            }
        }
        if self.found.len() == before {
            self.dead.insert((pen, rest.to_vec()));
        }
    }
}

fn same(font: &Font, rows: &[&str], start: Option<i32>, texts: &[&str]) -> Tried {
    let ink = mask(rows);
    assert_eq!(font.texts(ink.view(), start, None)?, texts);
    assert_eq!(Plain::texts(font, &ink, start), texts, "the plain search");
    Ok(())
}

#[test]
fn odd_letters_are_read_as_the_plain_search_reads_them() -> Tried {
    same(&font(&[("A", &["#"], 0, -1)]), &["#"], Some(0), &["A"])?; // it ends before its own last column
    same(&font(&[("A", &["#"], 0, i32::MAX / 2)]), &["#"], Some(0), &["A"])?; // the space after it is huge
    same(&font(&[("A", &["##"], 0, 0), ("B", &["##"], -1, 0)]), &["###"], Some(0), &["AB"])?; // they overlap
    let two_ways = font(&[("a", &["#", "."], 0, 0), ("b", &["##", ".."], 0, 0)]);
    same(&two_ways, &["##.", "..#"], Some(0), &[])?;
    same(&two_ways, &["###", "..."], Some(0), &["aaa", "ab", "ba"])?;
    let reaches = font(&[("A", &["#.#", "###"], -1, 1), ("b", &["#", "#"], 1, 1)]);
    for text in ["Ab", "bA"] {
        assert_eq!(reaches.texts(reaches.draw(text, None, None)?.view(), None, None)?, [text]); // the A begins left of its own place
    }
    let mut font = font(&[("A", &["#"], 0, 1)]);
    same(&font, &["##.#"], Some(0), &[])?;
    font.insert("B".to_owned(), Glyph { ink: mask(&["##"]), before: 0, after: 1 });
    same(&font, &["##.#"], Some(0), &["BA"])?;
    font.remove("A");
    same(&font, &["##.#"], Some(0), &[])
}

/// These letters side by side, some empty columns more at the end.
fn drawn(letters: &[&Glyph], start: i32, more: usize) -> Mask {
    let (mut places, mut pen) = (Vec::new(), start);
    for glyph in letters {
        places.push((*glyph, i64::from(pen + glyph.before)));
        pen += glyph.before + glyph.ink.width() as i32 + glyph.after;
    }
    let ends = places.iter().map(|(glyph, left)| left + glyph.ink.width() as i64).chain([pen.into()]).max().unwrap_or(0);
    let height = letters.first().map_or(0, |glyph| glyph.ink.height());
    let empty = Mask::by_rows(height, usize::try_from(ends).unwrap_or(0) + more, |_, _| ());
    changed(&empty, |row, column, _| places.iter().any(|(glyph, left)| lit(&glyph.ink, row, column as i64 - left)))
}

#[test]
fn texts_drawn_by_chance_are_read_as_the_plain_search_reads_them() -> Tried {
    let mut fonts = Vec::new();
    for set in [LetterSet::Crossover, LetterSet::Windows] {
        let names = Font::load(FontFile::Names, set);
        let mut spaced = names.clone();
        spaced.insert(" ".to_owned(), Glyph { ink: Mask::by_rows(11, 0, |_, _| ()), before: 0, after: SPACE });
        let mut folded = names.clone();
        folded.remove("I");
        fonts.extend([spaced, names, folded, Font::load(FontFile::Bold12, set), Font::load(FontFile::Bold14, set)]);
    }
    for (number, font) in fonts.iter().enumerate() {
        let mut chance = Chance(number as u64 + 9);
        let letters: Vec<(&str, &Glyph)> = font.letters().filter(|(_, glyph)| glyph.ink.width() > 0).collect();
        let mut read = 0;
        for case in 0..100 {
            let mut chosen: Vec<_> = (0..1 + chance.below(6)).filter_map(|_| letters.get(chance.below(letters.len())).copied()).collect();
            if let Some(space) = font.glyph(" ").filter(|_| chosen.len() > 2 && case % 3 == 0) {
                chosen.insert(1 + chance.below(chosen.len() - 1), (" ", space));
            }
            let start = chosen.first().map_or(0, |(_, glyph)| (-glyph.before).max(0)) + chance.below(3) as i32;
            let glyphs: Vec<&Glyph> = chosen.iter().map(|(_, glyph)| *glyph).collect();
            let ink = drawn(&glyphs, start, chance.below(3));
            let given = (case % 2 == 0).then_some(start);
            let at = chance.below(ink.height() * ink.width());
            let flipped = changed(&ink, |row, column, lit| lit != (row * ink.width() + column == at));
            for (ink, whole) in [(&ink, true), (&flipped, false)] {
                let all = font.texts(ink.view(), given, None)?;
                assert_eq!(all, Plain::texts(font, ink, given), "font {number}, case {case}, as drawn: {whole}");
                for limit in [0, 1, 2] {
                    let some = font.texts(ink.view(), given, Some(limit))?;
                    assert!(
                        some.len() <= limit && some.len() >= limit.min(all.len()).min(1) && some.iter().all(|text| all.contains(text)),
                        "font {number}, case {case}, at most {limit}"
                    );
                }
                read += usize::from(whole && all.contains(&chosen.iter().map(|(letter, _)| *letter).collect::<String>()));
            }
        }
        assert!(read >= 50, "font {number}: only {read} of 100 texts read back, so the cases say little");
    }
    Ok(())
}

/// The sum of the squared differences of the small picture at this place.
fn off(small: &Pixels, pixels: &Pixels, place: Place) -> Option<u64> {
    let view = pixels.view();
    let of = |row: usize, column: usize| Some((small.view().pixel(row, column)?, view.pixel(place.top + row, place.left + column)?));
    let all: Option<Vec<_>> = (0..small.height() * small.width()).map(|at| of(at / small.width(), at % small.width())).collect();
    Some(all?.iter().flat_map(|(one, other)| one.iter().zip(other)).map(|(one, other)| u64::from(one.abs_diff(*other)).pow(2)).sum())
}

fn places(small: &Pixels, pixels: &Pixels) -> Vec<Place> {
    let last = (pixels.height() + 1).saturating_sub(small.height());
    (0..last).flat_map(|top| (0..(pixels.width() + 1).saturating_sub(small.width())).map(move |left| Place { left, top })).collect()
}

/// Of three colours, so that a few pixels fit in hundreds of places.
#[test]
fn every_exact_place_is_found_however_many_the_first_pixels_leave() -> Tried {
    let mut chance = Chance(5);
    let mut colour = move || [[90, 90, 90], [10, 20, 30], [200, 100, 50]].get(chance.below(3)).copied().unwrap_or_default();
    for case in 0..12 {
        let small = Pixels::by_rows(3, 2, |_, into| into.iter_mut().for_each(|pixel| *pixel = colour()));
        let there = [(30, 20), (32, 20), (78, 57)];
        let mut pixels = Pixels::by_rows(60, 80, |_, into| into.iter_mut().for_each(|pixel| *pixel = colour()));
        for (left, top) in there {
            for row in 0..3 {
                pixels.row_mut(top + row).iter_mut().skip(left).zip(small.view().row(row)).for_each(|(to, from)| *to = *from);
            }
        }
        let finder = Finder::new(small.clone(), None).ok_or("nothing to look for")?;
        let plain: Vec<Place> = places(&small, &pixels).into_iter().filter(|place| off(&small, &pixels, *place) == Some(0)).collect();
        assert_eq!(finder.places(pixels.view()), plain, "case {case}");
        assert!(there.iter().all(|&(left, top)| plain.contains(&Place { left, top })));
        assert_eq!(finder.places_or_near(pixels.view(), 400.0, [40; 3]), plain);
    }
    Ok(())
}

/// With every difference allowed at first, the nearest place is that of the smallest sum, and of two alike the one more to the left.
#[test]
fn the_nearest_place_is_that_of_the_smallest_difference() -> Tried {
    let mut chance = Chance(6);
    let mut found = 0;
    for case in 0..40 {
        let small = Pixels::by_rows(4, 5, |_, into| into.iter_mut().for_each(|pixel| *pixel = [0; 3].map(|_: u8| (100 + chance.below(60)) as u8)));
        let pixels = Pixels::by_rows(24, 30, |_, into| into.iter_mut().for_each(|pixel| *pixel = [0; 3].map(|_: u8| (100 + chance.below(60)) as u8)));
        let finder = Finder::new(small.clone(), None).ok_or("nothing to look for")?;
        let near = |limit: f64| {
            let sums = places(&small, &pixels).into_iter().filter_map(|place| Some((off(&small, &pixels, place)?, place)));
            sums.filter(|(sum, _)| (*sum as f64) / 60.0 < limit).min().map(|(_, place)| place)
        };
        for limit in [350.0, 420.0, 500.0] {
            let nearest = near(limit);
            assert_eq!(finder.near(pixels.view(), limit, [255; 3]), nearest, "case {case}, under {limit}");
            found += usize::from(nearest.is_some());
        }
    }
    assert!((20..120).contains(&found), "{found} of 120: the limits do not matter");
    Ok(())
}

/// A piece of a larger picture is searched by its own places, and one smaller than what is looked for has none.
#[test]
fn a_piece_of_a_picture_has_places_of_its_own() -> Tried {
    let small = Pixels::by_rows(2, 2, |row, into| into.fill([row as u8 + 1; 3]));
    let mut pixels = Pixels::by_rows(20, 20, |_, into| into.fill([90; 3]));
    for row in 0..2 {
        pixels.row_mut(9 + row).iter_mut().skip(7).take(2).for_each(|pixel| *pixel = [row as u8 + 1; 3]);
    }
    let finder = Finder::new(small, None).ok_or("nothing to look for")?;
    let piece = |top, left, height, width| -> View<'_> { pixels.view().cut(leafpeek_picture::Area { top, left, height, width }) };
    assert_eq!(finder.places(piece(5, 5, 10, 10)), [Place { left: 2, top: 4 }]);
    assert_eq!((finder.places(piece(9, 7, 1, 2)), finder.near(piece(9, 7, 1, 2), 400.0, [40; 3])), (Vec::new(), None));
    Ok(())
}

/// Every exact place, looked for pixel by pixel. `counts`: which of the small picture's pixels count, row by row.
fn plainly(small: &Pixels, counts: &[bool], pixels: View) -> Vec<Place> {
    let (rows, columns) = ((pixels.height() + 1).saturating_sub(small.height()), (pixels.width() + 1).saturating_sub(small.width()));
    let all = (0..rows).flat_map(|top| (0..columns).map(move |left| Place { left, top }));
    let own: Vec<_> = small.view().rows().flatten().enumerate().map(|(at, pixel)| (at / small.width(), at % small.width(), *pixel)).collect();
    all.filter(|place| own.iter().zip(counts).all(|((row, column, colour), counts)| !counts || pixels.pixel(place.top + row, place.left + column) == Some(*colour))).collect()
}

/// Pictures and small pictures of many sizes, in few colours and in many, whole and cut out of larger ones. In each, the small picture is put at some places
/// as it is and at others with one value of one pixel off by one, also at the edges. `at_most` gives up at one place too many, and not before.
#[test]
fn exact_places_are_those_of_a_plain_search_at_every_size_and_edge() -> Tried {
    let mut chance = Chance(21);
    let (mut found, mut one_colour) = (0, 0);
    for case in 0..1500 {
        let (height, width) = (1 + chance.below(5), 1 + chance.below(if case % 5 == 0 { 70 } else { 9 }));
        // Rows around the 32 places that are tested at once, and twice and three times as many
        let columns = (32 * chance.below(4) + chance.below(5)).max(1);
        let (all_height, all_width) = (height + chance.below(12), width + columns - 1);
        let colours = [1, 2, 3, 20, 1 << 24].get(case % 5).copied().unwrap_or(1);
        let colour = |chance: &mut Chance| {
            let number = if colours < 100 { 77_777 * chance.below(colours) } else { chance.below(colours) };
            [number as u8, (number >> 8) as u8, (number >> 16) as u8]
        };
        let small = Pixels::by_rows(height, width, |_, into| into.iter_mut().for_each(|pixel| *pixel = colour(&mut chance)));
        let (above, before) = (chance.below(4), chance.below(4));
        let mut whole =
            Pixels::by_rows(above + all_height + chance.below(3), before + all_width + chance.below(3), |_, into| into.iter_mut().for_each(|pixel| *pixel = colour(&mut chance)));
        let mut counts = vec![true; height * width];
        if case % 3 == 0 {
            counts.iter_mut().for_each(|counts| *counts = chance.below(4) > 0);
        }
        for n in 0..6 {
            // The first two lie in the corners
            let (top, left) = match n {
                0 => (0, 0),
                1 => (all_height - height, all_width - width),
                _ => (chance.below(all_height - height + 1), chance.below(all_width - width + 1)),
            };
            let (wrong, value) = (chance.below(height * width), chance.below(3));
            for row in 0..height {
                let into = whole.row_mut(above + top + row).iter_mut().skip(before + left);
                for (column, (into, from)) in into.zip(small.view().row(row)).enumerate() {
                    *into = *from;
                    if n >= 3 && row * width + column == wrong {
                        into.iter_mut().skip(value).take(1).for_each(|value| *value ^= 1);
                    }
                }
            }
        }
        let only = Mask::by_rows(height, width, |row, into| into.iter_mut().zip(counts.iter().skip(row * width)).for_each(|(into, counts)| *into = [u8::from(*counts)]));
        let Some(finder) = Finder::new(small.clone(), Some(&only)) else { continue };
        let pixels = whole.view().cut(leafpeek_picture::Area { top: above, left: before, height: all_height, width: all_width });
        let plain = plainly(&small, &counts, pixels);
        assert_eq!(finder.places(pixels), plain, "case {case}: {height} x {width} in {all_height} x {all_width}");
        assert_eq!(finder.at_most(pixels, plain.len()).as_ref(), Some(&plain), "case {case}");
        if let Some(fewer) = plain.len().checked_sub(1) {
            assert_eq!(finder.at_most(pixels, fewer), None, "case {case}");
        }
        found += plain.len();
        one_colour += usize::from(small.view().rows().flatten().all(|pixel| Some(*pixel) == small.view().pixel(0, 0)));
    }
    assert!(found > 5000 && one_colour > 300, "{found} places, {one_colour} pictures of one colour: this tries too little");
    Ok(())
}
