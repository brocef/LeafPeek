#![allow(clippy::unwrap_used, clippy::indexing_slicing)]

use types::Json;

use super::scenes::{covered, left_uncovered};
use super::*;

fn grey(width: usize, height: usize) -> Pixels {
    Pixels::by_rows(height, width, |_, row| row.fill([200; 3]))
}

fn repository() -> Repository {
    Repository::own().unwrap()
}

#[test]
fn what_a_picture_of_the_game_covers_is_full_black_and_the_rest_is_kept() {
    let (width, height) = drawn::SIZE;
    for scene in &SCENES {
        let done = covered(grey(width, height), scene.cover).unwrap();
        assert_eq!(left_uncovered(done.pixels(), scene.cover), Ok(0), "{}", scene.name);
        for (y, row) in done.pixels().view().rows().enumerate() {
            for (x, pixel) in row.iter().enumerate() {
                let is_covered = scene.cover.iter().any(|&(left, top, right, bottom)| (left..right).contains(&x) && (top..bottom).contains(&y));
                assert_eq!(*pixel, if is_covered { [0; 3] } else { [200; 3] }, "{}: {x}, {y}", scene.name);
            }
        }
        let (left, top, right, bottom) = scene.part;
        assert!(left < right && right <= width && top < bottom && bottom <= height);
    }
}

#[test]
fn one_pixel_in_a_box_that_is_not_black_is_found() {
    let boxes = [(2, 2, 5, 4)];
    let mut pixels = Pixels::by_rows(10, 10, |_, row| row.fill([0; 3]));
    assert_eq!(left_uncovered(&pixels, &boxes), Ok(0));
    pixels.row_mut(3)[4] = [0, 0, 1];
    assert_eq!(left_uncovered(&pixels, &boxes), Ok(1));
    pixels.row_mut(4)[4] = [9; 3];
    pixels.row_mut(3)[5] = [9; 3];
    assert_eq!(left_uncovered(&pixels, &boxes), Ok(1)); // both lie beside it
}

#[test]
fn a_picture_that_the_boxes_do_not_fit_is_not_given_out() {
    let (width, height) = drawn::SIZE;
    assert!(covered(grey(width, height), &[]).unwrap_err().starts_with("no box is listed"));
    assert!(covered(grey(width + 2, height), SCENES[0].cover).unwrap_err().contains("the boxes are for"));
    for wrong in [(0, 0, width + 1, 5), (0, 0, 5, height + 1), (5, 0, 5, 5), (0, 6, 5, 5)] {
        assert!(covered(grey(width, height), &[(0, 0, 5, 5), wrong]).unwrap_err().contains("does not lie in the picture"));
    }
}

#[test]
fn a_picture_of_the_game_says_which_recording_is_missing() {
    let folder = Folder::new().unwrap();
    let to = folder.0.join("to");
    let why = make(&["overlay"], &repository(), &folder.0, &to).unwrap_err();
    assert!(why.contains(SCENES[0].recording) && why.contains("000001.png"), "{why}");
    assert!(!to.exists());
}

#[test]
fn a_saved_picture_holds_nothing_but_the_picture_and_is_not_too_large() {
    let folder = Folder::new().unwrap();
    let file = folder.0.join("overview.png");
    assert_eq!(save(&file, &grey(4, 4), false).unwrap().split(',').next(), Some("overview.png: 4 x 4"));
    let data = std::fs::read(&file).unwrap();
    let (mut at, mut parts) = (8, std::collections::BTreeSet::new());
    while at < data.len() {
        parts.insert(data[at + 4..at + 8].to_vec());
        at += 12 + u32::from_be_bytes(data[at..at + 4].try_into().unwrap()) as usize;
    }
    assert_eq!(parts, [b"IDAT", b"IEND", b"IHDR"].map(|part| part.to_vec()).into());
    assert_eq!(engine::png_files::decoded(&data), Some(grey(4, 4)));

    let mut noise = python::random::Random::new(1);
    let large = Pixels::by_rows(400, 400, |_, row| row.iter_mut().flatten().for_each(|value| *value = noise.below(256) as u8));
    let file = folder.0.join("large.png");
    assert!(save(&file, &large, false).unwrap_err().contains("show less in it"));
    assert!(!file.exists());
    save(&file, &large, true).unwrap();
}

