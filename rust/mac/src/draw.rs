//! Draws the shapes with AppKit, macOS' library for windows and drawing, into whatever is being drawn into: a view of the overlay, or a picture in
//! memory. Follows the functions of `leafpeek/platform/mac/overlay.py`.
//!
//! Places are not rounded: AppKit smooths the edges. A line with a thickness or dashes runs along the same pixels as on Windows, so that both systems
//! draw the same.

use std::cell::{Cell, RefCell};
use std::collections::HashMap;
use std::ptr::{self, NonNull};

use look::{Named, Weight, weight_name};
use objc2::rc::{Retained, autoreleasepool};
use objc2::runtime::AnyObject;
use objc2::{AnyThread, class, msg_send};
use objc2_app_kit::{
    NSBackgroundColorAttributeName, NSBezierPath, NSBitmapImageRep, NSCalibratedRGBColorSpace, NSColor, NSColorSpace, NSCompositingOperation, NSFont, NSFontAttributeName,
    NSFontWeightBold, NSFontWeightMedium, NSFontWeightRegular, NSFontWeightSemibold, NSForegroundColorAttributeName, NSFrameRect, NSGraphicsContext, NSImageHintInterpolation,
    NSImageInterpolation, NSRectFill, NSStringDrawing,
};
use objc2_core_graphics::CGContext;
use objc2_foundation::{NSAttributedStringKey, NSDictionary, NSNumber, NSPoint, NSRect, NSSize, NSString};
use system::{Button, Colour, Dot, Face, Line, Outline, Picture, RoundedBox, Shape, Text};

/// Where shapes are drawn: `scale` units of the screen for one pixel of the game's picture, after moving them by (dx, dy) such pixels.
#[derive(Clone, Copy)]
pub struct Placed {
    pub scale: f64,
    pub dx: f64,
    pub dy: f64,
}

impl Placed {
    fn x(&self, x: f64) -> f64 {
        (x + self.dx) * self.scale
    }

    fn y(&self, y: f64) -> f64 {
        (y + self.dy) * self.scale
    }
}

thread_local! {
    /// The fonts in use, by face, weight and size in points. Each is made once and kept until the program ends, as in Python: macOS gives nothing for some
    /// fonts that were let go and are asked for again. There are few, one for each face, weight and size that is shown. AppKit draws on the main thread
    /// alone, so there is one such table.
    static FONTS: RefCell<HashMap<(Face, Weight, u64), Retained<NSFont>>> = RefCell::default();
    /// Whether macOS did not give something, or did not draw, since `lacked` was last asked. For the thread, since AppKit calls the drawing itself and has no
    /// use for an answer.
    static LACKED: Cell<bool> = const { Cell::new(false) };
}

/// Whether anything was missing from a drawing since this was last asked. What was drawn is then not what was wanted, and has to be drawn again.
pub fn lacked() -> bool {
    LACKED.replace(false)
}

/// None when macOS gives no font, all the same; AppKit then writes in its usual one.
fn font(face: Face, weight: u16, points: f64) -> Option<Retained<NSFont>> {
    let key = (face, weight_name(weight), points.to_bits());
    if let Some(kept) = FONTS.with_borrow(|fonts| fonts.get(&key).cloned()) {
        return Some(kept);
    }
    // SAFETY: these are constants of AppKit, set before the program starts and never changed.
    let weight = unsafe {
        match key.1 {
            Weight::Regular => NSFontWeightRegular,
            Weight::Medium => NSFontWeightMedium,
            Weight::Semibold => NSFontWeightSemibold,
            Weight::Bold => NSFontWeightBold,
        }
    };
    // SAFETY: both take two numbers and give a font. The package's own functions for them end the program when macOS gives none; asked in this way, that is
    // None.
    let made: Option<Retained<NSFont>> = unsafe {
        match face {
            Face::System => msg_send![class!(NSFont), monospacedDigitSystemFontOfSize: points, weight: weight],
            Face::Mono => msg_send![class!(NSFont), monospacedSystemFontOfSize: points, weight: weight],
        }
    };
    let Some(made) = made else {
        LACKED.set(true);
        return None;
    };
    FONTS.with_borrow_mut(|fonts| fonts.insert(key, made.clone()));
    Some(made)
}

