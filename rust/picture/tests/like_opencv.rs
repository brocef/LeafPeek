//! The operations against answers that OpenCV and NumPy gave to the same small pictures. Blurring and enlarging were asked of the OpenCV 4.11.0 that
//! runs in a browser; the one on a Mac rounds them in another way. All else is the same in both.

use leafpeek_picture::{
    Bits, Counted, Grid, Mask, Neighbours, Pixels, Shape, Test, best_match, best_match_from, blurred, components, dilated, dilated_cross, eroded, every_other, grey, halved,
    in_range, matched, mean, median, opposite, order, percentile, places_holding, places_within, resized, resized_doubles,
};

type Outcome = Result<(), &'static str>;

/// A picture with values that repeat nowhere soon.
fn made(height: usize, width: usize) -> Pixels {
    Pixels::by_rows(height, width, |row, into| {
        for (column, pixel) in into.iter_mut().enumerate() {
            *pixel = [0, 1, 2].map(|colour| (row * row * 31 + column * 47 + row * column * 13 + colour * 85) as u8);
        }
    })
}

/// A mask from rows of `#` and `.`.
fn mask(rows: &[&str]) -> Mask {
    Pixels::by_rows(rows.len(), rows.first().map_or(0, |row| row.len()), |row, into| {
        into.iter_mut().zip(rows.get(row).unwrap_or(&"").bytes()).for_each(|(into, letter)| *into = [if letter == b'#' { 255 } else { 0 }]);
    })
}

fn first_colour(picture: &Pixels) -> Vec<Vec<u8>> {
    picture.view().rows().map(|row| row.iter().map(|pixel| pixel[0]).collect()).collect()
}

#[test]
fn grey_and_half_the_size() {
    let picture = made(3, 4);
    assert_eq!(grey(picture.view()).view().rows().flatten().flatten().copied().collect::<Vec<_>>(), [101, 148, 118, 165, 132, 115, 175, 85, 148, 71, 115, 111]);
    // The third row has no partner, so it is left out.
    assert_eq!(halved(picture.view()), Pixels::by_rows(1, 2, |_, into| into.copy_from_slice(&[[42, 127, 148], [149, 170, 63]])));
    assert_eq!(first_colour(&every_other(picture.view())), [[0, 94], [124, 14]]);
}

#[test]
fn another_size() -> Outcome {
    let picture = made(3, 4);
    assert_eq!(first_colour(&resized(picture.view(), 4, 5)), [[0, 33, 70, 108, 141], [19, 58, 102, 146, 185], [66, 111, 115, 119, 164], [124, 175, 105, 36, 87]]);
    assert_eq!(first_colour(&resized(picture.view(), 2, 3)), [[16, 83, 150], [112, 109, 106]]);
    assert_eq!(resized(picture.view(), 3, 4), picture);
    let layer = Grid::new(2, 2, vec![1.0, 9.0, -4.0, 30.0]).ok_or("size")?;
    let twice = [1.0, 3.0, 7.0, 9.0, -0.25, 3.375, 10.625, 14.25, -2.75, 4.125, 17.875, 24.75, -4.0, 4.5, 21.5, 30.0];
    assert_eq!(resized_doubles(&layer, 4, 4).values(), twice);
    Ok(())
}

#[test]
fn blurred_to_the_last_bit() {
    let picture = made(4, 5);
    let picture = Grid::made(4, 5, |row, column| picture.view().pixel(row, column).unwrap_or_default().map(f32::from));
    let second_row = |sigma: f64| blurred(&picture, sigma).row(1).iter().map(|pixel| pixel[0].to_bits()).collect::<Vec<_>>();
    assert_eq!(second_row(0.55), [0x4261_42c0, 0x42bd_8e8e, 0x4300_f12a, 0x431e_6575, 0x42bb_69ce]);
    assert_eq!(second_row(0.8), [0x4297_2206, 0x42ba_f99a, 0x42eb_dd47, 0x4304_0df0, 0x42f7_a1a5]);
}

