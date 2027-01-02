//! The game's items: every one, from `items.json`, and the pictures by which the inventory and the shops name them. It follows
//! `leafpeek/tables/items.py`; `build.rs` makes the tables, so nothing is read or worked out when the program starts.

use std::collections::HashSet;
use std::sync::LazyLock;

use picture::{Area, Pixels, View};
use types::Gender;

use super::item_pictures::{self, Drawn, EDGE, FINGERPRINT, Fingerprint, ItemPicture, SIZE, Start};
use super::{icons, osms_page, straight, templates};

/// The kinds of items, as the inventory's tabs and the gain messages name them.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum Category {
    Equip,
    Use,
    Setup,
    Etc,
    Cash,
}

impl Category {
    pub const ALL: [Self; 5] = [Self::Equip, Self::Use, Self::Setup, Self::Etc, Self::Cash];

    /// The name of the category in the table and in the game's messages.
    pub fn name(self) -> &'static str {
        match self {
            Self::Equip => "Equip",
            Self::Use => "Use",
            Self::Setup => "Setup",
            Self::Etc => "Etc",
            Self::Cash => "Cash",
        }
    }

    pub fn named(name: &str) -> Option<Self> {
        Self::ALL.into_iter().find(|category| category.name() == name)
    }
}

/// Every item of the game with one name in one category. Several IDs can share a name: the male and female versions of a piece of equipment, or
/// two potions.
#[derive(Debug, PartialEq, Eq)]
pub struct Item {
    /// The name as the table writes it, which can have a curly apostrophe.
    pub name: &'static str,
    /// The name in the form that readings have, with straight apostrophes.
    pub key: &'static str,
    pub category: Category,
    pub ids: &'static [u32],
    /// The first ID's, when several share the name.
    pub sub_category: &'static str,
    /// Whether any of its IDs is sold in the Cash Shop.
    pub cash: bool,
    /// Every ID's, sorted.
    pub sub_categories: &'static [&'static str],
    /// Whether the records of its several IDs agree in every field. Never for equipment.
    pub one_item: bool,
    /// What an NPC shop pays the player for one; None where that is not known, or not the same for all of its IDs.
    pub npc_price: Option<u32>,
}

impl Item {
    /// The game's ID, or None when several items have this name.
    pub fn id(&self) -> Option<u32> {
        if let [id] = self.ids { Some(*id) } else { None }
    }

    /// The one ID of the version that a description's "(M)" or "(F)" names, or None when none or several have that gender. Follows `Item.of_gender`.
    pub fn of_gender(&self, shown: Gender) -> Option<u32> {
        alone(self.ids.iter().copied().filter(|id| gender(*id) == Some(shown)))
    }
}

/// Who can wear equipment that only men or only women can, as its ID says: the digit for thousands is 0 for the male version and 1 for the female one.
/// None for every other item. Follows `items.gender`.
pub fn gender(id: u32) -> Option<Gender> {
    match (id / 1_000_000, id / 1000 % 10) {
        (1, 0) => Some(Gender::M),
        (1, 1) => Some(Gender::F),
        _ => None,
    }
}

/// The tables that `build.rs` writes.
mod made {
    use super::{Category, Item};
    include!(concat!(env!("OUT_DIR"), "/items.rs"));
}

/// Every item, in the table's order.
pub fn table() -> &'static [Item] {
    made::ITEMS
}

fn at(place: u16) -> Option<&'static Item> {
    made::ITEMS.get(usize::from(place))
}

/// The items at these places, which are sorted by their keys, from the first whose key is not before `key`.
fn from_key<'a>(places: &'static [u16], key: &'a str) -> impl Iterator<Item = &'static Item> + use<'a> {
    let first = places.partition_point(|place| at(*place).is_some_and(|item| item.key < key));
    places.get(first..).unwrap_or(&[]).iter().filter_map(|place| at(*place))
}

/// The item with this key in this category.
fn with_key(key: &str, category: Category) -> Option<&'static Item> {
    from_key(made::of_category(category), key).next().filter(|item| item.key == key)
}

/// The category of the items that an inventory or shop tab holds. None, which stands for any, for the cash tab, whose items are of several kinds,
/// and when the tab is not known. Follows `items.in_tab`, where each known tab has one category too.
pub fn in_tab(tab: Option<&str>) -> Option<Category> {
    match tab? {
        "equip" | "deco" => Some(Category::Equip), // the decoration tab holds the Cash Shop's equipment
        "use" => Some(Category::Use),
        "setup" => Some(Category::Setup),
        "etc" => Some(Category::Etc),
        _ => None,
    }
}

