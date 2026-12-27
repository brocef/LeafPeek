//! LeafPeek's own YAML files are read whole. That the values are PyYAML's is shown by the answer book of the settings.

use leafpeek_yaml::load;

#[test]
fn leafpeeks_own_files_are_read() {
    let names = |text| load(text).map(|data| data.pairs(data.root).len());
    assert_eq!(names(include_str!("../../../leafpeek/reasons.yaml")), Ok(2));
    assert_eq!(names(include_str!("../../../leafpeek/host/settings.yaml")), Ok(10));
}
