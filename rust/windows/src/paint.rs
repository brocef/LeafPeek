//! The overlay's pictures on Windows. No call of the system stands here, so it works and is tested on any computer. Follows
//! `leafpeek/platform/win/drawing.py`, and gives the same pixels.
//!
//! A layered window is handed its whole picture with an opacity for each pixel, and with blue, green and red already multiplied by it, so that no colour
//! is ever above its opacity.
//!
//! Shapes stand in pixels of the game's picture; `scale` is pixels of the screen for one of those. They are rounded to whole pixels of the screen here and
//! nowhere else. Rounded surfaces and dots are smoothed over one pixel by how far a pixel's middle is from the edge, so their radii and widths need not be
//! whole. What is drawn later lies on top. Of overlapping buttons the first in the list lies on top, so they are painted from last to first.

use std::ops::Range;
use std::rc::Rc;

use look::{Named, Weight, weight_name};
use system::{Button, Colour, Dialog, Dot, Face, Line, Outline, Picture, RoundedBox, ScrollArea, Shape, Text};

/// Between a button's edge and its text when it has a detail, in pixels of the game's picture.
const MARGIN: f64 = 4.0;
/// Below this many pixels GDI draws Segoe UI Semibold with less ink than the regular one, so bold is taken there.
const SEMIBOLD_FROM: i32 = 14;

/// A font of GDI. GDI knows only regular and bold in a family, so Segoe UI's semibold is a family of its own; Consolas has none, and is bold.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct Font {
    family: &'static str,
    /// Whether it is the family named "… Semibold".
    semibold: bool,
    pub weight: i32,
}

impl Font {
    /// The marks that the look's fonts lack are drawn from this one. It has a regular weight only.
    pub const SYMBOLS: Self = Self { family: "Segoe UI Symbol", semibold: false, weight: 400 };

    pub const fn of(face: Face, weight: u16) -> Self {
        let family = face.look().windows;
        let (semibold, weight) = match (weight_name(weight), face) {
            (Weight::Semibold, Face::System) => (true, 600),
            (Weight::Semibold, Face::Mono) | (Weight::Bold, _) => (false, 700),
            (Weight::Medium, _) => (false, 500),
            (Weight::Regular, _) => (false, 400),
        };
        Self { family, semibold, weight }
    }

    /// What GDI is asked for at so many pixels.
    pub const fn at_size(self, size: i32) -> Self {
        if self.semibold && size < SEMIBOLD_FROM { Self { semibold: false, weight: 700, ..self } } else { self }
    }

    pub fn name(&self) -> String {
        if self.semibold { format!("{} Semibold", self.family) } else { self.family.to_owned() }
    }
}

/// How much of each pixel a text's letters cover, 0 to 255. It has `overhang` columns more than the measured width at each end.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct Cover {
    pub width: usize,
    pub values: Vec<u8>,
}

/// What GDI does for the drawing. `size` is the font's height in pixels of the screen.
pub trait Letters {
    /// Width and height.
    fn measure(&mut self, text: &str, font: Font, size: i32) -> (i32, i32);
    fn cover(&mut self, text: &str, font: Font, size: i32) -> Rc<Cover>;
}

/// A text's width in GDI is where the next letter would begin. The ink may reach past it, as the "t" does at 10 pixels, or begin before its place, as the
/// "j" does. This is more than any Latin letter of the look's fonts needs, measured from 9 to 80 pixels.
pub const fn overhang(size: i32) -> i32 {
    2 + size / 6
}

/// A font's height in pixels of the screen.
pub fn font_pixels(size: f64, scale: f64) -> i32 {
    round(size * scale).max(1)
}

/// No place or length goes further than this, in pixels. It lies far outside every screen, and leaves room to add a few of them.
const FAR: f64 = (1 << 28) as f64;

/// As Python rounds: a half goes to the even number.
fn round(value: f64) -> i32 {
    value.round_ties_even().clamp(-FAR, FAR) as i32
}

/// The width of a line or the length of a dash. A half goes up here, so that a length does not depend on whether its whole part is even.
fn whole(length: f64, scale: f64) -> i32 {
    (length * scale + 0.5).floor().clamp(1.0, FAR) as i32
}

/// A rectangle in pixels of the window; `right` and `bottom` lie outside it.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Clip {
    pub left: i32,
    pub top: i32,
    pub right: i32,
    pub bottom: i32,
}