pub fn by_id(id: u32) -> Option<&'static Item> {
    let place = made::BY_ID.binary_search_by_key(&id, |(id, _)| *id).ok()?;
    at(made::BY_ID.get(place)?.1)
}

/// The items with this full name, one for each category that has it. Follows `items.all_named`.
pub fn all_named(name: &str) -> impl Iterator<Item = &'static Item> {
    let key = straight(name);
    let found: Vec<_> = from_key(made::BY_NAME, &key).take_while(|item| item.key == key).collect();
    found.into_iter()
}

/// The only one of them, if there is one alone.
fn alone<T>(mut found: impl Iterator<Item = T>) -> Option<T> {
    let first = found.next()?;
    found.next().is_none().then_some(first)
}

/// The item with this full name in the category `among` (any, when None), or None when there is none or it is in several categories.
pub fn named(name: &str, among: Option<Category>) -> Option<&'static Item> {
    alone(all_named(name).filter(|item| among.is_none_or(|category| item.category == category)))
}

/// Whether more than one of the game's items has this full name, in any category, so that a list that shows only names does not say which it is. Items
/// are counted by ID. Follows `items.several`.
pub fn several(name: &str) -> bool {
    let mut ids: Vec<u32> = all_named(name).flat_map(|item| item.ids).copied().collect();
    ids.sort_unstable();
    ids.dedup();
    ids.len() > 1
}

/// What an NPC shop pays the player for one item of this full name (docs/game-data.md). None where it is not known, and where items of the name differ in it,
/// in any category, since a name alone does not say which of them it is.
pub fn npc_price(name: &str) -> Option<u32> {
    let mut paid = all_named(name).map(|item| item.npc_price);
    let first = paid.next()??;
    paid.all(|other| other == Some(first)).then_some(first)
}

/// Every name of the category as the table writes it, sorted as readings have them. Follows `items.names`.
pub fn names(category: Category) -> impl Iterator<Item = &'static str> {
    made::of_category(category).iter().filter_map(|place| Some(at(*place)?.name))
}

/// The item's page on OSMS Data Explorer's site, or None for an ID that the table lacks. Follows `items.osms_url`.
pub fn osms_url(id: u32) -> Option<String> {
    let item = by_id(id)?;
    let tab = match item.category {
        _ if made::CASH_IDS.binary_search(&id).is_ok() => "cashshop",
        Category::Equip => "equipment",
        _ => "items",
    };
    Some(osms_page(tab, &format!("{id:08}")))
}

/// Every item of the category whose key begins with `prefix`, sorted by key. Follows `items._beginning`.
fn beginning<'a>(prefix: &'a str, category: Category) -> impl Iterator<Item = &'static Item> + use<'a> {
    from_key(made::of_category(category), prefix).take_while(move |item| item.key.starts_with(prefix))
}

/// The item that a message names, whole or shortened ("Horny Mushroo..."), or None when it is not in the tables or could be several names.
/// Follows `items.identify`.
pub fn identify(shown: &str, category: Category) -> Option<&'static Item> {
    let shown = straight(shown);
    with_key(&shown, category).or_else(|| alone(beginning(shown.strip_suffix("...")?, category)))
}

/// Whether the tables have this name, whole or shortened, in the category (any, when None), even if it could be several items. Follows
/// `items.known`.
pub fn known(shown: &str, category: Option<Category>) -> bool {
    let shown = straight(shown);
    let one = category.map(|category| [category]);
    let categories = one.as_ref().map_or(&Category::ALL[..], |one| &one[..]);
    if categories.iter().any(|category| with_key(&shown, *category).is_some()) {
        return true;
    }
    shown.strip_suffix("...").is_some_and(|stem| categories.iter().any(|category| beginning(stem, *category).next().is_some()))
}

/// The full name of a row, and its item when only one item has that name.
pub type Shown = (&'static str, Option<&'static Item>);