/// How wide AppKit draws the text, in points.
pub fn width(text: &str, face: Face, weight: u16, points: f64) -> f64 {
    autoreleasepool(|_| size(&NSString::from_str(text), &attributes(font(face, weight, points).as_deref(), None, None)).width)
}

type Attributes = NSDictionary<NSAttributedStringKey, AnyObject>;

/// How a text is to look: its font, and the colours of its letters and behind them.
fn attributes(font: Option<&NSFont>, letters: Option<&NSColor>, behind: Option<&NSColor>) -> Retained<Attributes> {
    // SAFETY: these are constants of AppKit, set before the program starts and never changed.
    let (font_name, letters_name, behind_name) = unsafe { (NSFontAttributeName, NSForegroundColorAttributeName, NSBackgroundColorAttributeName) };
    let given: [(_, Option<&AnyObject>); 3] = [(font_name, font.map(AsRef::as_ref)), (letters_name, letters.map(AsRef::as_ref)), (behind_name, behind.map(AsRef::as_ref))];
    let (names, values): (Vec<_>, Vec<_>) = given.into_iter().filter_map(|(name, value)| Some((name, value?))).unzip();
    NSDictionary::from_slices(&names, &values)
}

fn size(text: &NSString, attributes: &Attributes) -> NSSize {
    // SAFETY: `attributes` made them: a font under the font's name, colours under the colours' names.
    unsafe { text.sizeWithAttributes(Some(attributes)) }
}

/// How wide and how high AppKit draws a text's letters, and how far below the text's place they begin, in points.
pub fn text_size(shape: &Text, scale: f64) -> (f64, f64, f64) {
    let font = font(shape.face, shape.weight, shape.size * scale);
    let size = size(&NSString::from_str(&shape.text), &attributes(font.as_deref(), None, None));
    (size.width, size.height, down(shape, font.as_deref(), scale))
}

/// How far below a text's place its letters begin: in a line their height is centred, and less than nothing where they are higher than it.
fn down(shape: &Text, font: Option<&NSFont>, scale: f64) -> f64 {
    if shape.line > 0.0 { (shape.line * scale - font.map_or(0.0, |font| font.ascender() - font.descender())) / 2.0 } else { 0.0 }
}

fn write(text: &NSString, x: f64, y: f64, attributes: &Attributes) {
    // SAFETY: as in `size`.
    unsafe { text.drawAtPoint_withAttributes(NSPoint::new(x, y), Some(attributes)) }
}

fn colour(colour: Colour, opacity: f64) -> Retained<NSColor> {
    let part = |part: u8| f64::from(part) / 255.0;
    NSColor::colorWithSRGBRed_green_blue_alpha(part(colour.red), part(colour.green), part(colour.blue), opacity)
}

/// A colour of LeafPeek's look, with its own opacity times `share`.
fn named(name: Named, share: f64) -> Retained<NSColor> {
    let look = name.look();
    colour(Colour::new(look.red, look.green, look.blue), look.opacity * share)
}

pub fn rect(x: f64, y: f64, width: f64, height: f64) -> NSRect {
    NSRect::new(NSPoint::new(x, y), NSSize::new(width, height))
}

/// How a line is drawn that has a thickness or dashes.
struct Stroke {
    thickness: Option<f64>,
    dash: f64,
    colour: Colour,
    opacity: f64,
}

impl Stroke {
    fn is_plain(&self) -> bool {
        self.thickness.is_none() && self.dash == 0.0
    }

    /// How far from a pixel's edge the line runs: through a pixel's middle when its width in whole pixels is odd, along the edges when it is even, as
    /// Windows lays its squares.
    fn offset(&self, scale: f64) -> f64 {
        let whole = self.thickness.map_or(1.0, |thickness| (thickness * scale + 0.5).floor().max(1.0));
        if whole % 2.0 == 0.0 { 0.0 } else { 0.5 }
    }

    /// Dashes count from the path's start. The line lies in the pixels' middle, so the pattern is moved by half a pixel, and each pixel is on or off.
    fn draw(&self, path: &NSBezierPath, scale: f64) {
        path.setLineWidth(self.thickness.map_or(1.0, |thickness| thickness * scale));
        if self.dash != 0.0 {
            let pattern = [self.dash * scale; 2];
            // SAFETY: `pattern` has the two numbers that are announced, and AppKit copies them before the call is over.
            unsafe { path.setLineDash_count_phase(pattern.as_ptr(), 2, 0.5) };
        }
        colour(self.colour, self.opacity).set();
        path.stroke();
    }
}