impl Clip {
    pub const fn new(left: i32, top: i32, right: i32, bottom: i32) -> Self {
        Self { left, top, right, bottom }
    }

    pub const fn is_empty(self) -> bool {
        self.left >= self.right || self.top >= self.bottom
    }

    /// What lies in both, perhaps nothing.
    pub fn within(self, other: Self) -> Self {
        Self::new(self.left.max(other.left), self.top.max(other.top), self.right.min(other.right), self.bottom.min(other.bottom))
    }

    fn around(self, other: Self) -> Self {
        Self::new(self.left.min(other.left), self.top.min(other.top), self.right.max(other.right), self.bottom.max(other.bottom))
    }

    fn grown(self, left_and_top: i32, right_and_bottom: i32) -> Self {
        Self::new(self.left - left_and_top, self.top - left_and_top, self.right + right_and_bottom, self.bottom + right_and_bottom)
    }

    pub const fn holds(self, x: i32, y: i32) -> bool {
        self.left <= x && x < self.right && self.top <= y && y < self.bottom
    }

    const fn width(self) -> i32 {
        self.right - self.left
    }

    const fn height(self) -> i32 {
        self.bottom - self.top
    }

    fn of(x: f64, y: f64, width: f64, height: f64, scale: f64) -> Self {
        Self::new(round(x * scale), round(y * scale), round((x + width) * scale), round((y + height) * scale))
    }
}

/// The very pixels that are painted for these, so that a click is taken exactly there.
pub fn button_rect(button: &Button, scale: f64) -> Clip {
    Clip::of(button.x, button.y, button.width, button.height, scale)
}

pub fn dialog_rect(dialog: &Dialog, scale: f64) -> Clip {
    Clip::of(dialog.x, dialog.y, dialog.width, dialog.height, scale)
}

pub fn scroll_rect(area: &ScrollArea, scale: f64) -> Clip {
    Clip::of(area.x, area.y, area.width, area.height, scale)
}

/// None when it draws nothing.
fn rounded_rect(x: f64, y: f64, width: f64, height: f64, scale: f64) -> Option<Clip> {
    Some(Clip::of(x, y, width, height, scale)).filter(|rect| !rect.is_empty())
}

/// The pixels of an outline's rectangle. The line runs through its corners, so the last pixel belongs to it.
fn outline_rect(shape: &Outline, scale: f64) -> Option<Clip> {
    Some(Clip::of(shape.x, shape.y, shape.width, shape.height, scale).grown(0, 1)).filter(|rect| !rect.is_empty())
}

/// How far the squares of a line's width reach from their step to the left and up, and to the right and down.
fn reach(thickness: Option<f64>, scale: f64) -> (i32, i32) {
    let width = thickness.map_or(1, |thickness| whole(thickness, scale));
    (width / 2, width - 1 - width / 2)
}

/// The steps `0..count` along a side, one pixel each from `from` on (`way` is 1 or -1), at which it is between `low` and `high`: only those can be seen,
/// and a side can be far longer than the picture.
fn seen(count: i32, from: i32, way: i32, (low, high): (i32, i32)) -> Range<i32> {
    let (near, far) = if way > 0 { (low - from, high - from) } else { (from - high, from - low) };
    near.clamp(0, count)..(far.clamp(-1, count) + 1).min(count)
}

/// A line's steps near `area` with their numbers: one pixel for each along the longer direction, both ends among them.
fn line_steps(shape: &Line, scale: f64, area: Clip) -> impl Iterator<Item = (i32, (i32, i32))> {
    let [x1, y1, x2, y2] = [shape.x1, shape.y1, shape.x2, shape.y2].map(|value| round(value * scale));
    let (wide, high) = (x2 - x1, y2 - y1);
    let count = wide.abs().max(high.abs());
    let step = 1.0 / f64::from(count.max(1));
    let steps = if wide.abs() >= high.abs() {
        seen(count + 1, x1, if wide < 0 { -1 } else { 1 }, (area.left - 1, area.right + 1))
    } else {
        seen(count + 1, y1, high.signum(), (area.top - 1, area.bottom + 1))
    };
    steps.map(move |at| {
        let share = if at == count && count > 0 { 1.0 } else { f64::from(at) * step };
        (at, (round(f64::from(x1) + share * f64::from(wide)), round(f64::from(y1) + share * f64::from(high))))
    })
}