/// For a name as a list shows it, whole or shortened ("Spear Attack Scroll: Great..."), in the category `among` (any, when None): the full name, and
/// its item when only one item has that name. None when no item has it, or when a shortened one could be several names.
///
/// `icon` gives the fingerprint of the row's picture, and is asked only when it is needed. It settles a shortened name that could be several
/// equipment scrolls of one kind: the one whose tier the picture shows, when exactly one has it. Follows `items.shown_anywhere`.
pub fn shown_anywhere(shown: &str, icon: impl FnOnce() -> Option<Fingerprint>, among: Option<Category>) -> Option<Shown> {
    let shown = straight(shown);
    let full = |key: &str| {
        let mut found = all_named(key).filter(|item| among.is_none_or(|category| item.category == category));
        let first = found.next()?;
        Some((first.name, found.next().is_none().then_some(first)))
    };
    if let Some(whole) = full(&shown) {
        return Some(whole);
    }
    let stem = shown.strip_suffix("...")?;
    let mut keys: Vec<&str> =
        Category::ALL.into_iter().filter(|category| among.is_none_or(|one| one == *category)).flat_map(|category| beginning(stem, category)).map(|item| item.key).collect();
    keys.sort_unstable();
    keys.dedup();
    match keys[..] {
        [] => None,
        [key] => full(key),
        _ => full(by_tier(&keys, icon()?)?),
    }
}

/// The four tiers of every equipment scroll ("<kind> Scroll: <tier>").
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum Tier {
    Lesser,
    Intermediate,
    Greater,
    Chaos,
}

impl Tier {
    /// From its name, in the table's items ("Lesser") or in the names of the icons ("lesser").
    fn named(name: &str) -> Option<Self> {
        match name {
            "Lesser" | "lesser" => Some(Self::Lesser),
            "Intermediate" | "intermediate" => Some(Self::Intermediate),
            "Greater" | "greater" => Some(Self::Greater),
            "Chaos" | "chaos" => Some(Self::Chaos),
            _ => None,
        }
    }
}

/// The kind and tier of "<kind> Scroll: <tier>", or None. Follows `items._tiered`.
fn tiered(name: &str) -> Option<(&str, Tier)> {
    let (kind, tier) = name.rsplit_once(" Scroll: ")?;
    if kind.is_empty() { None } else { Some((kind, Tier::named(tier).filter(|_| tier.starts_with(char::is_uppercase))?)) }
}

/// The one of these names whose tier the icon shows, when every one of them is one kind's scroll of one of the four tiers; else None. Follows
/// `items._by_tier`.
fn by_tier<'a>(keys: &[&'a str], icon: Fingerprint) -> Option<&'a str> {
    let tier = tier_of(icon)?;
    let parts: Vec<_> = keys.iter().map(|key| tiered(key)).collect::<Option<_>>()?;
    let (kind, _) = parts.first()?;
    if parts.iter().any(|(other, _)| other != kind) {
        return None;
    }
    alone(keys.iter().zip(&parts).filter(|(_, (_, its))| *its == tier).map(|(key, _)| *key))
}

/// The four pictures that every equipment scroll of one tier shares, as the part of a slot that the fingerprint covers.
struct TierIcon {
    tier: Tier,
    for_sale: Fingerprint,
    /// Of the picture as a sold row shows it.
    sold: Fingerprint,
    part: Pixels,
}

static TIER_ICONS: LazyLock<Vec<TierIcon>> = LazyLock::new(|| {
    let icons = templates::TIER_ICONS.iter().filter_map(|(name, picture)| {
        let part = picture.colours();
        Some(TierIcon { tier: Tier::named(name)?, for_sale: Fingerprint::of_part(part.view()), sold: Fingerprint::of_part(sold_icon(&part).view()), part })
    });
    icons.collect()
});

/// The pixels as a sold player-shop row shows them: 68/255 of each colour over white. Follows `items.sold_icon`.
pub fn sold_icon(part: &Pixels) -> Pixels {
    let sold = |value: u8| ((68 * u32::from(value) + 187 * 255 + 127) / 255) as u8;
    Pixels::new(part.height(), part.width(), part.view().rows().flatten().map(|pixel| pixel.map(sold)).collect()).unwrap_or_default()
}

/// The tier whose icon, for sale or sold, has this fingerprint. Follows `items.tier_icons`.
pub fn tier_of(icon: Fingerprint) -> Option<Tier> {
    TIER_ICONS.iter().find(|one| one.for_sale == icon || one.sold == icon).map(|one| one.tier)
}

