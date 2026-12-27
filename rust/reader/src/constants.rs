//! The readers' numbers by their names in Python, for the comparison with Python only: `rust/books/functions.jsonl` has each as Python has it. A picture
//! can only show a wrong number when something in it lies between the wrong and the right one.

use std::ops::Range;

use picture::{Area, Pixels};

/// A number of a constant, or a text in it.
#[derive(Debug, Clone, PartialEq)]
pub enum Part {
    Number(f64),
    Text(&'static str),
}

/// A constant's numbers and texts, one after the other as Python writes them.
pub trait Parts {
    fn add_to(&self, parts: &mut Vec<Part>);
}

macro_rules! numbers {
    ($($kind:ty),*) => {$(
        impl Parts for $kind {
            fn add_to(&self, parts: &mut Vec<Part>) {
                parts.push(Part::Number(f64::from(*self)));
            }
        }
    )*};
}
numbers!(u8, i16, i32, u32, f32, f64);

macro_rules! sizes {
    ($($kind:ty),*) => {$(
        impl Parts for $kind {
            fn add_to(&self, parts: &mut Vec<Part>) {
                parts.push(Part::Number(*self as f64));
            }
        }
    )*};
}
sizes!(usize, i64);

impl Parts for &'static str {
    fn add_to(&self, parts: &mut Vec<Part>) {
        parts.push(Part::Text(self));
    }
}

impl<T: Parts, const N: usize> Parts for [T; N] {
    fn add_to(&self, parts: &mut Vec<Part>) {
        self.iter().for_each(|one| one.add_to(parts));
    }
}

macro_rules! together {
    ($($name:ident)+) => {
        impl<$($name: Parts),+> Parts for ($($name,)+) {
            #[allow(non_snake_case)]
            fn add_to(&self, parts: &mut Vec<Part>) {
                let ($($name,)+) = self;
                $($name.add_to(parts);)+
            }
        }
    };
}
together!(A);
together!(A B);
together!(A B C);
together!(A B C D);

/// As Python's `range` or a pair: where it begins, and where it ends.
impl<T: Parts> Parts for Range<T> {
    fn add_to(&self, parts: &mut Vec<Part>) {
        self.start.add_to(parts);
        self.end.add_to(parts);
    }
}

/// As Python's pair of slices: the rows, then the columns.
impl Parts for Area {
    fn add_to(&self, parts: &mut Vec<Part>) {
        (self.top..self.top + self.height, self.left..self.left + self.width).add_to(parts);
    }
}

/// A label of the status bar as Python has it: its name, its place, its width and its height.
pub fn label(name: &'static str, x: i64, y: i64, picture: &Pixels) -> ((&'static str, i64, i64), usize, usize) {
    ((name, x, y), picture.width(), picture.height())
}

pub type Constant = (&'static str, Vec<Part>);

/// Each constant by its name in Python.
macro_rules! constants {
    ($($name:literal => $value:expr,)*) => {
        pub fn constants() -> Vec<$crate::constants::Constant> {
            vec![$(($name, {
                let mut parts = Vec::new();
                $crate::constants::Parts::add_to(&$value, &mut parts);
                parts
            })),*]
        }
    };
}
pub(crate) use constants;

mod shared {
    use picture::{ROUGH, SPACE, colours, proof::MOST, spacing::SPACES};

    super::constants! {
        "colours:LIGHT" => colours::LIGHT,
        "colours:LIGHT_MAC" => colours::LIGHT_MAC,
        "colours:NO_COLOUR" => colours::NO_COLOUR,
        "find:ROUGH" => ROUGH[0],
        "find:MOST" => MOST,
        "glyphs:SPACE" => SPACE,
        "spacing:SPACES" => SPACES,
    }
}

/// The constant of this name, or None when Rust has none.
pub fn constant(name: &str) -> Option<Vec<Part>> {
    let every = [
        shared::constants(),
        crate::before_play::constants(),
        crate::cash_shop::constants(),
        crate::change_channel::constants(),
        crate::scale::constants(),
        crate::status_bar::constants(),
        crate::shop::constants(),
        crate::shop_rows::constants(),
        crate::player_shop::constants(),
        crate::shop_bar::constants(),
        crate::slots::constants(),
        crate::pointer::constants(),
<<<<<<< HEAD
        crate::gain_messages::constants(),
        crate::minimap::constants(),
=======
        crate::inventory::constants(),
>>>>>>> origin/rust-next-ground
        crate::names::constants(),
        crate::tables::item_pictures::constants(),
        crate::tables::items::constants(),
        crate::world_channel::constants(),
    ];
    every.into_iter().flatten().find(|(one, _)| *one == name).map(|(_, parts)| parts)
}