fn line_rect(shape: &Line, scale: f64) -> Clip {
    let [x1, y1, x2, y2] = [shape.x1, shape.y1, shape.x2, shape.y2].map(|value| round(value * scale));
    Clip::new(x1.min(x2), y1.min(y2), x1.max(x2) + 1, y1.max(y2) + 1)
}

/// An outline's pixels near `area` with their numbers, each once, clockwise from the top left corner.
fn around(rect: Clip, area: Clip) -> impl Iterator<Item = (i32, (i32, i32))> {
    let Clip { left, top, .. } = rect;
    let (right, bottom) = (rect.right - 1, rect.bottom - 1);
    let (wide, high) = (right - left, bottom - top);
    let (columns, rows) = ((area.left, area.right), (area.top, area.bottom));
    // One that is a single row or column is gone along once, up to its end
    let flat = wide == 0 || high == 0;
    let sides = if flat { [wide + i32::from(high == 0), high + i32::from(high > 0), 0, 0] } else { [wide, high, wide, high] };
    let [above, at_right, below, at_left] = sides;
    let first = seen(above, left, 1, columns).map(move |at| (at, (left + at, top)));
    let second = seen(at_right, top, 1, rows).map(move |at| (above + at, (right, top + at)));
    let third = seen(below, right, -1, columns).map(move |at| (above + at_right + at, (right - at, bottom)));
    let fourth = seen(at_left, bottom, -1, rows).map(move |at| (above + at_right + below + at, (left, bottom - at)));
    first.chain(second).chain(third).chain(fourth)
}

fn dot_rect(shape: &Dot, scale: f64) -> Option<Clip> {
    let (x, y, radius) = (shape.x * scale, shape.y * scale, shape.diameter * scale / 2.0);
    let (low, high) = (|middle: f64| round((middle - radius - 1.0).floor()), |middle: f64| round((middle + radius + 1.0).ceil()));
    (radius > 0.0).then(|| Clip::new(low(x), low(y), high(x), high(y)))
}

/// Where a text is drawn.
struct Placed {
    font: Font,
    size: i32,
    /// Its backing, which fills its line when it has one.
    rect: Clip,
    /// The top of its letters. In a line, their height as GDI measures it stands in the middle.
    letters: i32,
    height: i32,
}

fn placed(shape: &Text, scale: f64, letters: &mut dyn Letters) -> Placed {
    let (font, size) = (Font::of(shape.face, shape.weight), font_pixels(shape.size, scale));
    let (width, height) = letters.measure(&shape.text, font, size);
    let (left, top) = (round(shape.x * scale) - if shape.right { width } else { 0 }, round(shape.y * scale));
    let line = if shape.line > 0.0 { round((shape.y + shape.line) * scale) - top } else { height };
    Placed { font, size, rect: Clip::new(left, top, left + width, top + line), letters: top + half(line - height), height }
}

fn half(length: i32) -> i32 {
    round(f64::from(length) / 2.0)
}

/// The rectangle outside which a shape changes no pixel. None when it draws nothing.
pub fn bounds(shape: &Shape, scale: f64, letters: &mut dyn Letters) -> Option<Clip> {
    match shape {
        Shape::Button(button) => Some(button_rect(button, scale)),
        Shape::Dialog(dialog) => Some(dialog_rect(dialog, scale)),
        Shape::ScrollArea(area) => Some(scroll_rect(area, scale)),
        Shape::Outline(outline) => {
            let (before, after) = reach(outline.thickness, scale);
            Some(outline_rect(outline, scale)?.grown(before, after))
        }
        Shape::Line(line) => {
            let (before, after) = reach(line.thickness, scale);
            Some(line_rect(line, scale).grown(before, after))
        }
        Shape::Text(text) => {
            let Placed { size, rect, letters: top, height, .. } = placed(text, scale, letters);
            let past = if text.text.is_empty() { 0 } else { overhang(size) };
            Some(Clip::new(rect.left - past, rect.top.min(top), rect.right + past, rect.bottom.max(top + height)))
        }
        Shape::RoundedBox(shape) => rounded_rect(shape.x, shape.y, shape.width, shape.height, scale),
        Shape::Picture(shape) => rounded_rect(shape.x, shape.y, shape.width, shape.height, scale),
        Shape::Dot(dot) => dot_rect(dot, scale),
    }
}