#[test]
fn a_small_picture_in_a_larger_one() -> Outcome {
    let large = made(5, 6);
    let small = large.view().cut(leafpeek_picture::Area { top: 1, left: 2, height: 3, width: 3 });
    let expected = [
        [-0.014_265_717, 0.109_534_085, -0.252_586_2, -0.092_317_85],
        [-0.545_161_1, -0.203_440_17, 1.0, -0.149_574_22],
        [0.656_850_1, -0.451_102_35, 0.093_499_62, -0.043_643_88_f32],
    ];
    for (row, expected) in matched(large.view(), small).rows().zip(expected) {
        assert!(row.iter().zip(expected).all(|(score, expected)| (score - expected).abs() < 1e-6), "{row:?} is not {expected:?}");
    }
    let best = best_match(large.view(), small).ok_or("it fits in")?;
    assert_eq!((best.score, best.row, best.column), (1.0, 1, 2));
    assert_eq!(best_match(small, large.view()), None);
    // The next best place has a score of 0.66, so a limit of 1 leaves only this one, and a place in black gives none.
    assert_eq!((best_match_from(large.view(), small, 1.0), best_match_from(large.view(), small, 0.1)), (Some(best), Some(best)));
    let elsewhere = large.view().cut(leafpeek_picture::Area { top: 2, left: 0, height: 3, width: 6 });
    assert_eq!((best_match_from(elsewhere, small, 0.6), best_match_from(elsewhere, small, 0.7)), (best_match(elsewhere, small), None));
    assert_eq!(best_match_from(Pixels::<3>::by_rows(9, 9, |_, _| ()).view(), small, 0.1), None);
    // A place of one colour has no contrast to compare, and a small picture of one colour fits everywhere.
    let plain = Pixels::by_rows(5, 6, |_, into| into.fill([7, 80, 200]));
    assert!(matched(plain.view(), small).values().iter().all(|score| *score == 0.0));
    assert!(matched(large.view(), plain.view().cut(small.area())).values().iter().all(|score| *score == 1.0));
    Ok(())
}

#[test]
fn masks_grow_and_shrink() {
    let one = mask(&["......", "...#..", "......", "......"]);
    assert_eq!(dilated(one.view(), 2, 3), mask(&["......", "..###.", "..###.", "......"]));
    assert_eq!(dilated(one.view(), 3, 5), mask(&[".#####", ".#####", ".#####", "......"]));
    assert_eq!(dilated_cross(one.view()), mask(&["...#..", "..###.", "...#..", "......"]));
    let hole = opposite(one.view());
    assert_eq!(eroded(hole.view(), 3, 5, true), mask(&["#.....", "#.....", "#.....", "######"]));
    assert_eq!(eroded(hole.view(), 3, 3, false), mask(&["......", ".#....", ".#....", "......"]));
    assert_eq!(in_range(made(1, 3).view(), [0, 85, 170], [47, 132, 217]), mask(&["##."]));
}

#[test]
fn pieces_have_opencvs_numbers() {
    let picture = mask(&["..#..##", "#....#.", "##.#...", "....#.#"]);
    let sides = components(picture.view(), Neighbours::Sides);
    assert_eq!(sides.numbers.values(), [0, 0, 1, 0, 0, 2, 2, 3, 0, 0, 0, 0, 2, 0, 3, 3, 0, 4, 0, 0, 0, 0, 0, 0, 0, 5, 0, 6]);
    let corners = components(picture.view(), Neighbours::Corners);
    // The piece on the left begins a row lower than the one in the middle, but in an earlier block of 2 x 2.
    assert_eq!(corners.numbers.values(), [0, 0, 2, 0, 0, 3, 3, 1, 0, 0, 0, 0, 3, 0, 1, 1, 0, 4, 0, 0, 0, 0, 0, 0, 0, 4, 0, 5]);
    let boxes: Vec<_> = corners.pieces.iter().map(|piece| (piece.area.left, piece.area.top, piece.area.width, piece.area.height, piece.pixels)).collect();
    assert_eq!(boxes, [(0, 1, 2, 2, 3), (2, 0, 1, 1, 1), (5, 0, 2, 2, 3), (3, 2, 2, 2, 2), (6, 3, 1, 1, 1)]);
}