fn outline(shape: &Outline, at: Placed) {
    let stroke = Stroke { thickness: shape.thickness, dash: shape.dash, colour: shape.colour, opacity: shape.opacity };
    let path = NSBezierPath::bezierPath();
    let (left, top, width, height) = (at.x(shape.x), at.y(shape.y), shape.width * at.scale, shape.height * at.scale);
    if stroke.is_plain() {
        colour(shape.colour, shape.opacity).set();
        path.appendBezierPathWithRect(rect(left - 0.5, top - 0.5, width + 1.0, height + 1.0));
        return path.stroke();
    }
    // From its top left corner clockwise, along the pixels on which Windows' outline lies.
    let offset = stroke.offset(at.scale);
    let (left, top) = (left + offset, top + offset);
    let (right, bottom) = (left + width, top + height);
    path.moveToPoint(NSPoint::new(left, top));
    [(right, top), (right, bottom), (left, bottom)].into_iter().for_each(|(x, y)| path.lineToPoint(NSPoint::new(x, y)));
    path.closePath();
    stroke.draw(&path, at.scale);
}

fn line(shape: &Line, at: Placed) {
    let stroke = Stroke { thickness: shape.thickness, dash: shape.dash, colour: shape.colour, opacity: shape.opacity };
    let offset = if stroke.is_plain() { 0.0 } else { stroke.offset(at.scale) };
    let path = NSBezierPath::bezierPath();
    path.moveToPoint(NSPoint::new(at.x(shape.x1) + offset, at.y(shape.y1) + offset));
    path.lineToPoint(NSPoint::new(at.x(shape.x2) + offset, at.y(shape.y2) + offset));
    if stroke.is_plain() {
        colour(shape.colour, shape.opacity).set();
        path.stroke();
    } else {
        stroke.draw(&path, at.scale);
    }
}

/// A rectangle with `large` corners at the top left and bottom right and `small` ones at the other two, from its top edge clockwise.
fn rounded(left: f64, top: f64, width: f64, height: f64, large: f64, small: f64) -> Retained<NSBezierPath> {
    let (right, bottom) = (left + width, top + height);
    let path = NSBezierPath::bezierPath();
    path.moveToPoint(NSPoint::new(left + large, top));
    let corners = [((right, top), (right, bottom), small), ((right, bottom), (left, bottom), large), ((left, bottom), (left, top), small), ((left, top), (right, top), large)];
    for (corner, towards, radius) in corners {
        let corner = NSPoint::new(corner.0, corner.1);
        if radius > 0.0 {
            path.appendBezierPathWithArcFromPoint_toPoint_radius(corner, NSPoint::new(towards.0, towards.1), radius);
        } else {
            path.lineToPoint(corner);
        }
    }
    path.closePath();
    path
}

/// The fill, then the border inside the edge: its path lies half its width inside, with corners rounder by as much.
fn surface(shape: &RoundedBox, at: Placed) {
    let s = at.scale;
    let (left, top, width, height) = (at.x(shape.x), at.y(shape.y), shape.width * s, shape.height * s);
    if width <= 0.0 || height <= 0.0 {
        return;
    }
    let most = width.min(height) / 2.0;
    let (large, small) = ((shape.large * s).min(most), (shape.small * s).min(most));
    if let Some(fill) = shape.fill.filter(|_| shape.opacity > 0.0) {
        colour(fill, shape.opacity).set();
        rounded(left, top, width, height, large, small).fill();
    }
    if let Some(border) = shape.border.filter(|_| shape.border_width > 0.0 && shape.border_opacity > 0.0) {
        let across = (shape.border_width * s).min(most);
        let half = across / 2.0;
        let path = rounded(left + half, top + half, width - across, height - across, (large - half).max(0.0), (small - half).max(0.0));
        path.setLineWidth(across);
        colour(border, shape.border_opacity).set();
        path.stroke();
    }
}

