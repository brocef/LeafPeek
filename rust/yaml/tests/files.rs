//! LeafPeek's own YAML files are read whole. That the values are PyYAML's is shown by the answer book of the settings.

use leafpeek_yaml::{Item, load};

#[test]
fn leafpeeks_own_files_are_read() {
    for text in [include_str!("../../../leafpeek/reasons.yaml"), include_str!("../../../leafpeek/host/settings.yaml")] {
        let found = load(text).map(|data| matches!(data.root(), Item::Map(pairs) if pairs.len() > 3));
        assert_eq!(found, Ok(true));
    }
}