#[test]
fn numbers_as_numpy_gives_them() -> Outcome {
    let values: Vec<f64> = (0..300).map(|i| f64::from(i * i * 7 % 101) / 3.0).collect();
    // Added one after the other, the last digit would be a 4.
    assert_eq!(mean(&values).map(f64::to_bits), Some(0x4030_b975_30ec_a865));
    let (few, more) = (values.get(..19).ok_or("19")?, values.get(..20).ok_or("20")?);
    assert_eq!(percentile(few, 5.0).map(f64::to_bits), Some(0x3fec_cccc_cccc_cccd));
    assert_eq!(percentile(few, 10.0).map(f64::to_bits), Some(0x4000_8888_8888_8889));
    assert_eq!((median(more), median(&[]), mean(&[]), percentile(&[], 5.0)), (Some(16.0), None, None, None));
    assert_eq!(order(&[3, 1, 3, 1, 2]), [1, 3, 4, 0, 2]);
    Ok(())
}

#[test]
fn a_shape_is_found_also_where_it_is_cut_off() {
    // A shape of 3 x 3 pixels without its middle, once whole and once cut off by the left edge.
    let shape = Shape::new(mask(&["###", "#.#", "###"]).view());
    let picture = mask(&["........", "#..###..", "#..#.#..", "#..###..", "........"]);
    let bits = Bits::new(picture.view());
    assert_eq!(bits.places(), (36, 39));
    assert_eq!((shape.pixels(), shape.inside((5, 8), 32, 34), shape.inside((5, 8), 32, 29), shape.inside((5, 8), 0, 0)), (8, 8, 3, 0));
    let test = Test { mask: &bits, held: &bits.held(), shape: &shape, share: 1.0, least: 3 };
    assert_eq!(places_holding([test]), [Counted { row: 32, column: 29, counts: [3] }, Counted { row: 32, column: 34, counts: [8] }]);
    assert_eq!((bits.count(&shape, 32, 34), bits.count(&shape, 32, 35), bits.count(&shape, 99, 0)), (8, 4, 0));
}

#[test]
fn places_in_some_rows_and_columns_are_those_of_the_full_list() {
    let small = Shape::new(mask(&["####", "#..#", "####"]).view());
    // One with pixels in the last row of the largest square. They are the first to leave the area, and enough others stay in it
    let largest = Mask::by_rows(32, 32, |row, into| {
        into.iter_mut().enumerate().for_each(|(column, pixel)| *pixel = [u8::from(matches!((row, column), (0, 0) | (9, 4) | (20, 8) | (31, 5 | 31)))]);
    });
    // Most pixels are set, so that places pass over every side and inside
    let picture = Mask::by_rows(45, 50, |row, into| into.iter_mut().enumerate().for_each(|(column, pixel)| *pixel = [u8::from((row * 7 + column * 5) % 11 != 0)]));
    let bits = Bits::new(picture.view());
    let held = bits.held();
    for shape in [&small, &Shape::new(largest.view())] {
        let test = Test { mask: &bits, held: &held, shape, share: 1.0, least: 2 };
        let full: Vec<_> = places_holding([test]).iter().map(|place| (place.row, place.column)).collect();
        for (rows, columns) in [(0..31, 0..999), (31..999, 0..999), (31..45, 0..31), (31..45, 31..999), (40..60, 20..70), (0..999, 0..999), (50..50, 0..9), (99..999, 99..999)] {
            let wanted: Vec<_> = full.iter().copied().filter(|(row, column)| rows.contains(row) && columns.contains(column)).collect();
            assert_eq!(places_within(test, rows.clone(), columns.clone()), wanted, "{rows:?}, {columns:?}");
            assert!(wanted.len() > 10 || rows.start >= 50, "{rows:?}, {columns:?}");
        }
    }
}