/// The fingerprint of the tier's icon for sale whose upper rows are exactly these, for a picture whose lower rows a count covers. None when none
/// is. Follows `items.icon_above`.
pub fn icon_above(rows: View<'_>) -> Option<Fingerprint> {
    let upper =
        |icon: &&TierIcon| icon.part.width() == rows.width() && icon.part.height() >= rows.height() && icon.part.view().rows().zip(rows.rows()).all(|(one, other)| one == other);
    alone(TIER_ICONS.iter().filter(upper)).map(|icon| icon.for_sale)
}

/// The four tiers' icons for sale, each with its fingerprint, as the part of a slot that a fingerprint covers. Follows `items._icons_for_sale`.
pub fn icons_for_sale() -> impl Iterator<Item = (Fingerprint, &'static Pixels)> {
    TIER_ICONS.iter().map(|icon| (icon.for_sale, &icon.part))
}

/// Where a scroll's part is in a slot cut as the inventory cuts it, and as the NPC shop's 32 x 32 picture is: 2 rows below and 2 columns left of
/// `FINGERPRINT`.
pub const SCROLL_PART: Area = Area { top: 4, left: 10, height: 16, width: 18 };

/// Whether this slot shows the picture that every equipment scroll of one tier shares. Follows `items.scroll_picture`.
pub fn scroll_picture(slot: View<'_>) -> bool {
    icon_above(slot.cut(SCROLL_PART)).is_some()
}

fn pictured_entry(fingerprint: Fingerprint) -> Option<Option<&'static str>> {
    let name = fingerprint.to_string();
    let place = made::PICTURED.binary_search_by_key(&name.as_str(), |(one, _)| one).ok()?;
    made::PICTURED.get(place).map(|(_, name)| *name)
}

/// Every fingerprint that the table has, sorted.
pub fn fingerprints() -> impl Iterator<Item = Fingerprint> {
    made::PICTURED.iter().filter_map(|(name, _)| u64::from_str_radix(name, 16).ok().map(Fingerprint))
}

/// The name of the item with this picture, or None. A picture that several items share is in the table without a name. Follows `items.pictured`.
pub fn pictured(fingerprint: Fingerprint) -> Option<&'static str> {
    pictured_entry(fingerprint).flatten()
}

/// Whether the table has this picture, with or without a name.
pub fn has_picture(fingerprint: Fingerprint) -> bool {
    pictured_entry(fingerprint).is_some()
}

/// The kept pictures, in the order of their fingerprints. Follows `items._kept`.
static KEPT: LazyLock<Vec<ItemPicture>> = LazyLock::new(|| {
    let kept = |(name, picture): &(&str, templates::Picture)| Some(ItemPicture::new(Fingerprint(u64::from_str_radix(name, 16).ok()?), picture.colours()));
    templates::ITEM_PICTURES.iter().filter_map(kept).collect()
});

/// The pictures of items that come with LeafPeek.
pub fn kept() -> &'static [ItemPicture] {
    &KEPT
}

/// Whether this item's picture itself comes with LeafPeek, not only its fingerprint (`has_picture`). Follows `items.shipped`.
pub fn shipped(fingerprint: Fingerprint) -> bool {
    KEPT.iter().any(|kept| kept.fingerprint() == fingerprint)
}

/// Whether a picture that comes with LeafPeek is this item's, also when other items have the same one. Follows `items.picture_known`.
pub fn picture_known(name: &str) -> bool {
    /// The keys of all such items, made once, since plugins ask at each drawing. A name in the table of pictures counts even if no item has it.
    static KNOWN: LazyLock<HashSet<String>> = LazyLock::new(|| {
        let named = || made::PICTURED.iter().filter_map(|(_, one)| *one);
        let alike = named().flat_map(icons::others).filter_map(by_id).map(|item| item.key.to_owned());
        named().map(straight).chain(alike).collect()
    });
    KNOWN.contains(&straight(name))
}

