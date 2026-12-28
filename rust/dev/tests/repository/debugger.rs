//! Whoever adds a reader also says how the Debugger shows what it reads: with a label (`label_of` in `rust/debugger/src/lib.rs`), or in a group of its own
//! (`group_of` in `items.rs`). Follows a test of `tests/test_debugger.py`.

use reader::analysis;

#[test]
fn everything_that_is_read_has_its_place_in_the_debugger() {
    let readers: Vec<&str> = analysis::ALL.iter().flat_map(|panel| panel.readers()).map(|reader| reader.name()).collect();
    let forgotten: Vec<&&str> = readers.iter().filter(|name| !debugger::shows(name)).collect();
    assert!(readers.len() > 10 && forgotten.is_empty(), "{forgotten:?}");
    assert!(!debugger::shows("a new reader"));
}
