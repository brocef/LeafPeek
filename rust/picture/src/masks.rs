//! Masks: which pixels of a picture are something. 255 where they are, 0 elsewhere, as OpenCV has them. Any value but 0 counts as yes.

use crate::{Area, Grid, Mask, Pixels, View};

/// Where `is` says yes of a pixel.
pub fn marked<const N: usize>(picture: View<'_, N>, is: impl Fn(&[u8; N]) -> bool) -> Mask {
    let mut values = Vec::with_capacity(picture.height() * picture.width());
    for row in picture.rows() {
        values.extend(row.iter().map(|pixel| [if is(pixel) { 255 } else { 0 }]));
    }
    Pixels::new(picture.height(), picture.width(), values).unwrap_or_default()
}

/// Where each value of a pixel lies from `low` to `high`, both included: `cv2.inRange`.
pub fn in_range<const N: usize>(picture: View<'_, N>, low: [u8; N], high: [u8; N]) -> Mask {
    // `&` and not `&&`: without a jump in it, the compiler tests many pixels at once.
    marked(picture, |pixel| pixel.iter().zip(low).zip(high).fold(true, |fits, ((&value, low), high)| fits & (value >= low) & (value <= high)))
}

/// Both masks joined pixel by pixel. They have the same size; where one ends, the other is cut off.
fn joined(one: View<'_, 1>, other: View<'_, 1>, how: impl Fn(bool, bool) -> bool) -> Mask {
    let (height, width) = (one.height().min(other.height()), one.width().min(other.width()));
    let mut values = Vec::with_capacity(height * width);
    for (one, other) in one.rows().zip(other.rows()) {
        values.extend(one.iter().zip(other).map(|(a, b)| [if how(a[0] != 0, b[0] != 0) { 255 } else { 0 }]));
    }
    Pixels::new(height, width, values).unwrap_or_default()
}

/// Where both masks say yes.
pub fn both(one: View<'_, 1>, other: View<'_, 1>) -> Mask {
    joined(one, other, |a, b| a & b)
}

/// Where at least one of the masks says yes.
pub fn either(one: View<'_, 1>, other: View<'_, 1>) -> Mask {
    joined(one, other, |a, b| a | b)
}

/// Where the mask says no.
pub fn opposite(mask: View<'_, 1>) -> Mask {
    marked(mask, |value| value[0] == 0)
}

/// How many pixels say yes: `cv2.countNonZero`.
pub fn count(mask: View<'_, 1>) -> usize {
    mask.rows().map(|row| row.iter().map(|value| u32::from(value[0] != 0)).sum::<u32>() as usize).sum()
}

/// Whether any pixel says yes.
pub fn any(mask: View<'_, 1>) -> bool {
    mask.rows().any(|row| row.iter().any(|value| value[0] != 0))
}

/// Each pixel that has a yes in the `tall` x `wide` box around it: `cv2.dilate` with `np.ones((tall, wide))`. What lies outside is a no.
pub fn dilated(mask: View<'_, 1>, tall: usize, wide: usize) -> Mask {
    spread(mask, tall, wide, false)
}

/// Each pixel with nothing but yes in the `tall` x `wide` box around it: `cv2.erode` with `np.ones((tall, wide))`. `outside` says what lies
/// outside: true is OpenCV's own rule, false its `borderType=cv2.BORDER_CONSTANT, borderValue=0`.
pub fn eroded(mask: View<'_, 1>, tall: usize, wide: usize, outside: bool) -> Mask {
    opposite(spread(opposite(mask).view(), tall, wide, !outside).view())
}

/// `dilated`, where `outside` says whether there is a yes all around the mask.
fn spread(mask: View<'_, 1>, tall: usize, wide: usize, outside: bool) -> Mask {
    let (height, width) = (mask.height(), mask.width());
    let (tall, wide) = (tall.max(1), wide.max(1));
    // In a box with an even side, OpenCV's middle is the later one of the two.
    let (up, before) = (tall / 2, wide / 2);
    let edge = if outside { 255 } else { 0 };
    // First each row alone, with the outside added on both ends; then the rows of a box together.
    let mut wider = Vec::with_capacity(height);
    for row in mask.rows() {
        let mut padded = vec![edge; before];
        padded.extend(row.iter().map(|value| if value[0] != 0 { 255_u8 } else { 0 }));
        padded.resize(width + wide - 1, edge);
        let mut out = vec![0_u8; width];
        for off in 0..wide {
            out.iter_mut().zip(padded.iter().skip(off)).for_each(|(out, value)| *out |= value);
        }
        wider.push(out);
    }
    let mut values = Vec::with_capacity(height * width);
    for row in 0..height {
        let beyond = outside && (row < up || row + tall - up > height);
        let mut out = vec![[if beyond { 255 } else { 0 }]; width];
        for wide in wider.iter().take((row + tall - up).min(height)).skip(row.saturating_sub(up)) {
            out.iter_mut().zip(wide).for_each(|(out, value)| out[0] |= value);
        }
        values.append(&mut out);
    }
    Pixels::new(height, width, values).unwrap_or_default()
}

