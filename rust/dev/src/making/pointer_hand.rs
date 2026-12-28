//! `leafpeek-dev cut-pointer-hand`: cuts the pictures of the mouse pointer's hand from recordings, in every form the game draws it, with no picture to start
//! from. It is needed when the game draws its pointer otherwise. Follows `tools/cut_pointer_hand.py`.
//!
//! It only reads recordings, and writes pictures only into `--out`, never with `--check`.
//!
//! 1. Each picture is taken as the engine takes it: of a doubled interface every other pixel. Only pictures whose colours are exact are read: doubled ones, and
//!    ones 768 pixels tall (at that height every UI Size draws the interface at its own size). `--any-height` reads every one that is not doubled.
//! 2. In each, every region of pixels that are not black, joined side by side (so closed all round by black, as the hand's outline closes it), of a hand's size,
//!    away from the picture's edge, holding white and enough of the hand's cream colours. Its picture is the region and the black ring beside it (`Region`).
//! 3. These are grouped by exact equality. A group is a form when it was seen at 3 or more places (a recording and a place in the picture), so that nothing under
//!    the pointer is part of it. Groups known not to be the hand are left out. A group whose inside lies, colours and all, within another form's, with fewer
//!    pixels, is the hand with something drawn over it, such as a small picture of a mouse: a form too, cut together with what is drawn over it.
//! 4. Each form's picture: from up to 300 of its sightings, each pixel's colour where at least 97% of them share it (`picture_of`). It is placed in 32 x 32 so
//!    that its lowest rows (the back of the hand, the same in every form) sit as near as they can to where the most-seen form's do.

use std::collections::{BTreeSet, HashMap};
use std::path::{Path, PathBuf};

use commands::arguments::Given;
use commands::around::Around;
use picture::{Area, Grid, Mask, Neighbours, Pixels, View, any, components, count, dilated, dilated_cross, marked};
use python::random::Random;
use python::sha256;
use reader::pointer::SIZE;
use reader::slots::{HAND_CREAMS, HAND_SHADES};

use super::Done;
use super::game_frames::{at_normal_size, folder, name};
use super::repository::Repository;
use super::sources::{files_in, picture, stem};
use crate::side_by_side;

/// A region that may be the hand: its pixels, its longest side, and how many of them have the hand's cream colours.
const SMALLEST: usize = 60;
const LARGEST: usize = 700;
const WIDEST: usize = 30;
const CREAM_PIXELS: usize = 30;
/// How far from the picture's edge it is at least.
const EDGE: usize = 2;
/// The height of a picture in which every UI Size draws the interface at its own size.
const EXACT_HEIGHT: usize = 768;
/// The fewest places a form is seen at.
const PLACES: usize = 3;
/// A form's inside within another's at this shift, with this many fewer pixels: the hand covered.
const SHIFT: i64 = 3;
const COVERED: usize = 10;
/// Sightings compared for a form's picture, and the share that must agree on a pixel.
const SAMPLE: usize = 300;
const SHARED: f64 = 0.97;
/// How far round a covered form's region what is drawn over it is looked for; and round another's.
const AROUND: usize = 16;
const BESIDE: usize = 2;
/// The rows from here down are the back of the hand, the same in every form.
const BACK: usize = 24;
/// Where the lowest row and the rightmost column of the first form come, as the pointing hand's.
const FIRST_PLACE: (usize, usize) = (30, 27);
/// Groups seen at 3 or more places that are not the hand, by `Region::fingerprint`, in the Mac's recordings of 2026-12-03 to 2026-12-13 (all item pictures with
/// white and cream in them, looked at enlarged).
const NOT_THE_HAND: [(&str, &str); 5] = [
    ("eb640b0fb6c5074d", "Pet Food's picture"),
    ("b5e3b003d32dfe6e", "Pet Food's picture, cut by something beside it"),
    ("27c475912144df5d", "an item's picture, a white top"),
    ("b15249785710b3d8", "an item's picture, a white top, cut by something beside it"),
    ("52d9f1b6bcaa97e3", "an item's picture, a white curled item"),
];
const BLACK: [u8; 3] = [0; 3];
const WHITE: [u8; 3] = [255; 3];

type Colour = [u8; 3];

fn is_cream(pixel: &Colour) -> bool {
    HAND_CREAMS.contains(pixel)
}