/// Whether two shapes look alike. What a button does may be another at every drawing, and does not count.
pub fn alike(one: &Shape, other: &Shape) -> bool {
    match (one, other) {
        (Shape::Button(a), Shape::Button(b)) => {
            let place = |button: &Button| [button.x, button.y, button.width, button.height, button.size];
            place(a) == place(b) && (&a.text, &a.detail, a.face, a.weight, &a.drawn) == (&b.text, &b.detail, b.face, b.weight, &b.drawn)
        }
        (Shape::Dialog(a), Shape::Dialog(b)) => {
            let place = |dialog: &Dialog| [dialog.x, dialog.y, dialog.width, dialog.height];
            place(a) == place(b) && a.framed == b.framed && all_alike(&a.contents, &b.contents)
        }
        (Shape::ScrollArea(a), Shape::ScrollArea(b)) => [a.x, a.y, a.width, a.height] == [b.x, b.y, b.width, b.height],
        _ => one == other,
    }
}

pub fn all_alike(one: &[Shape], other: &[Shape]) -> bool {
    one.len() == other.len() && one.iter().zip(other).all(|(one, other)| alike(one, other))
}

/// The smallest rectangle round every shape that is not the same in two drawings of one window, compared place by place; None when none differs. Outside
/// it every pixel has the same shapes over it in the same order.
///
/// `kept` is where each old shape was painted, and is not measured again, since a text could come out at another size. Given back with it is where each new
/// shape stands, to be kept in its turn.
pub fn compare(old: &[Shape], kept: &[Option<Clip>], new: &[Shape], scale: f64, letters: &mut dyn Letters) -> (Option<Clip>, Vec<Option<Clip>>) {
    let mut changed: Option<Clip> = None;
    let mut rects = Vec::with_capacity(new.len());
    for at in 0..old.len().max(new.len()) {
        let (before, after, was) = (old.get(at), new.get(at), kept.get(at).copied().flatten());
        if before.zip(after).is_some_and(|(before, after)| alike(before, after)) {
            rects.push(was);
            continue;
        }
        let now = after.and_then(|shape| bounds(shape, scale, letters));
        if after.is_some() {
            rects.push(now);
        }
        for rect in [was, now].into_iter().flatten().filter(|rect| !rect.is_empty()) {
            changed = Some(changed.map_or(rect, |found| found.around(rect)));
        }
    }
    (changed, rects)
}

/// A window's picture, and where it is painted now.
pub struct Painter<'a> {
    /// Blue, green, red and opacity, row by row from the top.
    pub pixels: &'a mut [[u8; 4]],
    pub width: i32,
    pub height: i32,
    pub scale: f64,
    pub letters: &'a mut dyn Letters,
}

