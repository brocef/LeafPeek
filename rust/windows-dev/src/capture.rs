//! One running capture of one window, by Windows.Graphics.Capture. It pictures the window alone, whatever lies over it. Follows
//! `leafpeek/platform/win/wgc.py`.
//!
//! Windows fills a small pool of pictures on the graphics card. Only the newest is held, and it is copied into ordinary memory when a `grab` asks for it. In
//! Python a picture could be given back while a `grab` was about to read it; here it is given back when the last one who holds it lets go.

use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Condvar, Mutex, PoisonError};
use std::time::Duration;

use picture::{Area, Pixels};
use system::{Clock, Size};
use windows::Foundation::Metadata::ApiInformation;
use windows::Foundation::{TimeSpan, TypedEventHandler};
use windows::Graphics::Capture::{Direct3D11CaptureFrame, Direct3D11CaptureFramePool, GraphicsCaptureItem, GraphicsCaptureSession};
use windows::Graphics::DirectX::Direct3D11::IDirect3DDevice;
use windows::Graphics::DirectX::DirectXPixelFormat;
use windows::Graphics::SizeInt32;
use windows::Win32::Foundation::E_ACCESSDENIED;
use windows::Win32::Graphics::Direct3D::{D3D_DRIVER_TYPE, D3D_DRIVER_TYPE_HARDWARE, D3D_DRIVER_TYPE_WARP};
use windows::Win32::Graphics::Direct3D11::{
    D3D11_BOX, D3D11_CPU_ACCESS_READ, D3D11_CREATE_DEVICE_BGRA_SUPPORT, D3D11_MAP_READ, D3D11_MAPPED_SUBRESOURCE, D3D11_SDK_VERSION, D3D11_TEXTURE2D_DESC, D3D11_USAGE_STAGING,
    D3D11CreateDevice, ID3D11Device, ID3D11DeviceContext, ID3D11Multithread, ID3D11Texture2D,
};
use windows::Win32::Graphics::Dxgi::IDXGIDevice;
use windows::Win32::System::WinRT::Direct3D11::{CreateDirect3D11DeviceFromDXGIDevice, IDirect3DDxgiInterfaceAccess};
use windows::Win32::System::WinRT::Graphics::Capture::IGraphicsCaptureItemInterop;
use windows::core::{HSTRING, Interface, Result, factory};

use crate::grab::{Picture, Session, Trouble, held, without_fourth};
use crate::look::window;

/// The picture that is held, and one for Windows to fill.
const BUFFERS: i32 = 2;
const FORMAT: DirectXPixelFormat = DirectXPixelFormat::B8G8R8A8UIntNormalized;
pub(crate) const SESSION: &str = "Windows.Graphics.Capture.GraphicsCaptureSession";

impl From<windows::core::Error> for Trouble {
    fn from(error: windows::core::Error) -> Self {
        Self { text: format!("{} (0x{:08X})", error.message(), error.code().0), refused: error.code() == E_ACCESSDENIED }
    }
}

/// The graphics card, as far as LeafPeek uses it: to copy a picture into ordinary memory.
struct Card {
    device: ID3D11Device,
    /// For one thread at a time.
    context: Mutex<ID3D11DeviceContext>,
}

impl Card {
    fn new() -> Result<Self> {
        Self::of(D3D_DRIVER_TYPE_HARDWARE).or_else(|_| Self::of(D3D_DRIVER_TYPE_WARP)) // without a graphics card Windows reckons itself
    }

    fn of(kind: D3D_DRIVER_TYPE) -> Result<Self> {
        let (mut device, mut context) = (None, None);
        // SAFETY: the call writes the two values into places of their type, which live until it is over.
        unsafe { D3D11CreateDevice(None, kind, Default::default(), D3D11_CREATE_DEVICE_BGRA_SUPPORT, None, D3D11_SDK_VERSION, Some(&mut device), None, Some(&mut context)) }?;
        let (device, context) = (device.ok_or_else(windows::core::Error::empty)?, context.ok_or_else(windows::core::Error::empty)?);
        // SAFETY: a call on a value that Windows gave. The capture uses the same device on threads of its own, so the device has to take turns.
        let _ = unsafe { context.cast::<ID3D11Multithread>()?.SetMultithreadProtected(true) };
        Ok(Self { device, context: Mutex::new(context) })
    }

