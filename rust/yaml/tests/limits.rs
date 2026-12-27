//! A text from a file never decides how deep or how long the reader works.

use leafpeek_yaml::{Kind, dump, load};

/// On a thread with half of what a thread has at least on a Mac, so that a deep text cannot end the program.
fn on_a_small_stack(work: fn()) {
    let done = std::thread::Builder::new().stack_size(1024 * 1024).spawn(work).map(std::thread::JoinHandle::join);
    assert!(matches!(done, Ok(Ok(()))));
}

#[test]
fn lists_may_be_nested_480_deep() {
    on_a_small_stack(|| {
        for (open, close) in [("[", "]"), ("{a: ", "}"), ("- ", "")] {
            let text = |depth| format!("{}x{}", open.repeat(depth), close.repeat(depth));
            let found = load(&text(480)).map(|data| dump(&data, data.root, 80).len() > 480);
            assert_eq!(found, Ok(true), "{open}");
            for depth in [481, 100_000] {
                assert_eq!(load(&text(depth)).map(|_| ()).map_err(|error| error.kind), Err(Kind::Deep), "{open} {depth}");
            }
        }
    });
}

#[test]
fn a_long_text_is_read_in_a_moment() {
    // Each is read in a time that grows as the text does; a reader that went back over it would need minutes
    for text in [
        "a ".repeat(500_000),
        "- a\n".repeat(250_000),
        format!("[{}]", "a,".repeat(400_000)),
        format!("'{}'", "'' ".repeat(300_000)),
        format!("0x{}", "f".repeat(1_000_000)),
        "1:".repeat(400_000) + "1",
        " ".repeat(1_000_000),
        "#\n".repeat(500_000),
    ] {
        let start = std::time::Instant::now();
        let read = load(&text).is_ok();
        assert!(start.elapsed().as_secs() < 5, "{:?} took {:?}", text.get(..10), start.elapsed());
        assert!(read || text.starts_with("1:"), "{:?}", text.get(..10));
    }
}
