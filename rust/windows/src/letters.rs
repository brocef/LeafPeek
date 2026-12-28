//! Letters from GDI, Windows' library for drawing, and pictures in memory that GDI and LeafPeek share. Everything here is done in memory: no window is
//! touched. Follows `GdiText` and `Surface` in `leafpeek/platform/win/overlay.py`.

use std::collections::HashMap;
use std::rc::Rc;

use windows::Win32::Foundation::{COLORREF, SIZE};
use windows::Win32::Graphics::Gdi::{
    ANTIALIASED_QUALITY, BITMAPINFO, BITMAPINFOHEADER, CLIP_DEFAULT_PRECIS, CreateCompatibleDC, CreateDIBSection, CreateFontW, DEFAULT_CHARSET, DIB_RGB_COLORS, DeleteDC,
    DeleteObject, GDI_ERROR, GGI_MARK_NONEXISTING_GLYPHS, GdiFlush, GetGlyphIndicesW, GetTextExtentPoint32W, GetTextMetricsW, HBITMAP, HDC, HFONT, OUT_DEFAULT_PRECIS,
    SelectObject, SetBkMode, SetTextColor, TEXTMETRICW, TRANSPARENT, TextOutW,
};
use windows::core::{HSTRING, PCWSTR};

use crate::paint::{Cover, Font, Letters, overhang};

/// How many texts are kept with their letters and places, so that an unchanged text is not measured and drawn again at every drawing.
const KEPT: usize = 2000;
const WHITE: COLORREF = COLORREF(0x00FF_FFFF);

/// A picture in memory: blue, green, red and opacity, from the top. GDI draws into it, and its pixels can be read and written.
pub struct Bitmap {
    dc: HDC,
    bitmap: HBITMAP,
    bits: *mut [u8; 4],
    /// Never changed, since `pixels` takes its length from them.
    width: i32,
    height: i32,
}

impl Bitmap {
    /// A clear one, or an error when Windows has no room for it.
    pub fn new(width: i32, height: i32) -> Result<Self, String> {
        let refused = || format!("Windows refused a picture of {width} x {height}");
        if width <= 0 || height <= 0 {
            return Err(refused());
        }
        let header = BITMAPINFOHEADER {
            biSize: size_of::<BITMAPINFOHEADER>() as u32,
            biWidth: width,
            biHeight: -height, // from the top
            biPlanes: 1,
            biBitCount: 32,
            ..BITMAPINFOHEADER::default()
        };
        let mut bits = std::ptr::null_mut();
        // SAFETY: the description lives until the call is over, and Windows writes one address into `bits`. What was made is given back below or in `drop`.
        unsafe {
            let dc = CreateCompatibleDC(None);
            let made = CreateDIBSection(Some(dc), &BITMAPINFO { bmiHeader: header, ..BITMAPINFO::default() }, DIB_RGB_COLORS, &mut bits, None, 0);
            let Ok(bitmap) = made.as_ref().copied().map_err(|_| ()) else {
                let _ = DeleteDC(dc);
                return Err(refused());
            };
            let found = Self { dc, bitmap, bits: bits.cast(), width, height };
            if bits.is_null() || SelectObject(dc, bitmap.into()).is_invalid() { Err(refused()) } else { Ok(found) }
        }
    }

    pub fn width(&self) -> i32 {
        self.width
    }

    pub fn height(&self) -> i32 {
        self.height
    }

    pub fn dc(&self) -> HDC {
        self.dc
    }

    pub fn pixels(&mut self) -> &mut [[u8; 4]] {
        // SAFETY: Windows gave room for this many pixels of four bytes, which lives as long as the bitmap. It is lent to one at a time, and GDI, which may
        // still have something to draw, is first told to finish.
        unsafe {
            let _ = GdiFlush();
            std::slice::from_raw_parts_mut(self.bits, self.width as usize * self.height as usize)
        }
    }
}

impl Drop for Bitmap {
    fn drop(&mut self) {
        // SAFETY: both were made in `new` and are used by nobody any more. A bitmap goes away only when no drawing context has it, so the context goes first.
        unsafe {
            let _ = DeleteDC(self.dc);
            let _ = DeleteObject(self.bitmap.into());
        }
    }
}