/// What may be the hand: where its inside is, the black ring round that, and the colours of both, black elsewhere.
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
struct Region {
    height: usize,
    width: usize,
    inside: Vec<bool>,
    ring: Vec<bool>,
    colours: Vec<Colour>,
}

impl Region {
    /// Follows `fingerprint`, of the bytes in which Python holds a group's picture.
    fn fingerprint(&self) -> String {
        let mut bytes = vec![self.height as u8, self.width as u8]; // 32 at most
        bytes.extend(self.inside.iter().chain(&self.ring).map(|is| u8::from(*is)));
        bytes.extend(self.colours.iter().flatten());
        let mut print = sha256::of(&bytes);
        print.truncate(16);
        print
    }

    /// The row, the column and the colour of each pixel of this part.
    fn of<'a>(&'a self, part: &'a [bool]) -> impl Iterator<Item = (usize, usize, Colour)> + 'a {
        let pixels = part.iter().zip(&self.colours).enumerate();
        pixels.filter(|(_, (is, _))| **is).map(|(at, (_, colour))| (at / self.width, at % self.width, *colour))
    }

    fn size(&self) -> usize {
        self.inside.iter().filter(|is| **is).count()
    }

    /// Whether its inside lies, colours and all, within the other's, moved by at most `SHIFT` pixels beyond the other's bounds. Follows `_inside_within`.
    fn lies_within(&self, large: &Self) -> bool {
        let shifts = |large: usize, small: usize| -SHIFT..=large as i64 - small as i64 + SHIFT;
        let its = |row: i64, column: i64| {
            let (row, column) = (usize::try_from(row).ok()?, usize::try_from(column).ok().filter(|column| *column < large.width)?);
            let at = row * large.width + column;
            large.colours.get(at).filter(|_| large.inside.get(at) == Some(&true))
        };
        let fits = |down: i64, right: i64| self.of(&self.inside).all(|(row, column, colour)| its(row as i64 + down, column as i64 + right) == Some(&colour));
        shifts(large.height, self.height).any(|down| shifts(large.width, self.width).any(|right| fits(down, right)))
    }
}

/// Every region that may be the hand: the top and left of its picture, the ring included, and the picture. Follows `regions`.
fn regions(pixels: View) -> Vec<(usize, usize, Region)> {
    if count(marked(pixels, is_cream).view()) < CREAM_PIXELS {
        return Vec::new();
    }
    let parts = components(marked(pixels, |pixel| *pixel != BLACK).view(), Neighbours::Sides);
    let mut found = Vec::new();
    for (number, piece) in (1_u32..).zip(&parts.pieces) {
        let Area { top, left, height, width } = piece.area;
        let fits = (SMALLEST..=LARGEST).contains(&piece.pixels) && width <= WIDEST && height <= WIDEST;
        if !fits || left < EDGE || top < EDGE || left + width + EDGE > pixels.width() || top + height + EDGE > pixels.height() {
            continue;
        }
        let around = Area { top: top - 1, left: left - 1, height: height + 2, width: width + 2 };
        let cut = pixels.cut(around);
        let inside = Mask::by_rows(around.height, around.width, |row, into| {
            into.iter_mut().enumerate().for_each(|(column, pixel)| *pixel = [if parts.numbers.at(around.top + row, around.left + column) == Some(number) { 255 } else { 0 }]);
        });
        let wider = dilated_cross(inside.view());
        let flat = |mask: &Mask| mask.view().rows().flatten().map(|pixel| pixel[0] != 0).collect::<Vec<bool>>();
        let (inside, wider) = (flat(&inside), flat(&wider));
        let ring: Vec<bool> = wider.iter().zip(&inside).map(|(wider, inside)| *wider && !inside).collect();
        let colours: Vec<Colour> = cut.rows().flatten().zip(&wider).map(|(pixel, is)| if *is { *pixel } else { BLACK }).collect();
        let region = Region { height: around.height, width: around.width, inside, ring, colours };
        let cream = region.of(&region.inside).filter(|(.., colour)| is_cream(colour)).count();
        if cream >= CREAM_PIXELS && region.of(&region.inside).any(|(.., colour)| colour == WHITE) {
            found.push((around.top, around.left, region));
        }
    }
    found
}

/// Where a region was seen.
#[derive(Debug, Clone, PartialEq, Eq)]
struct Sighting {
    /// Its place in the list of recordings.
    recording: usize,
    frame: String,
    top: usize,
    left: usize,
}