impl Painter<'_> {
    /// The drawing window's picture, painted anew inside `area`: every shape that takes no mouse.
    pub fn drawing(&mut self, shapes: &[Shape], area: Clip) {
        let clip = self.cleared(area);
        shapes.iter().for_each(|shape| self.shape(shape, clip));
    }

    /// The controls window's picture, painted anew inside `area`: the buttons, and the dialog over them.
    ///
    /// Windows gives a window the mouse wherever its opacity is not 0. So each pixel of a button, a dialog or a scroll area has at least 1 of 255, and all
    /// others are clear and leave the mouse to the game. While something is dragged, all have it.
    pub fn controls(&mut self, shapes: &[Shape], area: Clip, dragging: bool) {
        let clip = self.cleared(area);
        self.buttons(shapes, clip);
        if let Some(dialog) = shapes.iter().find_map(|shape| if let Shape::Dialog(dialog) = shape { Some(dialog) } else { None }) {
            let rect = dialog_rect(dialog, self.scale);
            let inside = clip.within(rect);
            if dialog.framed {
                self.panel(rect, Named::Glass, clip);
            }
            dialog.contents.iter().for_each(|shape| self.shape(shape, inside));
            self.buttons(&dialog.contents, inside);
            self.takes_mouse(inside);
        }
        for shape in shapes {
            if let Shape::ScrollArea(area) = shape {
                self.takes_mouse(clip.within(scroll_rect(area, self.scale)));
            }
        }
        if dragging {
            self.takes_mouse(clip);
        }
    }

    fn cleared(&mut self, area: Clip) -> Clip {
        let clip = area.within(Clip::new(0, 0, self.width, self.height));
        self.each(clip, |_, _, pixel| *pixel = [0; 4]);
        clip
    }

    fn takes_mouse(&mut self, area: Clip) {
        self.each(area, |_, _, pixel| {
            if pixel[3] == 0 {
                *pixel = [0, 0, 0, 1];
            }
        });
    }

    /// `area` lies inside the picture.
    fn each(&mut self, area: Clip, mut change: impl FnMut(i32, i32, &mut [u8; 4])) {
        if area.is_empty() {
            return;
        }
        let rows = self.pixels.chunks_exact_mut(self.width.max(1) as usize).zip(0..).skip(area.top as usize).take(area.height() as usize);
        for (row, y) in rows {
            for (pixel, x) in row.iter_mut().zip(0..).skip(area.left as usize).take(area.width() as usize) {
                change(x, y, pixel);
            }
        }
    }

    /// Lays a colour over the pixels of `area` as strongly as `covered` says, 0 to 1. Each part is rounded by itself, so no colour ends above its opacity.
    fn blend(&mut self, area: Clip, clip: Clip, colour: Colour, opacity: f64, covered: impl Fn(i32, i32) -> f32) {
        let over = [colour.blue, colour.green, colour.red, 255].map(f32::from);
        let opacity = opacity as f32;
        self.each(area.within(clip), |x, y, pixel| {
            let strength = covered(x, y) * opacity;
            if strength != 0.0 {
                for (value, over) in pixel.iter_mut().zip(over) {
                    *value = ((f32::from(*value) * (1.0 - strength)).round_ties_even() + (strength * over).round_ties_even()) as u8; // `as` keeps it within 0 to 255
                }
            }
        });
    }

    fn fill(&mut self, area: Clip, clip: Clip, colour: Colour, opacity: f64) {
        self.blend(area, clip, colour, opacity, |_, _| 1.0);
    }

    /// The edge of a rectangle, `width` pixels wide, inside it. In four strips that do not overlap, since the inside of a large one would cost far more
    /// than its edge.
    fn frame(&mut self, rect: Clip, width: i32, clip: Clip, colour: Colour, opacity: f64) {
        for strip in strips(rect, width) {
            self.fill(strip, clip, colour, opacity);
        }
    }

    /// A background, and a border of one pixel inside its edges.
    fn panel(&mut self, rect: Clip, background: Named, clip: Clip) {
        let (background, opacity) = named(background);
        self.fill(rect, clip, background, opacity);
        self.frame(rect, 1, clip, named(Named::Bark).0, 1.0);
    }

    /// The first ends up on top.
    fn buttons(&mut self, shapes: &[Shape], clip: Clip) {
        for shape in shapes.iter().rev() {
            if let Shape::Button(button) = shape {
                self.button(button, clip);
            }
        }
    }

    fn button(&mut self, button: &Button, clip: Clip) {
        let rect = button_rect(button, self.scale);
        let inside = clip.within(rect);
        if !button.drawn.is_empty() {
            button.drawn.iter().for_each(|shape| self.shape(shape, inside));
            return self.takes_mouse(inside);
        }
        self.panel(rect, Named::Understory, clip);
        let (font, size) = (Font::of(button.face, button.weight), font_pixels(button.size, self.scale));
        let (ink, _) = named(Named::Vellum);
        let (width, height) = self.letters.measure(&button.text, font, size);
        let top = rect.top + half(rect.height() - height);
        let margin = round(MARGIN * self.scale);
        let left = if button.detail.is_empty() { half(rect.width() - width) } else { margin };
        self.words(&button.text, (font, size), (rect.left + left, top), inside, ink, 1.0);
        if !button.detail.is_empty() {
            let (width, height) = self.letters.measure(&button.detail, font, size);
            self.words(&button.detail, (font, size), (rect.right - margin - width, rect.top + half(rect.height() - height)), inside, ink, 1.0);
        }
        self.takes_mouse(inside);
    }

    fn shape(&mut self, shape: &Shape, clip: Clip) {
        if clip.is_empty() {
            return;
        }
        match shape {
            Shape::Outline(shape) => self.outline(shape, clip),
            Shape::Line(shape) => self.line(shape, clip),
            Shape::Text(shape) => self.text(shape, clip),
            Shape::RoundedBox(shape) => self.rounded(shape, clip),
            Shape::Dot(shape) => self.dot(shape, clip),
            Shape::Picture(shape) => self.picture(shape, clip),
            Shape::Button(_) | Shape::Dialog(_) | Shape::ScrollArea(_) => {}
        }
    }

    fn outline(&mut self, shape: &Outline, clip: Clip) {
        let Some(rect) = outline_rect(shape, self.scale) else { return };
        if shape.dash == 0.0 {
            let (before, after) = reach(shape.thickness, self.scale);
            return self.frame(rect.grown(before, after), before + after + 1, clip, shape.colour, shape.opacity);
        }
        let reached = self.reached(shape.thickness, clip);
        self.steps(around(rect, reached), rect, (shape.thickness, shape.dash), clip, (shape.colour, shape.opacity));
    }

    fn line(&mut self, shape: &Line, clip: Clip) {
        let reached = self.reached(shape.thickness, clip);
        self.steps(line_steps(shape, self.scale, reached), line_rect(shape, self.scale), (shape.thickness, shape.dash), clip, (shape.colour, shape.opacity));
    }

    /// Where a step can lie whose square reaches into `clip`.
    fn reached(&self, thickness: Option<f64>, clip: Clip) -> Clip {
        let (before, after) = reach(thickness, self.scale);
        clip.grown(after + 1, before + 1)
    }

    /// A square of the line's width at each step, on for a dash's length of steps and off for as long. A pixel under several squares is laid over once.
    fn steps(&mut self, steps: impl Iterator<Item = (i32, (i32, i32))>, rect: Clip, (thickness, dash): (Option<f64>, f64), clip: Clip, (colour, opacity): (Colour, f64)) {
        let (before, after) = reach(thickness, self.scale);
        let area = rect.grown(before, after).within(clip);
        if area.is_empty() {
            return;
        }
        let across = area.width() as usize;
        let mut on = vec![false; across * area.height() as usize];
        let dash = (dash != 0.0).then(|| whole(dash, self.scale));
        for (_, (x, y)) in steps.filter(|&(at, _)| dash.is_none_or(|dash| at / dash % 2 == 0)) {
            let square = Clip::new(x - before, y - before, x + after + 1, y + after + 1).within(area);
            if square.is_empty() {
                continue;
            }
            for row in on.chunks_exact_mut(across).skip((square.top - area.top) as usize).take(square.height() as usize) {
                row.iter_mut().skip((square.left - area.left) as usize).take(square.width() as usize).for_each(|pixel| *pixel = true);
            }
        }
        self.blend(area, clip, colour, opacity, |x, y| f32::from(on.get((y - area.top) as usize * across + (x - area.left) as usize).copied().unwrap_or(false)));
    }

    /// The fill, then the border over it, inside the edge.
    fn rounded(&mut self, shape: &RoundedBox, clip: Clip) {
        let Some(rect) = rounded_rect(shape.x, shape.y, shape.width, shape.height, self.scale) else { return };
        let most = f64::from(rect.width().min(rect.height())) / 2.0;
        let surface = Surface { rect, large: (shape.large * self.scale).min(most), small: (shape.small * self.scale).min(most) };
        if let Some(fill) = shape.fill {
            let corners = surface.large.max(surface.small).ceil() as i32;
            let plain = Clip::new(rect.left + corners, rect.top, rect.right - corners, rect.bottom); // between the corners all is covered
            self.blend(rect, clip, fill, shape.opacity, |x, y| if plain.left <= x && x < plain.right { 1.0 } else { surface.covered(x, y, 0.0) });
        }
        let Some(border) = shape.border.filter(|_| shape.border_width > 0.0) else { return };
        let inset = (shape.border_width * self.scale).min(most);
        // The border lies within the corners' squares and as far from the edges as it is wide.
        for strip in strips(rect, (surface.large.max(surface.small).max(inset)).ceil() as i32) {
            self.blend(strip, clip, border, shape.border_opacity, |x, y| (surface.covered(x, y, 0.0) - surface.covered(x, y, inset)).max(0.0));
        }
    }

    /// The fill over the whole circle, then the ring over it, inside the edge.
    fn dot(&mut self, shape: &Dot, clip: Clip) {
        let Some(rect) = dot_rect(shape, self.scale) else { return };
        let (middle_x, middle_y, radius) = (shape.x * self.scale, shape.y * self.scale, shape.diameter * self.scale / 2.0);
        let inside = |x: i32, y: i32, radius: f64| {
            let (across, down) = (x as f32 + 0.5 - middle_x as f32, y as f32 + 0.5 - middle_y as f32);
            (radius as f32 - across.hypot(down) + 0.5).clamp(0.0, 1.0)
        };
        if let Some(fill) = shape.fill {
            self.blend(rect, clip, fill, shape.opacity, |x, y| inside(x, y, radius));
        }
        if let Some(ring) = shape.ring.filter(|_| shape.ring_width > 0.0) {
            let within = radius - (shape.ring_width * self.scale).min(radius);
            self.blend(rect, clip, ring, shape.opacity, |x, y| (inside(x, y, radius) - inside(x, y, within)).max(0.0));
        }
    }

    fn picture(&mut self, shape: &Picture, clip: Clip) {
        let Some(rect) = rounded_rect(shape.x, shape.y, shape.width, shape.height, self.scale) else { return };
        let area = rect.within(clip);
        if area.is_empty() {
            return;
        }
        let (pixels, opacity) = (shape.at(rect.width() as usize, rect.height() as usize), shape.opacity as f32);
        self.each(area, |x, y, pixel| {
            let over = pixels.view().pixel((y - rect.top) as usize, (x - rect.left) as usize).unwrap_or_default().map(|value| f32::from(value) * opacity);
            for (value, part) in pixel.iter_mut().zip(over) {
                *value = ((f32::from(*value) * (1.0 - over[3] / 255.0)).round_ties_even() + part.round_ties_even()) as u8;
            }
        });
    }

    /// Its backing, unless it has none, and then its letters.
    fn text(&mut self, shape: &Text, clip: Clip) {
        let Placed { font, size, rect, letters, .. } = placed(shape, self.scale, self.letters);
        if shape.backed {
            let (backing, opacity) = shape.background.map_or_else(|| named(Named::Glass), |colour| (colour, 1.0));
            self.fill(rect, clip, backing, opacity * shape.opacity);
        }
        self.words(&shape.text, (font, size), (rect.left, letters), clip, shape.colour, shape.opacity);
    }

    fn words(&mut self, text: &str, (font, size): (Font, i32), (left, top): (i32, i32), clip: Clip, colour: Colour, opacity: f64) {
        if text.is_empty() || clip.is_empty() {
            return;
        }
        let cover = self.letters.cover(text, font, size);
        let across = cover.width.max(1);
        let left = left - overhang(size);
        let area = Clip::new(left, top, left + cover.width as i32, top + (cover.values.len() / across) as i32);
        self.blend(area, clip, colour, opacity, |x, y| f32::from(cover.values.get((y - top) as usize * across + (x - left) as usize).copied().unwrap_or(0)) / 255.0);
    }
}