/// A part of a text, all of it from one font, and its top left corner in the text.
struct Run {
    letters: Vec<u16>,
    font: Font,
    x: i32,
    y: i32,
}

#[derive(Default)]
struct Layout {
    width: i32,
    height: i32,
    runs: Vec<Run>,
}

type Key = (String, Font, i32);

/// Text is drawn white on black with grey edges, and not with Windows' coloured ones, which look wrong on a clear window. How white a pixel is says how
/// much of it is covered.
///
/// A letter that the font lacks and Segoe UI Symbol has is taken from there, on the same line: the look's marks. Every other letter is left to GDI, which
/// finds Korean and Chinese ones in other fonts by itself.
pub struct GdiLetters {
    dc: HDC,
    fonts: HashMap<(Font, i32), HFONT>,
    layouts: HashMap<Key, Rc<Layout>>,
    covers: HashMap<Key, Rc<Cover>>,
    /// What Windows refused since it was asked last. What came of it is not kept.
    failure: Option<String>,
}

impl GdiLetters {
    pub fn new() -> Result<Self, String> {
        // SAFETY: it takes no memory of ours, and `drop` gives it back.
        let dc = unsafe { CreateCompatibleDC(None) };
        if dc.is_invalid() {
            Err("Windows refused a drawing context for text".to_owned())
        } else {
            Ok(Self { dc, fonts: HashMap::new(), layouts: HashMap::new(), covers: HashMap::new(), failure: None })
        }
    }

    /// What went wrong since the last time that this was asked. Sizes and letters given meanwhile may be wrong.
    pub fn failed(&mut self) -> Option<String> {
        self.failure.take()
    }

    fn fails(&mut self, what: &str) {
        self.failure.get_or_insert_with(|| format!("Windows refused {what}"));
    }

    /// Selects a font. When Windows gives none, the one before it stays.
    fn select(&mut self, dc: HDC, font: Font, size: i32) {
        let font = font.at_size(size);
        let made = *self.fonts.entry((font, size)).or_insert_with(|| {
            // SAFETY: the name lives until the call is over.
            unsafe {
                CreateFontW(-size, 0, 0, 0, font.weight, 0, 0, 0, DEFAULT_CHARSET, OUT_DEFAULT_PRECIS, CLIP_DEFAULT_PRECIS, ANTIALIASED_QUALITY, 0, &HSTRING::from(font.name()))
            }
        });
        if made.is_invalid() {
            self.fonts.remove(&(font, size));
        }
        // SAFETY: both were made here and still exist.
        if made.is_invalid() || unsafe { SelectObject(dc, made.into()) }.is_invalid() {
            self.fails("a font");
        }
    }

    /// Letter by letter, whether the selected font has it. Where Windows cannot say, each is `unknown`.
    fn has(&self, text: &str, unknown: bool) -> Vec<bool> {
        let units: Vec<u16> = text.encode_utf16().collect();
        let mut found = vec![0_u16; units.len()];
        // SAFETY: there are as many places as letters, which is the number that it is told.
        let told = unsafe { GetGlyphIndicesW(self.dc, PCWSTR(units.as_ptr()), units.len() as i32, found.as_mut_ptr(), GGI_MARK_NONEXISTING_GLYPHS) };
        if told == GDI_ERROR as u32 {
            return vec![unknown; text.chars().count()];
        }
        let mut found = found.into_iter();
        text.chars().map(|letter| found.by_ref().take(letter.len_utf16()).filter(|&glyph| glyph == u16::MAX).count() == 0).collect()
    }