/// A region with every place where it was seen.
struct Group {
    region: Region,
    print: String,
    sightings: Vec<Sighting>,
}

impl Group {
    fn places(&self) -> usize {
        self.sightings.iter().map(|one| (one.recording, one.top, one.left)).collect::<BTreeSet<_>>().len()
    }

    fn numbers(&self) -> String {
        let recordings: BTreeSet<usize> = self.sightings.iter().map(|one| one.recording).collect();
        format!("{} sightings, {} places, {} recordings", self.sightings.len(), self.places(), recordings.len())
    }
}

/// The recordings, by their names, with the folder of each one's pictures.
struct Recordings(Vec<(String, PathBuf)>);

impl Recordings {
    fn name(&self, sighting: &Sighting) -> &str {
        self.0.get(sighting.recording).map_or("", |(name, _)| name)
    }

    /// The picture of a sighting at the interface's own size.
    fn picture(&self, sighting: &Sighting) -> Result<Pixels, String> {
        let path = self.0.get(sighting.recording).map(|(_, folder)| folder.join(&sighting.frame)).unwrap_or_default();
        picture(&path).map(|pixels| at_normal_size(pixels).0).ok_or_else(|| format!("{} cannot be read any more", path.display()))
    }

    /// Every sighting of every region, grouped by its exact picture, in the order in which they were seen. Follows `search`.
    fn search(&self, any_height: bool, jobs: usize) -> (usize, Vec<Group>) {
        let frames: Vec<(usize, PathBuf)> =
            self.0.iter().enumerate().flat_map(|(number, (_, folder))| files_in(folder, ".png").into_iter().map(move |file| (number, file))).collect();
        let look = |(recording, file): &(usize, PathBuf)| {
            let Some((pixels, halved)) = picture(file).map(at_normal_size) else { return Vec::new() };
            if !(halved || any_height || pixels.height() == EXACT_HEIGHT) {
                return Vec::new(); // its colours may be smoothed
            }
            let sighting = |(top, left, region)| (Sighting { recording: *recording, frame: name(file), top, left }, region);
            regions(pixels.view()).into_iter().map(sighting).collect()
        };
        let mut at = HashMap::new();
        let mut groups: Vec<Group> = Vec::new();
        for (sighting, region) in side_by_side::answers(&frames, jobs, look).into_iter().flatten() {
            let number = *at.entry(region.fingerprint()).or_insert(groups.len());
            match groups.get_mut(number) {
                Some(group) => group.sightings.push(sighting),
                None => groups.push(Group { print: region.fingerprint(), region, sightings: vec![sighting] }),
            }
        }
        (frames.len(), groups)
    }
}

/// A form of the hand; with what is said of it when something is drawn over it.
struct Form<'a> {
    group: &'a Group,
    covered: Option<String>,
}

/// The forms, the most seen first, and the other groups seen at `PLACES` or more places, with the reason why each was left out. Follows `sorted_out`.
fn sorted_out(groups: &[Group]) -> (Vec<Form<'_>>, Vec<(&Group, String)>) {
    let mut seen: Vec<&Group> = groups.iter().filter(|group| group.places() >= PLACES).collect();
    seen.sort_by_key(|group| std::cmp::Reverse(group.sightings.len()));
    let known = |group: &Group| NOT_THE_HAND.iter().find(|(print, _)| *print == group.print).map(|(_, what)| format!("not the hand (known): {what}"));
    let left_out = seen.iter().filter_map(|group| Some((*group, known(group)?))).collect();
    let forms: Vec<(&Group, usize)> = seen.into_iter().filter(|group| known(group).is_none()).map(|group| (group, group.region.size())).collect();
    let covered = |(group, size): &(&Group, usize)| {
        let (larger, its) = forms.iter().find(|(other, its)| *its >= size + COVERED && group.region.lies_within(&other.region))?;
        let print = &larger.print;
        Some(format!("the hand with something drawn over it, cut with it: its inside ({size} pixels) lies within group {print}'s ({its})"))
    };
    (forms.iter().map(|form| Form { group: form.0, covered: covered(form) }).collect(), left_out)
}

