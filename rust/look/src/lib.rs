//! LeafPeek's look: colours, tones, type, spacing and corners, shared by the overlay and the web pages (docs/look.md). Follows `leafpeek/look/`.
//!
//! Every value comes from `leafpeek/look/look.json`, which build.rs turns into the lists of names below (`Named`, `Tone`, `Face`, `Step`,
//! `Corners`) and into constants (`BORDER`, `HIT_TARGET`, `DIMMED` and the rest). Python looks a value up by its name while it runs and fails when
//! there is none; here a wrong name does not compile.
//!
//! Sizes are as written: interface pixels, before any scale.

pub mod json;
pub mod source;

include!(concat!(env!("OUT_DIR"), "/values.rs"));

/// A colour of the look, with its opacity.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Colour {
    /// "#RRGGBB", capitals.
    pub hex: &'static str,
    pub red: u8,
    pub green: u8,
    pub blue: u8,
    pub opacity: f64,
}

impl Colour {
    pub const fn rgb(self) -> [u8; 3] {
        [self.red, self.green, self.blue]
    }
}

/// A chip's fill, and the text on it.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Chip {
    pub fill: Colour,
    pub text: Colour,
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct ToneLook {
    /// The tone's own colour, for text and marks on a surface.
    pub colour: Colour,
    /// At full strength.
    pub chip: Chip,
    /// At strength 1 and 2, for a tone on a scale, such as a deal.
    weaker: Option<[Chip; 2]>,
    /// Shown beside the colour, so that colour is never the only signal.
    pub mark: Option<&'static str>,
    /// In place of the mark, for a price against the usual one.
    pub price_mark: Option<&'static str>,
    /// Its mark is how long ago it was read ("12 s ago").
    pub shows_age: bool,
}

impl Tone {
    /// Whether the tone has strengths from 1 to 3 (`WITH_STRENGTH` in Python).
    pub const fn has_strengths(self) -> bool {
        self.look().weaker.is_some()
    }

    /// The tone's chip at a strength, 3 being the full one; None for a strength that the tone does not have, where Python's `tone` fails.
    pub const fn chip(self, strength: u8) -> Option<Chip> {
        let look = self.look();
        match (strength, look.weaker) {
            (3, _) => Some(look.chip),
            (1, Some([weak, _])) => Some(weak),
            (2, Some([_, middle])) => Some(middle),
            _ => None,
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct FaceLook {
    /// A CSS font-family list.
    pub web: &'static str,
    /// Which of the Mac's system fonts.
    pub mac: &'static str,
    /// The name of a font of Windows.
    pub windows: &'static str,
}

/// A size of type on the overlay: the font's em size and the line's height.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct StepLook {
    pub size: f64,
    pub line: f64,
    /// A CSS weight; `weight_name` gives the canvases' name for it.
    pub weight: u16,
    pub face: Face,
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct CornersLook {
    /// Top-left and bottom-right: the leaf.
    pub large: f64,
    /// Top-right and bottom-left.
    pub small: f64,
}

/// The weights that the canvases have.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum Weight {
    Regular,
    Medium,
    Semibold,
    Bold,
}

/// The canvases' weight for a CSS weight: they have no 650, so it is drawn as semibold. Follows `weight_name`.
pub const fn weight_name(weight: u16) -> Weight {
    match weight {
        700.. => Weight::Bold,
        600.. => Weight::Semibold,
        500.. => Weight::Medium,
        _ => Weight::Regular,
    }
}