/// The name of the one kept picture that this slot shows under a cooldown's band from row `top`, or None. Follows `items.cooled`.
pub fn cooled(slot: View<'_>, top: usize) -> Option<&'static str> {
    let mut found: Vec<_> = KEPT.iter().filter(|kept| item_pictures::cooled_alike(slot, top, kept.art().view())).map(|kept| pictured(kept.fingerprint())).collect();
    found.sort_unstable();
    found.dedup();
    if let [one] = found[..] { one } else { None }
}

// Naming an item in a browser's picture, whose colours are near the game's, never exact. The numbers are Python's, and the reasons for them stand
// there. A pixel is off by more than OFF; an item is named when the nearest picture has at most SAME pixels off, and the next at least GAP more.
const OFF: u8 = 32;
const SAME: usize = 30;
const GAP: usize = 15;
/// The same under a cooldown's band, which halves every difference.
const OFF_UNDER: u8 = 15;
const SAME_UNDER: usize = 20;
/// The same two where the picture starts a row or a column off, and a slot is compared with the pictures as sent.
const SAME_SENT: usize = 26;
const SAME_SENT_UNDER: usize = 17;

/// How many pixels of these rows of the part compared are off by more than `limit`. Follows `items._off`.
fn off(art: &Pixels, slot: View<'_>, rows: std::ops::Range<usize>, limit: u8) -> usize {
    let part = Area { top: rows.start, height: rows.len(), ..FINGERPRINT };
    let (theirs, mine) = (art.view().cut(part), slot.cut(part));
    theirs.rows().flatten().zip(mine.rows().flatten()).filter(|(theirs, mine)| item_pictures::farthest(**theirs, **mine) > limit).count()
}

/// The fingerprint and picture of the known item picture that this slot is clearly nearest to, or None. For a browser's pictures only.
///
/// `learned`: the pictures learned in play on this computer, which are compared together with those that come with LeafPeek, so that one of either kind can
/// leave a slot in doubt. `start`: where the doubled interface begins, or None when it is not doubled or not known. When it is a row or a column off, the
/// pictures are compared, and returned, as Chrome sends them there; else in the game's own colours. Follows `items.nearest`.
pub fn nearest(slot: View<'_>, learned: &[&ItemPicture], start: Option<Start>) -> Option<(Fingerprint, Pixels)> {
    let rows = FINGERPRINT.top..FINGERPRINT.top + FINGERPRINT.height;
    let (found, drawn) = clearly_nearest(learned, start, (SAME, SAME_SENT), |drawn| off(&drawn.plain, slot, rows.clone(), OFF))?;
    Some((found, drawn.plain.clone()))
}

/// As `nearest`, for a slot under a cooldown's band from row `top`: each picture is compared as the band would show it, without the two rows of the
/// band's soft edge. The picture given is as the band shows it too. Follows `items.nearest_cooled`.
pub fn nearest_cooled(slot: View<'_>, top: usize, learned: &[&ItemPicture], start: Option<Start>) -> Option<(Fingerprint, Pixels)> {
    let (first, end) = (FINGERPRINT.top, FINGERPRINT.top + FINGERPRINT.height);
    let above = first..top.saturating_sub(EDGE).clamp(first, end);
    let below = top.clamp(first, end)..end;
    let count = |drawn: &Drawn| off(&drawn.plain, slot, above.clone(), OFF) + off(&drawn.dark, slot, below.clone(), OFF_UNDER);
    let (found, drawn) = clearly_nearest(learned, start, (SAME_UNDER, SAME_SENT_UNDER), count)?;
    let rows = (0..SIZE).flat_map(|row| if row < top { drawn.plain.view().row(row) } else { drawn.dark.view().row(row) });
    Some((found, Pixels::new(SIZE, SIZE, rows.copied().collect())?))
}

/// The picture with the fewest pixels off, as `off` counts them, when every other has at least GAP more. One item can have several pictures, each at another
/// place in the slot: they leave it in no doubt. `same`: how many may be off at most, lined up and where the start is off. Follows
/// `items._clearly_nearest`.
fn clearly_nearest<'a>(learned: &[&'a ItemPicture], start: Option<Start>, same: (usize, usize), off: impl Fn(&Drawn) -> usize) -> Option<(Fingerprint, &'a Drawn)> {
    let same = if matches!(start, None | Some((0, 0))) { same.0 } else { same.1 };
    let known = KEPT.iter().chain(learned.iter().copied());
    let mut order: Vec<_> = known.map(|one| (off(one.drawn(start)), one.fingerprint(), one.drawn(start))).collect();
    order.sort_by_key(|(off, ..)| *off); // a stable sort, so that the first of equal ones stays the first
    let [(fewest, first, drawn), others @ ..] = &order[..] else { return None };
    if others.is_empty() || *fewest > same {
        return None;
    }
    let name = pictured(*first);
    let next = others.iter().find(|(_, one, _)| name.is_none() || pictured(*one) != name);
    if next.is_some_and(|(off, ..)| off - fewest < GAP) { None } else { Some((*first, drawn)) }
}