/// The colour that most of these have, of equal ones the first, and how many have it.
fn most_common(colours: impl Iterator<Item = Colour>) -> (Colour, usize) {
    let mut counts: Vec<(Colour, usize)> = Vec::new();
    for colour in colours {
        match counts.iter_mut().find(|(one, _)| *one == colour) {
            Some((_, times)) => *times += 1,
            None => counts.push((colour, 1)),
        }
    }
    counts.into_iter().reduce(|best, one| if one.1 > best.1 { one } else { best }).unwrap_or_default()
}

impl Form<'_> {
    /// Its picture, blue, green, red and see-through, cropped to its solid pixels; for the hand with something drawn over it, with what is drawn over it. Follows
    /// `picture_of`.
    fn picture(&self, recordings: &Recordings) -> Result<Pixels<4>, String> {
        let region = &self.group.region;
        let margin = if self.covered.is_some() { AROUND } else { BESIDE };
        let (height, width) = (region.height + 2 * margin, region.width + 2 * margin);
        let mut crops = Vec::new();
        for sighting in Random::new(0).sample(&self.group.sightings, SAMPLE) {
            let pixels = recordings.picture(&sighting)?;
            // Black where it lies beyond the picture
            let at = |row: usize, column: usize| pixels.view().pixel((sighting.top + row).checked_sub(margin)?, (sighting.left + column).checked_sub(margin)?);
            crops.push(Pixels::by_rows(height, width, |row, into| into.iter_mut().enumerate().for_each(|(column, pixel)| *pixel = at(row, column).unwrap_or_default())));
        }
        let within = |row: usize, column: usize| {
            let (row, column) = (row.checked_sub(margin)?, column.checked_sub(margin).filter(|column| *column < region.width)?);
            region.inside.get(row * region.width + column).copied()
        };
        let mask = |is: &dyn Fn(usize, usize) -> bool| {
            Mask::by_rows(height, width, |row, into| into.iter_mut().enumerate().for_each(|(column, pixel)| *pixel = [if is(row, column) { 255 } else { 0 }]))
        };
        let yes = |mask: &Mask, row: usize, column: usize| mask.view().pixel(row, column).is_some_and(|pixel| pixel[0] != 0);
        let inner = mask(&|row, column| within(row, column) == Some(true));
        let near = dilated(inner.view(), 3, 3);
        let common = Grid::made(height, width, |row, column| {
            if self.covered.is_none() && !yes(&near, row, column) {
                return (BLACK, false);
            }
            let (colour, times) = most_common(crops.iter().filter_map(|crop| crop.view().pixel(row, column)));
            (colour, times as f64 >= SHARED * crops.len() as f64)
        });
        let colour = |row: usize, column: usize| common.at(row, column).unwrap_or_default().0;
        let shared = mask(&|row, column| common.at(row, column).is_some_and(|(_, shared)| shared));
        let keep = if self.covered.is_some() {
            // What agrees and joins the region side by side: the hand, and what is drawn over it with its outline
            let parts = components(shared.view(), Neighbours::Sides);
            let number = |row: usize, column: usize| parts.numbers.at(row, column).unwrap_or_default();
            let places = (0..height).flat_map(|row| (0..width).map(move |column| (row, column)));
            let its: BTreeSet<u32> = places.filter(|(row, column)| yes(&inner, *row, *column)).map(|(row, column)| number(row, column)).collect();
            let joined = mask(&|row, column| yes(&shared, row, column) && its.contains(&number(row, column)));
            let drawn = mask(&|row, column| yes(&joined, row, column) && colour(row, column) != BLACK);
            let beside = dilated(drawn.view(), 3, 3);
            mask(&|row, column| yes(&joined, row, column) && (colour(row, column) != BLACK || yes(&beside, row, column)))
        } else {
            mask(&|row, column| yes(&shared, row, column) && yes(&near, row, column) && (yes(&inner, row, column) || colour(row, column) == BLACK))
        };
        let rows: Vec<usize> = (0..height).filter(|row| any(keep.view().cut(Area { top: *row, left: 0, height: 1, width }))).collect();
        let columns: Vec<usize> = (0..width).filter(|column| any(keep.view().cut(Area { top: 0, left: *column, height, width: 1 }))).collect();
        let (Some(top), Some(bottom), Some(left), Some(right)) = (rows.first(), rows.last(), columns.first(), columns.last()) else {
            return Err(format!("the sightings of form {} share no pixel", self.group.print));
        };
        Ok(Pixels::by_rows(bottom - top + 1, right - left + 1, |row, into| {
            for (column, pixel) in into.iter_mut().enumerate() {
                let (row, column) = (top + row, left + column);
                if yes(&keep, row, column) {
                    let [blue, green, red] = colour(row, column);
                    *pixel = [blue, green, red, 255];
                }
            }
        }))
    }
}