#[test]
fn the_made_window_is_read_whole_and_only_invented_names_are_kept() {
    let folder = Folder::new().unwrap();
    let shown = hunted(&folder.0, &repository()).unwrap();
    let view: Json = shown.view().into();
    let values = view.get("values").and_then(Json::object).unwrap().iter().map(|(name, one)| (name, one.get("value").unwrap().written()));
    let mut values: Vec<(&str, String)> = values.collect();
    values.sort();
    let wanted = [
        ("character_name", "\"YourName\""),
        ("character_name_folded", "\"YourName\""),
        ("exp", "108300"),
        ("exp_percent", "33.4"),
        ("hp", "1200"),
        ("hp_max", "1500"),
        ("job", "\"Hunter\""),
        ("level", "41"),
        ("map", "\"Kerning City\""),
        ("mp", "640"),
        ("mp_max", "800"),
    ];
    assert_eq!(values, wanted.map(|(name, value)| (name, value.to_owned())));
    let plugins = view.get("plugins").and_then(Json::list).unwrap();
    for plugin in plugins {
        assert!(matches!(plugin.get("problem"), Some(Json::Null)) || plugin.get("problem").and_then(Json::text) == Some(""), "{plugin:?}");
    }
    let panel = |name: &str| plugins.iter().find(|plugin| plugin.get("name").and_then(Json::text) == Some(name)).unwrap().get("panel").unwrap().written();
    assert!(panel("market_analyzer").contains("ShopSeven's shop: 2 good and 2 bad deals"), "{}", panel("market_analyzer"));
}

#[test]
fn the_folder_holds_the_pictures_of_the_readme_alone_and_none_is_too_large() {
    let top = repository().top().to_owned();
    let readme = std::fs::read_to_string(top.join("README.md")).unwrap();
    let begins = "docs/screenshots/";
    let mut shown: Vec<String> = readme.split("src=\"").skip(1).filter_map(|rest| Some(rest.split('"').next()?.split_once(begins)?.1.strip_suffix(".png")?.to_owned())).collect();
    shown.sort();
    let files = std::fs::read_dir(top.join(begins)).unwrap().map(|one| one.unwrap().path()).filter(|file| file.extension().is_some_and(|end| end == "png"));
    let mut there: Vec<String> = Vec::new();
    for file in files {
        let name = file.file_stem().unwrap().to_string_lossy().into_owned();
        let most = if scene(&name).is_some() || name.starts_with("overlay") { LARGEST_OF_THE_GAME } else { LARGEST };
        assert!(file.metadata().unwrap().len() as usize <= most, "{name}");
        there.push(name);
    }
    there.sort();
    let mut ours: Vec<&str> = MADE.into_iter().chain(STAY).collect();
    ours.sort_unstable();
    assert_eq!(there, shown);
    assert_eq!(there, ours);
    assert!(MADE.iter().all(|name| names().contains(name)));
}

#[test]
fn a_picture_that_shows_plugins_which_cannot_be_started_is_not_written_over() {
    assert_eq!(may_be_replaced(&MADE), Ok(()));
    for name in STAY {
        assert!(may_be_replaced(&[MADE[0], name]).unwrap_err().starts_with(&format!("{name} shows plugins")));
    }
}

#[test]
fn each_picture_in_the_readme_says_what_it_shows() {
    let readme = std::fs::read_to_string(repository().top().join("README.md")).unwrap();
    let pictures: Vec<&str> = readme.split("<img").skip(1).filter_map(|rest| rest.split('>').next()).collect();
    assert!(!pictures.is_empty());
    for picture in pictures {
        let alt = picture.split_once("alt=\"").and_then(|(_, rest)| rest.split('"').next());
        assert!(alt.is_some_and(|alt| !alt.trim().is_empty()), "{picture}");
    }
}