/// Each pixel that is a yes or has one directly above, below, left or right of it: `cv2.dilate` with a 3 x 3 cross.
pub fn dilated_cross(mask: View<'_, 1>) -> Mask {
    either(dilated(mask, 3, 1).view(), dilated(mask, 1, 3).view())
}

/// Which pixels touch: those side by side, or also those that share only a corner. OpenCV calls them 4 and 8.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Neighbours {
    Sides,
    Corners,
}

/// One piece of touching pixels: the box around it, and how many pixels it has.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Piece {
    pub area: Area,
    pub pixels: usize,
}

/// The pieces of a mask. A pixel's number is 0 where the mask says no, and otherwise 1 more than its piece's place in `pieces`.
#[derive(Debug, Clone, PartialEq)]
pub struct Components {
    pub numbers: Grid<u32>,
    pub pieces: Vec<Piece>,
}

/// `cv2.connectedComponentsWithStats`, with OpenCV's numbers. It numbers pieces in the order it meets them, row by row; where corners count, it goes by
/// blocks of 2 x 2 pixels, so that a piece in a row's second half can come before one that begins a row higher.
pub fn components(mask: View<'_, 1>, touching: Neighbours) -> Components {
    let corners = touching == Neighbours::Corners;
    let mut numbers = Grid::filled(mask.height(), mask.width(), 0_u32);
    // `parents`: for each number given on the way, one that turned out to be the same piece, or itself. 0 is the background.
    let (mut parents, mut above) = (vec![0_u32], vec![0_u32; mask.width() + 2]);
    for (row, pixels) in mask.rows().enumerate() {
        let mut current = vec![0_u32; mask.width() + 2]; // one more on each side, always 0
        let mut before = 0;
        for ((value, number), over) in pixels.iter().zip(current.iter_mut().skip(1)).zip(above.windows(3)) {
            if value[0] == 0 {
                before = 0;
                continue;
            }
            let &[left, middle, right] = over else { continue };
            let near = if corners { [before, left, middle, right] } else { [before, middle, 0, 0] };
            let mut mine = 0;
            for one in near.into_iter().filter(|one| *one != 0) {
                mine = if mine == 0 { root(&mut parents, one) } else { join(&mut parents, mine, one) };
            }
            if mine == 0 {
                mine = parents.len() as u32;
                parents.push(mine);
            }
            (*number, before) = (mine, mine);
        }
        numbers.row_mut(row).copy_from_slice(current.get(1..=mask.width()).unwrap_or(&[]));
        above = current;
    }
    // Each piece's box and size, and where OpenCV meets it first.
    struct Met {
        first: (usize, usize),
        top: usize,
        bottom: usize,
        left: usize,
        right: usize,
        pixels: usize,
    }
    let block = if corners { 2 } else { 1 };
    let mut met: Vec<Option<Met>> = parents.iter().map(|_| None).collect();
    for row in 0..numbers.height() {
        for (column, number) in numbers.row_mut(row).iter_mut().enumerate().filter(|(_, number)| **number != 0) {
            *number = root(&mut parents, *number);
            let first = (row / block, column / block);
            let Some(slot) = met.get_mut(*number as usize) else { continue };
            let one = slot.get_or_insert(Met { first, top: row, bottom: row, left: column, right: column, pixels: 0 });
            one.first = one.first.min(first);
            (one.bottom, one.left, one.right, one.pixels) = (row, one.left.min(column), one.right.max(column), one.pixels + 1);
        }
    }
    let mut pieces: Vec<(u32, Met)> = met.into_iter().enumerate().filter_map(|(number, one)| Some((number as u32, one?))).collect();
    pieces.sort_by_key(|(_, one)| one.first);
    let mut renamed = vec![0_u32; parents.len()];
    for (place, (number, _)) in pieces.iter().enumerate() {
        if let Some(name) = renamed.get_mut(*number as usize) {
            *name = place as u32 + 1;
        }
    }
    for row in 0..numbers.height() {
        for number in numbers.row_mut(row) {
            *number = renamed.get(*number as usize).copied().unwrap_or(0);
        }
    }
    let pieces = pieces
        .into_iter()
        .map(|(_, one)| Piece { area: Area { top: one.top, left: one.left, height: one.bottom + 1 - one.top, width: one.right + 1 - one.left }, pixels: one.pixels })
        .collect();
    Components { numbers, pieces }
}

/// The number that stands for the whole piece. What is passed on the way is pointed nearer to it.
fn root(parents: &mut [u32], mut number: u32) -> u32 {
    while let Some(&parent) = parents.get(number as usize) {
        if parent == number {
            break;
        }
        let next = parents.get(parent as usize).copied().unwrap_or(parent);
        if let Some(slot) = parents.get_mut(number as usize) {
            *slot = next;
        }
        number = parent;
    }
    number
}

/// Two numbers turned out to be one piece: the smaller one stands for both.
fn join(parents: &mut [u32], one: u32, other: u32) -> u32 {
    let (one, other) = (root(parents, one), root(parents, other));
    if let Some(slot) = parents.get_mut(one.max(other) as usize) {
        *slot = one.min(other);
    }
    one.min(other)
}