/// The crop in a picture of 32 x 32, at this place.
fn canvas(cropped: &Pixels<4>, top: usize, left: usize) -> Pixels<4> {
    let its = |row: usize, column: usize| cropped.view().pixel(row.checked_sub(top)?, column.checked_sub(left)?);
    Pixels::by_rows(SIZE, SIZE, |row, into| into.iter_mut().enumerate().for_each(|(column, pixel)| *pixel = its(row, column).unwrap_or_default()))
}

/// In 32 x 32, with its back of the hand where `reference`'s is (most pixels of the rows from `BACK` on the same), or, with no reference, where the pointing hand's
/// is. Follows `placed`.
fn placed(cropped: &Pixels<4>, reference: Option<&Pixels<4>>) -> Result<Pixels<4>, String> {
    let (height, width) = (cropped.height(), cropped.width());
    if height > SIZE || width > SIZE {
        return Err(format!("a form is {height} by {width} pixels, larger than {SIZE} by {SIZE}: the search's pictures cannot hold it; look at it and decide what it is"));
    }
    let Some(reference) = reference else {
        let place = |last: usize, length: usize| (last + 1).checked_sub(length);
        let (Some(top), Some(left)) = (place(FIRST_PLACE.0, height), place(FIRST_PLACE.1, width)) else {
            return Err(format!("the most-seen form is {height} by {width} pixels, too large for the place of the first one; look at it and decide what it is"));
        };
        return Ok(canvas(cropped, top, left));
    };
    let back = |picture: &Pixels<4>| picture.view().rows().skip(BACK).flatten().copied().collect::<Vec<[u8; 4]>>();
    let wanted = back(reference);
    let same = |one: &Pixels<4>| back(one).iter().zip(&wanted).filter(|(one, wanted)| one[3] > 0 && wanted[3] > 0 && one[..3] == wanted[..3]).count();
    let places = (0..=SIZE - height).flat_map(|top| (0..=SIZE - width).map(move |left| (top, left)));
    let all = places.map(|(top, left)| canvas(cropped, top, left)).map(|one| (same(&one), one));
    all.reduce(|best, one| if one.0 > best.0 { one } else { best }).map(|(_, best)| best).ok_or_else(|| "a form has no place".to_owned())
}

/// A picture of the hand from a file, with what is see-through.
fn read_form(path: &Path) -> Result<Pixels<4>, String> {
    let wrong = |why: String| format!("{}: {why}", path.display());
    let data = std::fs::read(path).map_err(|error| wrong(error.to_string()))?;
    let mut reader = png::Decoder::new(std::io::Cursor::new(data)).read_info().map_err(|error| wrong(error.to_string()))?;
    let mut bytes = vec![0; reader.output_buffer_size().unwrap_or_default()];
    let info = reader.next_frame(&mut bytes).map_err(|error| wrong(error.to_string()))?;
    if (info.color_type, info.bit_depth) != (png::ColorType::Rgba, png::BitDepth::Eight) {
        return Err(wrong("no picture of 8 bits a colour that says what is see-through".to_owned()));
    }
    let values = bytes.as_chunks::<4>().0.iter().map(|&[red, green, blue, solid]| [blue, green, red, solid]).collect();
    Pixels::new(info.height as usize, info.width as usize, values).ok_or_else(|| wrong("cut off".to_owned()))
}

fn write_form(path: &Path, form: &Pixels<4>) -> Result<(), String> {
    let mut data = Vec::new();
    let mut encoder = png::Encoder::new(&mut data, form.width() as u32, form.height() as u32);
    encoder.set_color(png::ColorType::Rgba);
    encoder.set_depth(png::BitDepth::Eight);
    let values: Vec<u8> = form.view().rows().flatten().flat_map(|&[blue, green, red, solid]| [red, green, blue, solid]).collect();
    let written = encoder.write_header().and_then(|mut writer| writer.write_image_data(&values).and_then(|()| writer.finish()));
    written.map_err(|error| error.to_string())?;
    std::fs::write(path, data).map_err(|error| files::said(&error, path))
}

/// Without what is see-through.
fn colour_of(&[blue, green, red, _]: &[u8; 4]) -> Colour {
    [blue, green, red]
}