    /// The text cut into parts of one font each.
    fn runs(&mut self, text: &str, font: Font, size: i32) -> Vec<(String, Font)> {
        self.select(self.dc, font, size);
        let own = self.has(text, true);
        if own.iter().all(|&has| has) {
            return vec![(text.to_owned(), font)];
        }
        self.select(self.dc, Font::SYMBOLS, size);
        let symbols = self.has(text, false);
        let mut runs: Vec<(String, Font)> = Vec::new();
        for ((letter, own), symbol) in text.chars().zip(own).zip(symbols) {
            let used = if !own && symbol { Font::SYMBOLS } else { font };
            match runs.last_mut().filter(|(_, last)| *last == used) {
                Some((letters, _)) => letters.push(letter),
                None => runs.push((letter.to_string(), used)),
            }
        }
        runs
    }

    fn layout(&mut self, text: &str, font: Font, size: i32) -> Rc<Layout> {
        let key = (text.to_owned(), font, size);
        if let Some(kept) = self.layouts.get(&key) {
            return kept.clone();
        }
        if text.is_empty() {
            return Rc::default();
        }
        let (mut runs, mut width, mut above, mut below) = (Vec::new(), 0, 0, 0);
        for (letters, font) in self.runs(text, font, size) {
            self.select(self.dc, font, size);
            let letters: Vec<u16> = letters.encode_utf16().collect();
            let (mut extent, mut font_size) = (SIZE::default(), TEXTMETRICW::default());
            // SAFETY: each writes one value of its own kind into a place that lives until the call is over.
            let measured = unsafe { GetTextExtentPoint32W(self.dc, &letters, &mut extent).as_bool() && GetTextMetricsW(self.dc, &mut font_size).as_bool() };
            if !measured {
                self.fails("to measure a text");
            }
            runs.push(Run { letters, font, x: width, y: font_size.tmAscent }); // the line that the letters stand on, for now
            (width, above, below) = (width + extent.cx, above.max(font_size.tmAscent), below.max(font_size.tmDescent));
        }
        runs.iter_mut().for_each(|run| run.y = above - run.y);
        let made = Rc::new(Layout { width, height: above + below, runs });
        if self.failure.is_none() {
            if self.layouts.len() >= KEPT {
                self.layouts.clear();
            }
            self.layouts.insert(key, made.clone());
        }
        made
    }

    fn drawn(&mut self, layout: &Layout, size: i32) -> Option<Cover> {
        if layout.width <= 0 {
            return None;
        }
        let past = overhang(size);
        let made = Bitmap::new(layout.width.saturating_add(2 * past), layout.height);
        let Ok(mut bitmap) = made else {
            self.fails("a picture for a text");
            return None;
        };
        // SAFETY: the picture and its drawing context live until the end of this function.
        unsafe {
            SetTextColor(bitmap.dc(), WHITE);
            SetBkMode(bitmap.dc(), TRANSPARENT);
        }
        for run in &layout.runs {
            self.select(bitmap.dc(), run.font, size);
            // SAFETY: as above.
            if !unsafe { TextOutW(bitmap.dc(), past + run.x, run.y, &run.letters) }.as_bool() {
                self.fails("to draw a text");
            }
        }
        let width = bitmap.width() as usize;
        Some(Cover { width, values: bitmap.pixels().iter().map(|&[blue, green, red, _]| blue.max(green).max(red)).collect() })
    }
}

impl Letters for GdiLetters {
    fn measure(&mut self, text: &str, font: Font, size: i32) -> (i32, i32) {
        let layout = self.layout(text, font, size);
        (layout.width, layout.height)
    }

    fn cover(&mut self, text: &str, font: Font, size: i32) -> Rc<Cover> {
        let key = (text.to_owned(), font, size);
        if let Some(kept) = self.covers.get(&key) {
            return kept.clone();
        }
        let layout = self.layout(text, font, size);
        let made = Rc::new(self.drawn(&layout, size).unwrap_or_default());
        if self.failure.is_none() {
            if self.covers.len() >= KEPT {
                self.covers.clear();
            }
            self.covers.insert(key, made.clone());
        }
        made
    }
}

impl Drop for GdiLetters {
    fn drop(&mut self) {
        // SAFETY: all were made here and are used by nobody any more. A font goes away only when no drawing context has it, so the context goes first.
        unsafe {
            let _ = DeleteDC(self.dc);
            for font in self.fonts.values() {
                let _ = DeleteObject((*font).into());
            }
        }
    }
}