fn named(name: Named) -> (Colour, f64) {
    let look = name.look();
    (Colour::new(look.red, look.green, look.blue), look.opacity)
}

/// The edge of a rectangle, `width` pixels wide, in four parts that do not overlap; the whole rectangle when nothing is left inside.
fn strips(rect: Clip, width: i32) -> [Clip; 4] {
    let Clip { left, top, right, bottom } = rect;
    let upper = (top + width).min(bottom);
    let lower = (bottom - width).max(upper);
    let near = (left + width).min(right);
    let far = (right - width).max(near);
    [Clip::new(left, top, right, upper), Clip::new(left, lower, right, bottom), Clip::new(left, upper, near, lower), Clip::new(far, upper, right, lower)]
}

/// A rectangle with rounded corners, `large` at the top left and the bottom right.
struct Surface {
    rect: Clip,
    large: f64,
    small: f64,
}

impl Surface {
    /// How much of a pixel it covers when it is `inset` from each side: beside a corner by how far the pixel's middle is from the arc, and elsewhere the part
    /// of the pixel inside the edges.
    fn covered(&self, x: i32, y: i32, inset: f64) -> f32 {
        let (across, down) = (self.rect.width(), self.rect.height());
        let (x, y) = (x - self.rect.left, y - self.rect.top);
        let corners = [(x, y, self.large), (across - 1 - x, y, self.small), (across - 1 - x, down - 1 - y, self.large), (x, down - 1 - y, self.small)];
        for (x, y, radius) in corners {
            let (x, y, arc) = (x as f32 + 0.5, y as f32 + 0.5, radius as f32);
            if radius > inset && x < arc && y < arc {
                return ((radius - inset) as f32 - (arc - x).hypot(arc - y) + 0.5).clamp(0.0, 1.0);
            }
        }
        let part = |at: i32, length: i32| ((at as f32 + 1.0).min((f64::from(length) - inset) as f32) - (at as f32).max(inset as f32)).clamp(0.0, 1.0);
        part(y, down) * part(x, across)
    }
}