/// Whether this group is exactly the hand of a picture: at some place, its inside is the largest part of the picture's solid pixels that are not black, joined side
/// by side, colours and all, and its ring is black there.
fn is_hand_of(region: &Region, form: &Pixels<4>) -> bool {
    let parts = components(marked(form.view(), |pixel| pixel[3] > 0 && colour_of(pixel) != BLACK).view(), Neighbours::Sides);
    let Some((number, largest)) = (1_u32..).zip(&parts.pieces).reduce(|best, one| if one.1.pixels > best.1.pixels { one } else { best }) else { return false };
    let inner = |row: usize, column: usize| parts.numbers.at(row, column) == Some(number);
    let mut own = (0..form.height()).flat_map(|row| (0..form.width()).map(move |column| (row, column))).filter(|(row, column)| inner(*row, *column));
    // The largest part must be the hand's: it has the hand's cream colours
    if largest.pixels != region.size() || !own.any(|(row, column)| form.view().pixel(row, column).is_some_and(|pixel| is_cream(&colour_of(&pixel)))) {
        return false;
    }
    let fits = |top: i64, left: i64| {
        let at = |row: usize, column: usize| Some((usize::try_from(top + row as i64).ok()?, usize::try_from(left + column as i64).ok()?));
        let pixel = |row: usize, column: usize| at(row, column).and_then(|(row, column)| form.view().pixel(row, column));
        let is_inner = |row: usize, column: usize| at(row, column).is_some_and(|(row, column)| inner(row, column));
        region.of(&region.inside).all(|(row, column, colour)| is_inner(row, column) && pixel(row, column).is_some_and(|pixel| colour_of(&pixel) == colour))
            && region.of(&region.ring).all(|(row, column, _)| pixel(row, column).is_some_and(|pixel| pixel[3] > 0 && colour_of(&pixel) == BLACK))
    };
    // As many pixels as the largest part has, and each of them in it: so all of it
    let ends = |length: usize| -1..=SIZE as i64 - length as i64 + 1;
    ends(region.height).any(|top| ends(region.width).any(|left| fits(top, left)))
}

/// The name of the picture in the folder that this group is exactly, or None. Follows `which`.
fn which(region: &Region, folder: &Path) -> Result<Option<String>, String> {
    for path in files_in(folder, ".png") {
        if is_hand_of(region, &read_form(&path)?) {
            return Ok(Some(stem(&path)));
        }
    }
    Ok(None)
}

/// Whether a picture of the hand has something drawn over it: a solid pixel of a colour that is not one of the hand's own, black or white. Follows `drawn_over`.
fn drawn_over(form: &Pixels<4>) -> bool {
    let own = |colour: &Colour| HAND_CREAMS.contains(colour) || HAND_SHADES.contains(colour) || [BLACK, WHITE].contains(colour);
    form.view().rows().flatten().any(|pixel| pixel[3] > 0 && !own(&colour_of(pixel)))
}

/// Where the 32 x 32 picture appears exactly, every solid pixel, within 32 pixels of the sighting's top left, or None. Follows `place_of`.
fn place_of(form: &Pixels<4>, sighting: &Sighting, recordings: &Recordings) -> Result<Option<(usize, usize)>, String> {
    let shown = recordings.picture(sighting)?;
    let rows = form.view().rows().enumerate();
    let solid: Vec<(usize, usize, Colour)> =
        rows.flat_map(|(row, pixels)| pixels.iter().enumerate().filter(|(_, pixel)| pixel[3] > 0).map(move |(column, pixel)| (row, column, colour_of(pixel)))).collect();
    let near = |start: usize, length: usize| start.saturating_sub(SIZE)..(start + SIZE).min((length + 1).saturating_sub(SIZE));
    let fits = |top: usize, left: usize| solid.iter().all(|(row, column, colour)| shown.view().pixel(top + row, left + column) == Some(*colour));
    let mut places = near(sighting.top, shown.height()).flat_map(|top| near(sighting.left, shown.width()).map(move |left| (top, left)));
    Ok(places.find(|(top, left)| fits(*top, *left)))
}

fn and(covered: Option<&String>) -> String {
    covered.map(|what| format!("; {what}")).unwrap_or_default()
}