    /// As the capture takes it.
    fn for_capture(&self) -> Result<IDirect3DDevice> {
        // SAFETY: the value is a device of this program.
        unsafe { CreateDirect3D11DeviceFromDXGIDevice(&self.device.cast::<IDXGIDevice>()?) }?.cast()
    }

    /// This part of a picture on the card. `None`: Windows gave fewer bytes than the part needs.
    fn copy(&self, texture: &ID3D11Texture2D, area: Area) -> Result<Option<Pixels>> {
        let mut about = D3D11_TEXTURE2D_DESC::default();
        // SAFETY: the call writes into a place of the right type.
        unsafe { texture.GetDesc(&mut about) };
        let (left, top, width, height) = (area.left as u32, area.top as u32, area.width as u32, area.height as u32);
        if left + width > about.Width || top + height > about.Height || width == 0 || height == 0 {
            return Ok(None);
        }
        let readable = D3D11_TEXTURE2D_DESC {
            Width: width,
            Height: height,
            MipLevels: 1,
            ArraySize: 1,
            Usage: D3D11_USAGE_STAGING,
            BindFlags: 0,
            CPUAccessFlags: D3D11_CPU_ACCESS_READ.0 as u32,
            MiscFlags: 0,
            ..about
        };
        let part = D3D11_BOX { left, top, front: 0, right: left + width, bottom: top + height, back: 1 };
        let mut copy = None;
        // SAFETY: the call writes the new texture into a place of its type.
        unsafe { self.device.CreateTexture2D(&readable, None, Some(&mut copy)) }?;
        let copy = copy.ok_or_else(windows::core::Error::empty)?;
        let context = held(&self.context);
        let mut told = D3D11_MAPPED_SUBRESOURCE::default();
        // SAFETY: both textures belong to this device, and the part lies within the picture, as was looked at above. `Map` waits until the copy is made.
        unsafe {
            context.CopySubresourceRegion(&copy, 0, 0, 0, 0, texture, 0, Some(&part));
            context.Map(&copy, 0, D3D11_MAP_READ, 0, Some(&mut told))?;
        }
        let row = told.RowPitch as usize;
        // SAFETY: from `Map` to `Unmap` there are rows of `RowPitch` bytes at this address, one for each of `height`; nobody writes to them.
        let bytes = unsafe { std::slice::from_raw_parts(told.pData.cast::<u8>(), row * (area.height - 1) + area.width * 4) };
        let pixels = without_fourth(bytes, row, area.height, area.width);
        // SAFETY: it was mapped above, and no part of `bytes` is used after this.
        unsafe { context.Unmap(&copy, 0) };
        Ok(pixels)
    }
}

/// A picture of the pool, which goes back to Windows when nobody holds it any more.
struct Held {
    frame: Direct3D11CaptureFrame,
    size: Size,
    arrived: f64,
    card: Arc<Card>,
}

impl Drop for Held {
    fn drop(&mut self) {
        let _ = self.frame.Close(); // nothing can be done about an error, and nothing depends on it
    }
}

impl Picture for Held {
    fn arrived(&self) -> f64 {
        self.arrived
    }

    fn size(&self) -> Size {
        self.size
    }

    fn read(&self, area: Area) -> std::result::Result<Pixels, Trouble> {
        let surface: IDirect3DDxgiInterfaceAccess = self.frame.Surface()?.cast()?;
        // SAFETY: a picture of the pool is such a texture, and the call says so if it is not.
        let texture: ID3D11Texture2D = unsafe { surface.GetInterface() }?;
        let missing = || Trouble { text: "the area where the game draws is not in it".to_owned(), refused: false };
        self.card.copy(&texture, area)?.ok_or_else(missing)
    }
}

/// What the capture's own threads and a `grab` share.
struct Shared {
    clock: Clock,
    card: Arc<Card>,
    now: Mutex<Now>,
    changed: Condvar,
    /// One picture at a time, should Windows call from two threads.
    arriving: Mutex<()>,
    window_closed: AtomicBool,
}

/// `P` is a picture, and another one in the tests.
struct Now<P = Held> {
    newest: Option<Arc<P>>,
    last_arrival: Option<f64>,
    trouble: Option<Trouble>,
    /// The size that the pool was made with.
    pool: Size,
    /// After the end nothing more is kept.
    over: bool,
}