fn dot(shape: &Dot, at: Placed) {
    let (x, y, radius) = (at.x(shape.x), at.y(shape.y), shape.diameter * at.scale / 2.0);
    if radius <= 0.0 || shape.opacity <= 0.0 {
        return;
    }
    let circle = |radius: f64| NSBezierPath::bezierPathWithOvalInRect(rect(x - radius, y - radius, 2.0 * radius, 2.0 * radius));
    if let Some(fill) = shape.fill {
        colour(fill, shape.opacity).set();
        circle(radius).fill();
    }
    if let Some(ring) = shape.ring.filter(|_| shape.ring_width > 0.0) {
        let width = (shape.ring_width * at.scale).min(radius);
        let path = circle(radius - width / 2.0);
        path.setLineWidth(width);
        colour(ring, shape.opacity).set();
        path.stroke();
    }
}

/// Lays the picture's pixels, made for the screen's own (two to a point on a Retina screen), on whole ones, so that AppKit has nothing to smooth.
fn picture(shape: &Picture, at: Placed) {
    let s = at.scale;
    let Some(context) = NSGraphicsContext::currentContext() else { return LACKED.set(true) };
    let context = context.CGContext();
    let place = CGContext::convert_rect_to_device_space(Some(&context), rect(at.x(shape.x), at.y(shape.y), shape.width * s, shape.height * s));
    let whole = |edge: f64| (edge + 0.5).floor();
    let (left, top) = (whole(place.origin.x), whole(place.origin.y));
    let (columns, rows) = (whole(place.origin.x + place.size.width) - left, whole(place.origin.y + place.size.height) - top);
    if columns <= 0.0 || rows <= 0.0 || shape.opacity <= 0.0 {
        return;
    }
    let Some(image) = bitmap(&shape.at(columns as usize, rows as usize)) else { return LACKED.set(true) };
    let to = CGContext::convert_rect_to_user_space(Some(&context), rect(left, top, columns, rows));
    // SAFETY: a constant of AppKit, set before the program starts and never changed.
    let interpolation = unsafe { NSImageHintInterpolation };
    let none = NSNumber::new_usize(NSImageInterpolation::None.0);
    let hints = NSDictionary::from_slices(&[interpolation], &[none.as_ref() as &AnyObject]);
    // SAFETY: the one hint is a number under the name of the interpolation, as AppKit wants it.
    let drew = unsafe {
        image.drawInRect_fromRect_operation_fraction_respectFlipped_hints(to, rect(0.0, 0.0, 0.0, 0.0), NSCompositingOperation::SourceOver, shape.opacity, true, Some(&hints))
    };
    if !drew {
        LACKED.set(true);
    }
}

/// AppKit's picture of these pixels, in the colours' space of everything else that is drawn.
fn bitmap(pixels: &picture::Pixels<4>) -> Option<Retained<NSBitmapImageRep>> {
    let (rows, columns) = (pixels.height(), pixels.width());
    // SAFETY: a constant of AppKit, set before the program starts and never changed.
    let space = unsafe { NSCalibratedRGBColorSpace };
    let image = empty_bitmap(rows, columns, space, 4 * columns)?;
    let to = NonNull::new(image.bitmapData())?;
    // SAFETY: AppKit made room for `rows` rows of 4 x `columns` bytes, as asked for just now. Nobody else has the picture yet, and the slice is gone before
    // it is used further.
    let bytes = unsafe { std::slice::from_raw_parts_mut(to.as_ptr(), 4 * columns * rows) };
    for (into, &[blue, green, red, opacity]) in bytes.as_chunks_mut::<4>().0.iter_mut().zip(pixels.view().rows().flatten()) {
        *into = [red, green, blue, opacity];
    }
    image.bitmapImageRepByRetaggingWithColorSpace(&NSColorSpace::sRGBColorSpace())
}

/// Room for a picture with red, green, blue and opacity, 8 bits each; `bytes_per_row` 0 lets AppKit choose.
pub fn empty_bitmap(rows: usize, columns: usize, space: &NSString, bytes_per_row: usize) -> Option<Retained<NSBitmapImageRep>> {
    let bits = if bytes_per_row == 0 { 0 } else { 32 };
    // SAFETY: without planes (null) AppKit makes the room itself.
    unsafe {
        NSBitmapImageRep::initWithBitmapDataPlanes_pixelsWide_pixelsHigh_bitsPerSample_samplesPerPixel_hasAlpha_isPlanar_colorSpaceName_bytesPerRow_bitsPerPixel(
            NSBitmapImageRep::alloc(),
            ptr::null_mut(),
            columns as isize,
            rows as isize,
            8,
            4,
            true,
            false,
            space,
            bytes_per_row as isize,
            bits,
        )
    }
}

