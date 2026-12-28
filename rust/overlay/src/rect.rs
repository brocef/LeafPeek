//! Rectangles in pixels of the game's picture.

/// Width and height of the game's picture.
pub type Size = (f64, f64);

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Rect {
    pub x: f64,
    pub y: f64,
    pub width: f64,
    pub height: f64,
}

impl Rect {
    pub const fn new(x: f64, y: f64, width: f64, height: f64) -> Self {
        Self { x, y, width, height }
    }

    pub fn right(&self) -> f64 {
        self.x + self.width
    }

    pub fn bottom(&self) -> f64 {
        self.y + self.height
    }

    /// Whether they share any area. Edges that only touch do not.
    pub fn meets(&self, other: &Self) -> bool {
        self.x < other.right() && other.x < self.right() && self.y < other.bottom() && other.y < self.bottom()
    }

    pub fn grown(&self, by: f64) -> Self {
        Self::new(self.x - by, self.y - by, self.width + 2.0 * by, self.height + 2.0 * by)
    }

    pub fn holds(&self, point: Option<(f64, f64)>) -> bool {
        point.is_some_and(|(x, y)| self.x <= x && x < self.right() && self.y <= y && y < self.bottom())
    }

    /// Moved as little as needed to lie inside the picture; its top left corner first when the picture is smaller.
    pub fn inside(&self, picture: Size) -> Self {
        let within = |at: f64, size: f64, whole: f64| f64::max(0.0, f64::min(at, whole - size));
        Self { x: within(self.x, self.width, picture.0), y: within(self.y, self.height, picture.1), ..*self }
    }

    /// The first of these that it meets.
    pub(crate) fn first_met<'a>(&self, others: impl IntoIterator<Item = &'a Self>) -> Option<&'a Self> {
        others.into_iter().find(|other| self.meets(other))
    }
}