/// What became of a picture that arrived, with those that are to be given back. That asks Windows, so it is done without the lock.
enum Kept<P> {
    AfterTheEnd(Arc<P>),
    /// The window changed its size. No picture from a pool of the old size is used.
    OfAnotherSize(Arc<P>, Option<Arc<P>>),
    InPlaceOf(Option<Arc<P>>),
}

impl<P> Now<P> {
    fn take(&mut self, new: Arc<P>, size: Size, arrived: f64) -> Kept<P> {
        if self.over {
            return Kept::AfterTheEnd(new);
        }
        if size != self.pool {
            self.pool = size;
            return Kept::OfAnotherSize(new, self.newest.take());
        }
        self.last_arrival = Some(arrived);
        Kept::InPlaceOf(self.newest.replace(new))
    }

    /// Nothing is kept from now on.
    fn end(&mut self) -> Option<Arc<P>> {
        self.over = true;
        self.newest.take()
    }
}

fn size(of: SizeInt32) -> Size {
    Size { width: of.Width.max(0) as u32, height: of.Height.max(0) as u32 }
}

impl Shared {
    fn arrived(&self, pool: &Direct3D11CaptureFramePool) -> Result<()> {
        let _one = held(&self.arriving);
        let now = (self.clock)();
        let frame = match pool.TryGetNextFrame() {
            Ok(frame) => frame,
            Err(none) if none.code().is_ok() => return Ok(()), // nothing failed: there is none
            Err(error) => return Err(error),
        };
        let whole = frame.ContentSize()?;
        let new = Arc::new(Held { size: size(whole), arrived: now, card: self.card.clone(), frame });
        let size = new.size;
        let kept = held(&self.now).take(new, size, now);
        match kept {
            Kept::AfterTheEnd(new) => drop(new),
            Kept::OfAnotherSize(new, old) => {
                drop((new, old));
                return pool.Recreate(&self.card.for_capture()?, FORMAT, BUFFERS, whole);
            }
            Kept::InPlaceOf(old) => {
                self.changed.notify_all();
                drop(old);
            }
        }
        Ok(())
    }
}

pub(crate) struct WgcSession {
    started: f64,
    shared: Arc<Shared>,
    item: GraphicsCaptureItem,
    pool: Direct3D11CaptureFramePool,
    /// None once it was stopped.
    running: Mutex<Option<Running>>,
}

struct Running {
    session: GraphicsCaptureSession,
    arriving: Option<i64>,
    closing: Option<i64>,
}

impl WgcSession {
    /// `apart`: the least time between two pictures. Without it Windows takes its own, about 16 ms, which on a screen with 144 pictures a second gives only 48.
    pub(crate) fn start(handle: u64, clock: Clock, apart: Option<Duration>) -> Result<Self> {
        let started = clock();
        // SAFETY: Windows takes any number for a window here, and gives an error when there is none.
        let item: GraphicsCaptureItem = unsafe { factory::<GraphicsCaptureItem, IGraphicsCaptureItemInterop>()?.CreateForWindow(window(handle)) }?;
        let card = Arc::new(Card::new()?);
        let (device, whole) = (card.for_capture()?, item.Size()?);
        let pool = Direct3D11CaptureFramePool::CreateFreeThreaded(&device, FORMAT, BUFFERS, whole)?;
        let session = pool.CreateCaptureSession(&item)?;
        let now = Now { newest: None, last_arrival: None, trouble: None, pool: size(whole), over: false };
        let shared = Shared { clock, card, now: Mutex::new(now), changed: Condvar::new(), arriving: Mutex::new(()), window_closed: AtomicBool::new(false) };
        // From here on whatever fails stops what was started, since `made` is dropped
        let running = Running { session: session.clone(), arriving: None, closing: None };
        let made = Self { started, shared: Arc::new(shared), item, pool, running: Mutex::new(Some(running)) };
        session.SetIsCursorCaptureEnabled(false)?;
        if ApiInformation::IsPropertyPresent(&HSTRING::from(SESSION), &HSTRING::from("IsBorderRequired"))? {
            session.SetIsBorderRequired(false)?; // no yellow border around the game while LeafPeek watches
        }
        if let Some(apart) = apart
            && ApiInformation::IsPropertyPresent(&HSTRING::from(SESSION), &HSTRING::from("MinUpdateInterval"))?
        {
            session.SetMinUpdateInterval(TimeSpan { duration: (apart.as_nanos() / 100) as i64 })?; // in steps of 100 ns
        }
        let shared = made.shared.clone();
        let closing = made.item.Closed(&TypedEventHandler::new(move |_, _| {
            shared.window_closed.store(true, Ordering::Release);
            Ok(())
        }))?;
        let shared = made.shared.clone();
        let arriving = made.pool.FrameArrived(&TypedEventHandler::new(move |pool: windows::core::Ref<Direct3D11CaptureFramePool>, _| {
            if let Err(error) = pool.ok().and_then(|pool| shared.arrived(pool)) {
                held(&shared.now).trouble = Some(error.into()); // for the next grab to tell
            }
            Ok(())
        }))?;
        if let Some(running) = held(&made.running).as_mut() {
            (running.arriving, running.closing) = (Some(arriving), Some(closing));
        }
        session.StartCapture()?;
        Ok(made)
    }
}