#[cfg(test)]
mod tests {
    use std::time::{Duration, Instant};

    use super::*;

    struct Square;

    impl Letters for Square {
        fn measure(&mut self, text: &str, _: Font, size: i32) -> (i32, i32) {
            (text.chars().count() as i32 * size, size)
        }

        fn cover(&mut self, text: &str, font: Font, size: i32) -> Rc<Cover> {
            let (width, height) = self.measure(text, font, size);
            let width = (width + 2 * overhang(size)) as usize;
            Rc::new(Cover { width, values: vec![255; width * height as usize] })
        }
    }

    /// Letters of this width each, and how often they were measured.
    struct Widths(i32, usize);

    impl Letters for Widths {
        fn measure(&mut self, text: &str, _: Font, size: i32) -> (i32, i32) {
            self.1 += 1;
            (text.chars().count() as i32 * self.0, size)
        }

        fn cover(&mut self, text: &str, font: Font, size: i32) -> Rc<Cover> {
            Square.cover(text, font, size)
        }
    }

    /// A font that changed meanwhile measures the same text wider. What has to go is what was painted then.
    #[test]
    fn what_was_painted_is_never_measured_again() {
        let mut letters = Widths(8, 0);
        let text: Shape = Text { size: 12.0, ..Text::new(200.0, 50.0, "abc") }.into();
        let outline = |width| -> Shape { Outline::new(10.0, 10.0, width, 20.0).into() };
        let old = [text.clone(), outline(30.0)];
        let (_, kept) = compare(&[], &[], &old, 1.0, &mut letters);
        letters = Widths(20, 0);
        let around = kept.iter().copied().flatten().reduce(Clip::around);
        assert_eq!((compare(&old, &kept, &[outline(30.0)], 1.0, &mut letters).0, letters.1), (around, 0));
        let (area, now) = compare(&old, &kept, &[text, outline(31.0)], 1.0, &mut letters);
        assert_eq!((now.first(), now.last(), letters.1), (kept.first(), Some(&area), 0));
        assert!(area.is_some() && kept.last() != Some(&area));
    }