fn text(shape: &Text, at: Placed) {
    let s = at.scale;
    let font = font(shape.face, shape.weight, shape.size * s);
    let backing = shape.backed.then(|| shape.background.map_or_else(|| named(Named::Glass, shape.opacity), |background| colour(background, shape.opacity)));
    let letters = colour(shape.colour, shape.opacity);
    let looks = attributes(font.as_deref(), Some(&letters), backing.as_deref().filter(|_| shape.line <= 0.0));
    let words = NSString::from_str(&shape.text);
    let width = size(&words, &looks).width;
    let (left, mut top) = (at.x(shape.x) - if shape.right { width } else { 0.0 }, at.y(shape.y));
    if shape.line > 0.0 {
        // The backing fills the line
        let line = shape.line * s;
        if let Some(backing) = backing {
            backing.set();
            NSBezierPath::fillRect(rect(left, top, width, line));
        }
    }
    top += down(shape, font.as_deref(), s);
    write(&words, left, top, &looks);
}

/// Draws a shape. Buttons, dialogs and scroll areas are windows of their own, so nothing is drawn for them here.
pub fn draw(shape: &Shape, at: Placed) {
    match shape {
        Shape::Outline(shape) => outline(shape, at),
        Shape::Line(shape) => line(shape, at),
        Shape::Text(shape) => text(shape, at),
        Shape::RoundedBox(shape) => surface(shape, at),
        Shape::Dot(shape) => dot(shape, at),
        Shape::Picture(shape) => picture(shape, at),
        Shape::Button(_) | Shape::Dialog(_) | Shape::ScrollArea(_) => {}
    }
}

/// The background and border that a dialog has, and a button without shapes of its own.
fn frame(area: NSRect, ground: Named) {
    named(ground, 1.0).set();
    NSRectFill(area);
    let bark = Named::Bark.look();
    colour(Colour::new(bark.red, bark.green, bark.blue), 1.0).set();
    NSFrameRect(area);
}

pub fn dialog_frame(area: NSRect) {
    frame(area, Named::Glass);
}

/// A button, moved to the corner of its own window: its shapes, or its background, border and text.
pub fn button(button: Option<&Button>, area: NSRect, scale: f64) {
    if let Some(button) = button.filter(|button| !button.drawn.is_empty()) {
        let at = Placed { scale, dx: -button.x, dy: -button.y };
        return button.drawn.iter().for_each(|shape| draw(shape, at));
    }
    frame(area, Named::Understory);
    let Some(button) = button else { return };
    let vellum = Named::Vellum.look();
    let letters = colour(Colour::new(vellum.red, vellum.green, vellum.blue), 1.0);
    let looks = attributes(font(button.face, button.weight, button.size * scale).as_deref(), Some(&letters), None);
    let (width, height) = (area.size.width, area.size.height);
    let words = NSString::from_str(&button.text);
    let taken = size(&words, &looks);
    if button.detail.is_empty() {
        return write(&words, (width - taken.width) / 2.0, (height - taken.height) / 2.0, &looks);
    }
    let margin = 4.0 * scale;
    write(&words, margin, (height - taken.height) / 2.0, &looks);
    let detail = NSString::from_str(&button.detail);
    let taken = size(&detail, &looks);
    write(&detail, width - margin - taken.width, (height - taken.height) / 2.0, &looks);
}

#[cfg(test)]
mod tests {
    use std::sync::Arc;

    use super::*;

    #[test]
    fn a_picture_with_no_place_to_draw_is_noted_until_somebody_asks() {
        let at = Placed { scale: 1.0, dx: 0.0, dy: 0.0 };
        let shape = Picture::new(0.0, 0.0, 1.0, 1.0, Arc::new(picture::Pixels::by_rows(1, 1, |_, _| ())));
        assert!(!lacked());
        assert!(font(Face::Mono, 500, 12.0).is_some() && !lacked());
        draw(&shape.into(), at); // nothing is being drawn into on this thread
        assert!(lacked());
        assert!(!lacked());
    }
}