// For the comparison with Python only (`constants.rs`).
crate::constants::constants! {
    "items:SCROLL_PART" => SCROLL_PART,
    "items:OFF" => OFF,
    "items:SAME" => SAME,
    "items:GAP" => GAP,
    "items:OFF_UNDER" => OFF_UNDER,
    "items:SAME_UNDER" => SAME_UNDER,
    "items:SAME_SENT" => SAME_SENT,
    "items:SAME_SENT_UNDER" => SAME_SENT_UNDER,
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_tiers_icons_are_those_that_their_table_states() {
        let stated: Vec<_> = made::TIER_FINGERPRINTS.iter().map(|(name, sale, sold)| (Tier::named(name), sale.to_string(), sold.to_string())).collect();
        let made: Vec<_> = TIER_ICONS.iter().map(|icon| (Some(icon.tier), icon.for_sale.to_string(), icon.sold.to_string())).collect();
        assert_eq!(made.len(), 4);
        assert!(stated.iter().all(|one| made.contains(one)) && stated.len() == 4, "{stated:?} {made:?}");
        assert!(TIER_ICONS.iter().all(|icon| (icon.part.height(), icon.part.width()) == (16, 18)));
    }

    #[test]
    fn names_are_found_whole_shortened_and_by_a_scroll_s_icon() {
        let none = || None;
        assert_eq!(named("Brown Skullcap", None).and_then(Item::id), Some(1_002_000));
        assert_eq!(named("Brown Skullcap", Some(Category::Use)), None);
        assert_eq!(named("Zelya's Golden Statue", None).map(|item| item.name), Some("Zelya\u{2019}s Golden Statue"));
        assert_eq!(shown_anywhere("Return Scroll - Nearest To...", none, None).map(|(name, _)| name), Some("Return Scroll - Nearest Town"));
        assert_eq!(shown_anywhere("Shoes Speed Scroll: ...", none, None), None);
        let greater = TIER_ICONS.iter().find(|icon| icon.tier == Tier::Greater).map(|icon| icon.for_sale);
        assert_eq!(shown_anywhere("Shoes Speed Scroll: ...", || greater, None).map(|(name, _)| name), Some("Shoes Speed Scroll: Greater"));
        assert_eq!(shown_anywhere("Shoes...", || greater, None), None);
        assert!(known("Blue Snail Sh...", None) && !known("Blue Snail Sh", None));
    }

    #[test]
    fn a_name_has_an_npc_price_only_where_all_its_items_have_the_same() {
        assert_eq!(["Brown Skullcap", "Pink Jester", "Kumbi Throwing Stars"].map(npc_price), [Some(300), Some(1800), Some(1500)]);
        // Two items that agree
        assert!(several("Red Potion") && npc_price("Red Potion").is_some());
        // None at OSMS; one shared with the Cash Shop; two that differ; marked as not for sale; none of this name
        assert_eq!(["Arrows for Bows", "Leaf", "Blue Moon", "Snail Package", "No Such Item"].map(npc_price), [None; 5]);
        assert_eq!(npc_price("Zelya's Golden Statue"), npc_price("Zelya\u{2019}s Golden Statue"));
    }

    /// No fingerprint matches a browser's colours, so there an item without its picture has no name.
    #[test]
    fn every_known_item_has_its_picture_under_its_fingerprint() {
        for kept in KEPT.iter() {
            assert_eq!((kept.fingerprint(), has_picture(kept.fingerprint())), (Fingerprint::of_slot(kept.art().view()), true));
        }
        assert_eq!(fingerprints().filter(|one| !shipped(*one)).map(|one| (one, pictured(one))).collect::<Vec<_>>(), []);
        assert_eq!(KEPT.len(), 106);
    }

    #[test]
    fn each_kept_picture_is_nearest_to_itself_from_every_start() {
        for kept in KEPT.iter() {
            for start in [None, Some((0, 0)), Some((1, 0)), Some((0, 1)), Some((1, 1))] {
                let drawn = kept.drawn(start);
                // Two items can look too much alike to be told apart, so a name is right or missing, and never another item's
                for found in [nearest(drawn.plain.view(), &[], start), nearest_cooled(drawn.dark.view(), 1, &[], start)] {
                    assert!(found.is_none_or(|(found, _)| pictured(found) == pictured(kept.fingerprint())), "{} {start:?}", kept.fingerprint());
                }
            }
        }
    }
}