    /// How many pixels are painted in a picture of 60 x 50.
    fn painted(shape: impl Into<Shape>) -> usize {
        let (mut pixels, shape) = (vec![[0; 4]; 3000], shape.into());
        let _ = bounds(&shape, 1.0, &mut Square);
        Painter { pixels: &mut pixels, width: 60, height: 50, scale: 1.0, letters: &mut Square }.drawing(&[shape], Clip::new(0, 0, 60, 50));
        pixels.iter().filter(|pixel| pixel[3] > 0).count()
    }

    #[test]
    fn what_lies_or_reaches_far_outside_is_painted_quickly_and_right() {
        let begun = Instant::now();
        for far in [1e6, 1e12, 9e15] {
            assert_eq!(painted(Outline::new(far, far, 20.0, 20.0)), 0);
            assert_eq!(painted(Outline { dash: 3.0, ..Outline::new(-far, 10.0, 3.0 * far, 2.0 * far) }), 30);
            assert_eq!(painted(Outline { dash: 1e9, ..Outline::new(-20.0, 10.0, far, far) }), 60);
            assert_eq!(painted(RoundedBox { fill: Some(Colour::GREEN), ..RoundedBox::new(-far, -far, 3.0 * far, 3.0 * far) }), 3000);
            assert_eq!(painted(Line { ..Line::new(-far, 7.0, far, 7.0) }), 60);
            assert_eq!(painted(Line { ..Line::new(9.0, far, 9.0, -far) }), 50);
            assert_eq!(painted(Line { ..Line::new(-far, -far, far, far) }), 50);
            assert_eq!(painted(Text::new(far, far, "ab")), 0);
        }
        assert!(begun.elapsed() < Duration::from_secs(2));
    }

    #[test]
    fn a_dialog_that_only_gained_or_lost_its_last_shape_is_another() {
        let dialog = |texts: &[&str]| Shape::from(Dialog::new(0.0, 0.0, 50.0, 40.0, texts.iter().map(|text| Text::new(1.0, 1.0, *text).into()).collect()));
        let (one, two) = (dialog(&["a"]), dialog(&["a", "b"]));
        assert!(!alike(&one, &two) && !alike(&two, &one) && alike(&two, &two));
    }
}