/// Says of each form which picture in the folder it is, and how often each picture was found. False when one is new.
fn check(forms: &[Form], recordings: &Recordings, folder: &Path) -> Result<bool, String> {
    let (mut found, mut all_known) = (HashMap::<String, usize>::new(), true);
    for form in forms {
        let mut name = which(&form.group.region, folder)?;
        if let Some(known) = &name
            && let Some(first) = form.group.sightings.first()
        {
            // Told by the named picture and not by `covered`, which depends on whether these recordings also show the hand uncovered. The hand's part is that
            // picture's, but what is drawn over it can differ: then it is a new form
            let named = read_form(&folder.join(format!("{known}.png")))?;
            if drawn_over(&named) && place_of(&named, first, recordings)?.is_none() {
                name = None;
            }
        }
        all_known &= name.is_some();
        let name = name.unwrap_or_else(|| "new".to_owned());
        println!("{}: {name}; {}{}", form.group.print, form.group.numbers(), and(form.covered.as_ref()));
        *found.entry(name).or_default() += form.group.sightings.len();
    }
    for name in files_in(folder, ".png").iter().map(|path| stem(path)) {
        println!("{name}: found {} times", found.get(&name).copied().unwrap_or_default());
    }
    Ok(all_known)
}

fn write(forms: &[Form], recordings: &Recordings, folder: &Path, names: &[&str]) -> Result<(), String> {
    let mut reference: Option<Pixels<4>> = None;
    for (number, form) in forms.iter().enumerate() {
        let Some(first) = form.group.sightings.first() else { continue };
        let picture = placed(&form.picture(recordings)?, reference.as_ref())?;
        let known = which(&form.group.region, folder)?;
        let name = known.unwrap_or_else(|| names.get(number).map_or_else(|| format!("form-{number}"), |name| (*name).to_owned()));
        let solid = picture.view().rows().flatten().filter(|pixel| pixel[3] > 0).count();
        let place = place_of(&picture, first, recordings)?.map_or_else(|| "None".to_owned(), |(top, left)| format!("({top}, {left})"));
        std::fs::create_dir_all(folder).map_err(|error| files::said(&error, folder))?;
        write_form(&folder.join(format!("{name}.png")), &picture)?;
        println!(
            "kept {name}.png ({}): {}, {solid} solid pixels; appears exactly in {} frame {} at top left {place}{}",
            form.group.print,
            form.group.numbers(),
            recordings.name(first),
            first.frame,
            and(form.covered.as_ref())
        );
        reference.get_or_insert(picture);
    }
    Ok(())
}

/// Every recording in the data folder that has pictures, by name.
fn all_recordings(around: &Around) -> Result<Vec<String>, String> {
    let folder = around.data_folder(false).map_err(|ended| ended.0)?.join("recordings");
    let all = std::fs::read_dir(&folder).map_err(|error| files::said(&error, &folder))?.filter_map(Result::ok);
    let mut found: Vec<String> = all.filter(|one| one.path().join("frames").is_dir()).map(|one| one.file_name().to_string_lossy().into_owned()).collect();
    found.sort();
    Ok(found)
}

pub fn run(given: &Given, around: &Around) -> Done {
    let own = Repository::new(given).map_err(|refusal| format!("cut-pointer-hand: {refusal}"))?.templates().join("pointer-hand");
    let out = given.text("out").map_or(own, PathBuf::from);
    let named: Vec<String> = given.texts("recordings").unwrap_or_default().into_iter().map(str::to_owned).collect();
    let named = if named.is_empty() { all_recordings(around)? } else { named };
    let recordings = Recordings(named.into_iter().map(|name| Ok((name.clone(), folder(&name, around)?))).collect::<Result<_, String>>()?);
    let jobs = given.whole("jobs").and_then(|jobs| usize::try_from(jobs).ok()).unwrap_or(1);
    let (frames, groups) = recordings.search(given.is("any_height"), jobs);
    println!("{frames} frames, {} regions in {} groups", groups.iter().map(|group| group.sightings.len()).sum::<usize>(), groups.len());
    let (forms, left_out) = sorted_out(&groups);
    for (group, why) in left_out {
        println!("left out {}: {}; {why}", group.print, group.numbers());
    }
    if given.is("check") {
        return Ok(i32::from(!check(&forms, &recordings, &out)?));
    }
    let names: Vec<&str> = given.text("names").unwrap_or_default().split(',').filter(|name| !name.is_empty()).collect();
    write(&forms, &recordings, &out, &names)?;
    Ok(0)
}
