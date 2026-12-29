//! Turns the pictures and tables that lie beside the Python code into what the program holds, so that nothing is copied by hand and nothing
//! is opened or worked out while it runs. It writes `pictures.rs`, one constant for each PNG, `items.rs`, the item
//! table, and with `build/fixed_tables.rs` the tables of maps, equipment and icons.

#[path = "build/fixed_tables.rs"]
mod fixed_tables;

use std::collections::{BTreeMap, BTreeSet, HashMap};
use std::error::Error;
use std::fmt::Write as _;
use std::fs;
use std::path::{Path, PathBuf};

use serde_json::Value;

type Made<T> = Result<T, Box<dyn Error>>;

fn main() -> Made<()> {
    let python = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../leafpeek");
    let out = PathBuf::from(std::env::var("OUT_DIR")?);
    fs::write(out.join("pictures.rs"), pictures(&python, &out)?)?;
    fs::write(out.join("items.rs"), items(&python.join("tables"))?)?;
    fixed_tables::write(&python.join("tables"), &out)
}

/// The PNG files of a folder, in the order of their names, which is the order Python's `sorted(folder.glob("*.png"))` gives.
fn pngs(folder: &Path) -> Made<Vec<PathBuf>> {
    println!("cargo::rerun-if-changed={}", folder.display());
    let mut found = Vec::new();
    for entry in fs::read_dir(folder)? {
        let path = entry?.path();
        if path.extension().is_some_and(|end| end == "png") {
            found.push(path);
        }
    }
    found.sort();
    Ok(found)
}

fn stem(path: &Path) -> Made<&str> {
    path.file_stem().and_then(|name| name.to_str()).ok_or_else(|| format!("{}: a name that is no text", path.display()).into())
}

/// The Rust text with a constant for each picture: the templates by their names, and the folders of pictures as lists.
fn pictures(python: &Path, out: &Path) -> Made<String> {
    let templates = python.join("builtin/templates");
    let mut text = String::new();
    for path in pngs(&templates)? {
        let name = stem(&path)?;
        writeln!(text, "/// `{name}.png` of `leafpeek/builtin/templates`.")?;
        writeln!(text, "pub static {}: Picture = {};", name.replace('-', "_").to_uppercase(), picture(&path, "template", out)?)?;
    }
    for (list, folder) in
        [("POINTER_HANDS", templates.join("pointer-hand")), ("TIER_ICONS", python.join("tables/tier-icons")), ("ITEM_PICTURES", python.join("tables/item-pictures"))]
    {
        writeln!(text, "/// The pictures of `{}`, each with its name, in the order of their names.", folder.strip_prefix(python)?.display().to_string().replace('\\', "/"))?;
        writeln!(text, "pub static {list}: &[(&str, Picture)] = &[")?;
        for path in pngs(&folder)? {
            writeln!(text, "    ({:?}, {}),", stem(&path)?, picture(&path, list, out)?)?;
        }
        writeln!(text, "];")?;
    }
    Ok(text)
}

/// Writes the bytes of one picture to a file and gives the Rust text of a `Picture` that includes it.
fn picture(path: &Path, group: &str, out: &Path) -> Made<String> {
    println!("cargo::rerun-if-changed={}", path.display());
    let mut decoder = png::Decoder::new(std::io::BufReader::new(fs::File::open(path)?));
    decoder.set_transformations(png::Transformations::normalize_to_color8());
    let mut reader = decoder.read_info()?;
    let mut bytes = vec![0; reader.output_buffer_size().ok_or("a picture too large")?];
    let info = reader.next_frame(&mut bytes)?;
    bytes.truncate(info.buffer_size());
    let channels = match info.color_type {
        png::ColorType::Grayscale => 1,
        png::ColorType::Rgb => 3,
        png::ColorType::Rgba => 4,
        other => return Err(format!("{}: colours as {other:?} are not expected here", path.display()).into()),
    };
    if channels > 1 {
        for pixel in bytes.chunks_exact_mut(channels) {
            pixel.swap(0, 2); // a PNG has red first; OpenCV and all of LeafPeek have blue first
        }
    }
    let file = out.join(format!("{group}-{}.bin", stem(path)?));
    fs::write(&file, bytes)?;
    Ok(format!("Picture {{ height: {}, width: {}, channels: {channels}, values: include_bytes!({:?}) }}", info.height, info.width, file.display().to_string()))
}

fn read_json(path: &Path) -> Made<Value> {
    println!("cargo::rerun-if-changed={}", path.display());
    Ok(serde_json::from_str(&fs::read_to_string(path)?)?)
}

fn text_of<'a>(record: &'a Value, field: &str) -> Made<&'a str> {
    record.get(field).and_then(Value::as_str).ok_or_else(|| format!("a record without the text {field}: {record}").into())
}

/// `leafpeek.tables.straight`: names are looked up with straight apostrophes.
fn straight(name: &str) -> String {
    name.replace('\u{2019}', "'")
}

/// `leafpeek.tables.check_generation`: the three tables must come from one run of `leafpeek tables update`.
fn check_generation(tables: &Path) -> Made<()> {
    let mut found = BTreeSet::new();
    for name in ["items.json", "maps.json", "equipment.json"] {
        let table = read_json(&tables.join(name))?;
        found.insert(table.pointer("/about/generation").and_then(Value::as_str).ok_or_else(|| format!("{name} has no generation"))?.to_owned());
    }
    if found.len() == 1 { Ok(()) } else { Err("the game tables were not all made by one run of `leafpeek tables update`; run it again".into()) }
}

