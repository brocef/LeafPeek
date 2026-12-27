//! Choosing which recorded pictures to label. Follows `leafpeek/frames/sampling.py`.
//!
//! `distinct` keeps a picture when its lowest eighth, where the status bar lies, differs from that of the last one kept by more than a limit: how far
//! the values are apart on average, on the scale from 0 to 255. So a player who stands still gives one sample, and not hundreds that are almost alike.

use picture::{Area, Pixels, View};

pub const DEFAULT_THRESHOLD: f64 = 4.0;

/// The rows in which the status bar lies.
pub fn bottom_eighth(pixels: &Pixels) -> View<'_> {
    let height = (pixels.height() / 8).max(1);
    pixels.view().cut(Area { top: pixels.height().saturating_sub(height), left: 0, height, width: pixels.width() })
}

/// The rule by which pictures are chosen. Follows `make`, `All` and `Distinct`.
#[derive(Debug, Clone)]
pub enum Sampler {
    All,
    Distinct { threshold: f64, last: Option<Pixels> },
}

impl Sampler {
    /// Any rule but "distinct" keeps everything.
    pub fn new(rule: &str, threshold: f64) -> Self {
        if rule == "distinct" { Self::Distinct { threshold, last: None } } else { Self::All }
    }

    /// Whether this picture, the next one, is kept.
    pub fn offer(&mut self, pixels: &Pixels) -> bool {
        let Self::Distinct { threshold, last } = self else { return true };
        let part = bottom_eighth(pixels);
        if last.as_ref().is_some_and(|last| (last.height(), last.width()) == (part.height(), part.width()) && apart(last.view(), part) <= *threshold) {
            return false;
        }
        *last = Some(part.copied());
        true
    }
}

/// How far the values are apart on average.
fn apart(one: View, other: View) -> f64 {
    let values = |view: View| view.height() * view.width() * 3;
    let rows = one.rows().zip(other.rows());
    let total: u64 = rows.map(|(one, other)| one.as_flattened().iter().zip(other.as_flattened()).map(|(one, other)| u64::from(one.abs_diff(*other))).sum::<u64>()).sum();
    total as f64 / values(one) as f64
}
