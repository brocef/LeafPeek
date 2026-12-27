Rust can cover every need, and signing is the main open cost. I installed nothing and changed nothing in the repository.

**How to read the tables:** "Others" is how many further packages come along, build-time ones included. I estimated it from the crates.io index with default features unless noted; Cargo's own list may differ slightly. Dates are the latest stable release. All licences are MIT, or MIT/Apache-2.0/Zlib/Unlicense at choice.

## 1. Pictures

**Recommended: plain Rust of our own, plus two packages.** LeafPeek uses about 30 OpenCV functions, mostly simple ones (`inRange`, `dilate`, `resize`, `matchTemplate`).

| Package | Released | Others | Verdict |
|---|---|---|---|
| [png](https://crates.io/crates/png) | 2026-02 | 9 | Take |
| [rustfft](https://crates.io/crates/rustfft) | 2025-09 | 7 | Take, if the Fourier step stays |
| [fast_image_resize](https://crates.io/crates/fast_image_resize) | 2026-11 | 11 | Alternative for resizing; equality with OpenCV's rounding is untested |
| [ndarray](https://crates.io/crates/ndarray) | 2026-01 | 8 | Not needed |
| [image](https://crates.io/crates/image) | 2026-03 | 16 (PNG only) | Not needed |
| [imageproc](https://crates.io/crates/imageproc) | 2026-06 | 112 (29 without defaults) | No: [its four matching methods](https://docs.rs/imageproc/latest/imageproc/template_matching/enum.MatchTemplateMethod.html) lack `TM_CCOEFF_NORMED`, which `status_bar.py` uses three times |
| [opencv](https://crates.io/crates/opencv) | 2026-11 | 20 | Alternative on the desktop only: [needs OpenCV and Clang installed](https://github.com/twistedfall/opencv-rust); its documents name no WebAssembly build |

**Vector instructions in WebAssembly**
- Our own code can use them ([Rust](https://doc.rust-lang.org/core/arch/wasm32/index.html)). So can [rustfft](https://github.com/ejmahler/RustFFT) (feature `wasm_simd`) and [fast_image_resize](https://github.com/cykooz/fast_image_resize).
- Browsers: Chrome 91, Firefox 89, Safari 16.4; [96.75% of use](https://caniuse.com/wasm-simd).
- The newer "relaxed" kind needs [Chrome 114, Firefox 145, Safari 27.3](https://webassembly.org/features/). Leave it out.
- The program cannot test for them while running, so the page must check first.

## 2. Browser

| Need | Recommended | Others | Alternative |
|---|---|---|---|
| Bridge to TypeScript | [wasm-bindgen](https://crates.io/crates/wasm-bindgen), 2026-12 | 10 | A hand-written interface, no package |
| SQLite | [rusqlite](https://github.com/rusqlite/rusqlite), 2026-12 | 21 | [sqlite-wasm-rs](https://github.com/Spxg/sqlite-wasm-rs) directly, 10 |
| Time zones | [jiff](https://crates.io/crates/jiff), 2026-12 | 5 | [chrono-tz](https://crates.io/crates/chrono-tz), 2025-07, 6 |

- wasm-bindgen [moved to its own organisation in 2025](https://blog.rust-lang.org/inside-rust/2025/07/21/sunsetting-the-rustwasm-github-org/) and is released often. Its [`web` output](https://wasm-bindgen.github.io/wasm-bindgen/reference/deployment.html) is a plain module, which should suit a module worker.
- rusqlite uses sqlite-wasm-rs in the browser; the database is in memory by default.
- jiff [embeds the time zone data](https://docs.rs/jiff/latest/jiff/_documentation/platform/index.html) on Windows and WebAssembly.
- SQLite is C, so building it needs a Clang with a WebAssembly target. This Mac's Clang (full Xcode selected) lists one. I did not check the command line tools alone, or Windows.

## 3 and 4. Systems

| | Recommended | Others | Alternative |
|---|---|---|---|
| macOS | [objc2](https://github.com/madsmtm/objc2) family | 17 for three framework packages | [screencapturekit](https://github.com/doom-fish/screencapturekit-rs), 4 |
| Windows | [windows](https://crates.io/crates/windows) (Microsoft), 2026-11 | 16 | [windows-sys](https://crates.io/crates/windows-sys), 1; plain functions only, so not enough for capture |

- objc2 has [capture](https://docs.rs/objc2-screen-capture-kit/latest/objc2_screen_capture_kit/), [click-through windows](https://docs.rs/objc2-app-kit/latest/objc2_app_kit/struct.NSWindow.html) and Core Text. Its core was released in 2026-10, its framework packages last in 2025-10.
- screencapturekit is capture only, goes through Swift, and is already at version 12.
- `windows` [lists](https://docs.rs/crate/windows/latest/features) capture, Direct2D, DirectWrite and job objects.

## 5. Host

| Need | Recommended | Others | Alternative |
|---|---|---|---|
| HTTP and WebSocket | Small HTTP server of our own, plus [tungstenite](https://crates.io/crates/tungstenite), 2026-07 | 26 | [axum](https://crates.io/crates/axum) with tokio, 67 |
| SQLite | rusqlite, `bundled` | 13 | The system's SQLite |
| YAML | [serde-saphyr](https://crates.io/crates/serde-saphyr), 2026-12 | 18 | [yaml-rust2](https://crates.io/crates/yaml-rust2), 2026-11, 10 |
| Processes | Rust's standard library, job objects through `windows` | 0 | [process-wrap](https://crates.io/crates/process-wrap), 2026-12 |
| Command line | [lexopt](https://crates.io/crates/lexopt), 2026-02 | 0 | [clap](https://crates.io/crates/clap), 2026-11, 10 |

- Avoid [tiny_http](https://crates.io/crates/tiny_http) (last release 2022) and [serde_yaml](https://github.com/dtolnay/serde-yaml) (no longer maintained).
- PyYAML follows YAML 1.1 and serde-saphyr mainly 1.2, so test words such as `yes` and `no`.

## 6. Shipping

**macOS**
- All code needs at least an ad hoc signature (one without an identity). Ad hoc programs [were blocked when quarantined and ran when not](https://eclecticlight.co/2026/08/11/how-can-you-run-code-that-hasnt-been-notarised/) (tested August 2026).
- Browsers set the quarantine mark; [`curl` does not](https://developer.apple.com/forums/thread/706273) (read in search results only).
- Apple describes ["Open Anyway"](https://support.apple.com/en-euro/102445) in System Settings. The test above did not cover it.
- Notarisation needs a [Developer ID](https://developer.apple.com/support/developer-id) and the [99 USD a year membership](https://developer.apple.com/programs/whats-included/).
- Screen recording permission follows the signing identity, so an ad hoc app [can lose it at each update](https://developer.apple.com/forums/thread/795739) (search results only). Today the permission belongs to the player's terminal. A plain program started there should keep that; test it.
- x86-64 Macs are [second-tier in Rust since 2025](https://blog.rust-lang.org/2025/08/19/demoting-x86-64-apple-darwin-to-tier-2-with-host-tools): built, but not certain to be tested.

**Windows**
- Unsigned: ["Windows protected your PC"](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/smartscreen-reputation), then "Run anyway". Smart App Control, where on, blocks unsigned files without a good reputation.
- Signing does not end the warning at once, not even with the dearer EV certificates.
- [Prices](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/code-signing-options): Microsoft's Artifact Signing about 9.99 USD a month (individuals: USA and Canada only); other certificates 150 to 300 USD a year.
- [SignPath](https://signpath.org/terms.html) is free for open source but allows no proprietary parts. The game's pictures may rule us out.

**Recommended:** Developer ID for macOS and Artifact Signing for Windows, about 220 USD a year. **Alternative:** unsigned, started from a terminal.

## 7. Building

| Computer | Install | Download |
|---|---|---|
| Mac | Rust 1.101.0 (Rust project) with the x86-64 and WebAssembly parts; Apple's command line tools | about 150 MB for Rust |
| Windows | The same Rust, MSVC kind; [Microsoft's C++ Build Tools](https://learn.microsoft.com/en-us/windows/dev-environment/rust/setup) | about 115 MB for Rust; Build Tools take [2.3 to 60 GB of disk](https://learn.microsoft.com/en-us/visualstudio/releases/2026/vs-system-requirements) |

- Build Tools need a Visual Studio licence; the Community one is free for open source.
- **Alternative on Windows:** the GNU kind, about 147 MB. It [needs nothing more for basic use](https://rust-lang.github.io/rustup/installation/windows.html), but many packages then need MSYS2 with MinGW. I expect bundled SQLite to be one.
- **Speed:** [cargo-nextest](https://nexte.st/) claims up to 3 times faster test runs (8 to 17 MB). [sccache](https://github.com/mozilla/sccache/blob/main/docs/Rust.md) (9 to 11 MB) helps across worktrees, but by default skips final programs and incremental builds.
- **Linker:** [keep Apple's; try `lld` on Windows](https://nnethercote.github.io/perf-book/build-configuration.html).

## 8. Rust and Python together

[PyO3](https://crates.io/crates/pyo3) (2026-10, 13 others) lets Python call Rust, and [maturin](https://www.maturin.rs/) (2026-12) builds the package. With ["abi3"](https://pyo3.rs/latest/building-and-distribution.html) one build serves several Python versions, so three would do: two for macOS, one for Windows. The alternative is a plain C interface through Python's `ctypes`, without packages.

## Not found out

- The size and speed of our own WebAssembly build. Only the trial can tell.
- The download size of Microsoft's Build Tools.
- Whether objc2's framework packages cover what macOS 26 and 27 added.
- How macOS 27 treats an unsigned program from GitHub in practice. Test it on a clean Mac.