/// The Rust text with the item table, as `_index` of `leafpeek/tables/items.py` makes it: one `Item` for each name in each category, in the
/// order in which they first appear, and the orders in which they are looked up.
fn items(tables: &Path) -> Made<String> {
    check_generation(tables)?;
    let table = read_json(&tables.join("items.json"))?;
    let mut groups: Vec<(&str, &str, Vec<&Value>)> = Vec::new();
    let mut places: HashMap<(&str, &str), usize> = HashMap::new();
    for record in table.get("items").and_then(Value::as_array).ok_or("items.json has no items")? {
        let (name, category) = (text_of(record, "name")?, text_of(record, "category")?);
        let place = *places.entry((name, category)).or_insert(groups.len());
        match groups.get_mut(place) {
            Some((_, _, records)) => records.push(record),
            None => groups.push((name, category, vec![record])),
        }
    }
    let mut text = String::from("pub static ITEMS: &[Item] = &[\n");
    let (mut by_name, mut by_id): (Vec<(String, usize)>, BTreeMap<u64, usize>) = Default::default();
    let mut by_category: BTreeMap<&str, Vec<(String, usize)>> = BTreeMap::new();
    let mut keys = BTreeSet::new();
    for (place, (name, category, records)) in groups.iter().enumerate() {
        let yes = |record: &&Value, field: &str| record.get(field).and_then(Value::as_bool).unwrap_or(false);
        let mut ids = Vec::new();
        for record in records {
            let id = record.get("id").and_then(Value::as_u64).ok_or("a record without an id")?;
            ids.push(id);
            by_id.insert(id, place);
        }
        let kinds: Vec<&str> = records.iter().map(|record| text_of(record, "sub_category")).collect::<Made<_>>()?;
        // Only where every record of the name agrees, a record without a price too
        let mut paid = records.iter().map(|record| record.get("npc_price").and_then(Value::as_u64));
        let first = paid.next().flatten();
        let npc_price = first.filter(|_| paid.all(|other| other == first));
        let key = straight(name);
        if !keys.insert((key.clone(), *category)) {
            return Err(format!("two names become the same with a straight apostrophe: {name}").into());
        }
        writeln!(
            text,
            "    Item {{ name: {name:?}, key: {key:?}, category: Category::{category}, ids: &{ids:?}, sub_category: {:?}, cash: {}, sub_categories: &{:?}, one_item: {}, npc_price: {npc_price:?} }},",
            kinds.first().ok_or("an item without a record")?,
            records.iter().any(|record| yes(record, "cash")),
            kinds.iter().collect::<BTreeSet<_>>().iter().collect::<Vec<_>>(),
            records.iter().all(|record| yes(record, "one_item")),
        )?;
        by_name.push((key.clone(), place));
        by_category.entry(category).or_default().push((key, place));
    }
    text.push_str("];\n");
    by_name.sort(); // by name, and items of one name in the order of the table
    let places = |sorted: &[(String, usize)]| sorted.iter().map(|(_, place)| *place).collect::<Vec<_>>();
    writeln!(text, "/// The places in `ITEMS`, sorted by the items' keys.\npub static BY_NAME: &[u16] = &{:?};", places(&by_name))?;
    writeln!(text, "/// Each ID with its item's place in `ITEMS`, sorted by ID.\npub static BY_ID: &[(u32, u16)] = &{:?};", by_id.iter().collect::<Vec<_>>())?;
    let mut cash = Vec::new();
    for record in groups.iter().flat_map(|(_, _, records)| records).filter(|record| record.get("cash").and_then(Value::as_bool).unwrap_or(false)) {
        cash.push(record.get("id").and_then(Value::as_u64).ok_or("a record without an id")?);
    }
    cash.sort_unstable();
    writeln!(text, "/// The IDs that the Cash Shop sells, sorted.\npub static CASH_IDS: &[u32] = &{cash:?};")?;
    writeln!(text, "/// The places in `ITEMS` of one category's items, sorted by their keys.\npub fn of_category(category: Category) -> &'static [u16] {{\n    match category {{")?;
    for (category, names) in &mut by_category {
        names.sort();
        writeln!(text, "        Category::{category} => &{:?},", places(names))?;
    }
    if !by_category.contains_key("Cash") {
        text.push_str("        Category::Cash => &[],\n"); // the game's messages name this category; the table may have no item in it
    }
    text.push_str("    }\n}\n");
    let pictures = read_json(&tables.join("pictures.json"))?;
    let named: BTreeMap<&String, &Value> = pictures.get("pictures").and_then(Value::as_object).ok_or("pictures.json has no pictures")?.iter().collect();
    text.push_str("/// The fingerprints of items' pictures, sorted, each with the name of its item, or None when several items share it.\npub static PICTURED: &[(&str, Option<&str>)] = &[\n");
    for (fingerprint, name) in named {
        writeln!(text, "    ({fingerprint:?}, {:?}),", name.as_str())?;
    }
    text.push_str("];\n/// Each tier's icon: its name, its fingerprint, and that of its picture in a sold row. Only a test asks for them.\n#[cfg(test)]\npub static TIER_FINGERPRINTS: &[(&str, &str, &str)] = &[\n");
    let icons = read_json(&tables.join("tier-icons.json"))?;
    for (name, entry) in icons.get("icons").and_then(Value::as_object).ok_or("tier-icons.json has no icons")? {
        writeln!(text, "    ({name:?}, {:?}, {:?}),", text_of(entry, "fingerprint")?, text_of(entry, "sold_fingerprint")?)?;
    }
    text.push_str("];\n");
    Ok(text)
}
