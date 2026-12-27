//! The templates: small pictures of the game's artwork that are looked for in a picture. `build.rs` unpacks them.

use picture::Pixels;

use crate::panels::Fault;

/// The template with this name, as a `Result<Pixels, Fault>`; a form of the mouse pointer's hand, such as `template!("pointer-hand-open")`, is a
/// `Pixels<4>`, whose fourth value tells how solid the pixel is.
macro_rules! template {
    ($name:literal) => {
        $crate::templates::parsed(include_bytes!(concat!(env!("OUT_DIR"), "/", $name, ".pixels")))
    };
}
pub(crate) use template;

/// The picture in the form that `build.rs` writes.
pub(crate) fn parsed<const N: usize>(bytes: &[u8]) -> Result<Pixels<N>, Fault> {
    let fault = Fault("a template does not have the form that the build gives it");
    let (size, pixels) = bytes.split_at_checked(8).ok_or(fault.clone())?;
    let [height, width] = size.as_chunks::<4>().0 else { return Err(fault) };
    let (height, width) = (u32::from_le_bytes(*height) as usize, u32::from_le_bytes(*width) as usize);
    Pixels::new(height, width, pixels.as_chunks::<N>().0.to_vec()).ok_or(fault)
}