impl Session for WgcSession {
    fn started(&self) -> f64 {
        self.started
    }

    fn last_arrival(&self) -> Option<f64> {
        held(&self.shared.now).last_arrival
    }

    fn window_closed(&self) -> bool {
        self.shared.window_closed.load(Ordering::Acquire)
    }

    fn trouble(&self) -> Option<Trouble> {
        held(&self.shared.now).trouble.clone()
    }

    fn newest_after(&self, since: f64, timeout: Duration) -> Option<Arc<dyn Picture>> {
        let later = |now: &Now| now.newest.as_ref().is_some_and(|newest| newest.arrived > since);
        let waited = self.shared.changed.wait_timeout_while(held(&self.shared.now), timeout, |now| !later(now));
        let (now, _) = waited.unwrap_or_else(PoisonError::into_inner);
        now.newest.clone().filter(|newest| newest.arrived > since).map(|newest| newest as Arc<dyn Picture>)
    }

    /// Each step is tried even if one before it fails: about an error in stopping nothing can be done.
    fn stop(&self) {
        let mut running = held(&self.running); // kept, so that a second caller waits until it has stopped
        let Some(Running { session, arriving, closing }) = running.take() else { return };
        if let Some(arriving) = arriving {
            let _ = self.pool.RemoveFrameArrived(arriving);
        }
        if let Some(closing) = closing {
            let _ = self.item.RemoveClosed(closing);
        }
        let _ = session.Close();
        let old = held(&self.shared.now).end();
        drop(old);
        let _ = self.pool.Close();
    }
}

impl Drop for WgcSession {
    fn drop(&mut self) {
        self.stop();
    }
}

#[cfg(test)]
mod tests {
    use windows::Win32::Foundation::E_FAIL;

    use super::*;

    #[test]
    fn the_newest_picture_is_kept_and_after_the_end_none() {
        let [size, other] = [100, 101].map(|width| Size { width, height: 80 });
        let mut now = Now { newest: None, last_arrival: None, trouble: None, pool: size, over: false };
        assert!(matches!(now.take(Arc::new(1), size, 1.0), Kept::InPlaceOf(None)));
        assert!(matches!(now.take(Arc::new(2), size, 2.0), Kept::InPlaceOf(Some(old)) if *old == 1));
        assert_eq!((now.newest.as_deref(), now.last_arrival), (Some(&2), Some(2.0)));
        // Both are given back, and the next one of the new size is kept
        assert!(matches!(now.take(Arc::new(3), other, 3.0), Kept::OfAnotherSize(new, Some(old)) if (*new, *old) == (3, 2)));
        assert_eq!((now.newest.as_deref(), now.last_arrival), (None, Some(2.0)));
        assert!(matches!(now.take(Arc::new(4), other, 4.0), Kept::InPlaceOf(None)));
        assert_eq!(now.end().as_deref(), Some(&4));
        for late in [size, other] {
            assert!(matches!(now.take(Arc::new(5), late, 5.0), Kept::AfterTheEnd(new) if *new == 5));
        }
        assert_eq!((now.newest.as_deref(), now.last_arrival, now.pool), (None, Some(4.0), other));
    }

    #[test]
    fn only_a_refused_access_is_a_missing_permission() {
        let [refused, failed] = [E_ACCESSDENIED, E_FAIL].map(|code| Trouble::from(windows::core::Error::from_hresult(code)));
        assert!(refused.refused && refused.text.ends_with("(0x80070005)"), "{}", refused.text);
        assert!(!failed.refused && failed.text.ends_with("(0x80004005)"), "{}", failed.text);
    }
}
