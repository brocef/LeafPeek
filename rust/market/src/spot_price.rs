//! Which price is one for a shop's place, and not for the item. Players sell the place of their shop by one cheap thing at a very high price: once it is bought, the
//! shop closes, and the buyer can open one there.
//!
//! The price for one says it, beside what an NPC shop pays for the item. In the records of 30 December 2026 the spots stood at 5,000 times that and more, and every
//! other price at less than 900 times. Nothing else is asked: how many there are is not known of a sold row, other shops can be wrong too, and players who sell the
//! item itself write round prices as well (docs/design.md, "Spot prices").

use reader::tables::items::{self, Category};

use crate::stacks::whole_stack;

/// What such a row says in place of a percent. It is a guess.
pub const SPOT: &str = "spot?";

/// Below this no price is one for a spot. It protects things for which an NPC pays next to nothing.
const LEAST: f64 = 100_000.0;
/// So many times what an NPC pays.
const TIMES: f64 = 1000.0;
/// An NPC pays 1 meso for every scroll and for many things of quests, whatever they are worth.
const SAYS_NOTHING: u32 = 1;

/// From which price for one an item's price is one for a spot. Asked once for all records of a name, since it looks the name up.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct SpotPrices {
    /// None for an item of which it cannot be told: equipment and scrolls, throwing stars, what has no NPC price, and a name that the table lacks.
    from: Option<f64>,
}

impl SpotPrices {
    /// Of equipment that needs a hover: its price depends on the piece, so none is ever one for a spot.
    pub const NONE: Self = Self { from: None };

    pub fn of(name: &str) -> Self {
        let cheap = |item: &items::Item| matches!(item.category, Category::Etc | Category::Use) && !item.ids.iter().any(|id| whole_stack(Some(i64::from(*id))));
        let paid = items::npc_price(name).filter(|paid| *paid > SAYS_NOTHING && items::all_named(name).all(cheap));
        Self { from: paid.map(|paid| (f64::from(paid) * TIMES).max(LEAST)) }
    }

    /// Whether this price for one is for a spot. An endless one, which only a damaged record has, says nothing.
    pub fn has(self, each: f64) -> bool {
        self.from.is_some_and(|from| each >= from && each.is_finite())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn is_spot(name: &str, each: f64) -> bool {
        SpotPrices::of(name).has(each)
    }

    #[test]
    fn a_price_is_for_a_spot_from_100_000_and_from_1_000_times_what_an_npc_pays() {
        // NPCs pay 80, 200, 160, 5 and 2
        assert!(is_spot("Silver Ore", 500_000.0) && is_spot("Opal Ore", 9_999_999.0) && is_spot("Red Potion", 100_000.0) && is_spot("Apple", 100_000.0));
        assert!(is_spot("Silver Ore", 100_000.0) && !is_spot("Silver Ore", 99_999.0));
        assert!(is_spot("Amethyst Ore", 200_000.0) && !is_spot("Amethyst Ore", 199_999.0));
        assert!(!is_spot("Red Potion", 99_999.0));
        assert!(!is_spot("Silver Ore", f64::INFINITY) && !is_spot("Silver Ore", f64::NAN));
    }

    #[test]
    fn dear_things_seen_in_shops_are_none() {
        for (name, each) in [
            ("Armor Crafting Catalyst", 109_999.0),
            ("Scroll Crafting Catalyst", 119_999.0),
            ("Mushmom Spore", 315_000.0),
            ("Flaming Feather", 299_999.0),
            ("Gloves Attack Scroll: Intermediate", 2_300_000.0),
            ("Kumbi Throwing Stars", 1_920_000.0),
            ("Wooden Top", 850_000.0),
            ("Work Gloves", 8_300_000.0),
            ("Painting of Zombie Mushmom", 9_999_999.0),
            ("Leaf", 9_999_999.0),
            ("Wares That No Table Has", 9_999_999.0),
        ] {
            assert!(!is_spot(name, each), "{name}");
        }
    }

    #[test]
    fn only_etc_and_use_items_that_an_npc_pays_more_than_a_meso_for_can_have_one() {
        let (mut can, mut scrolls) = (0, 0);
        for category in [Category::Equip, Category::Use, Category::Setup, Category::Etc, Category::Cash] {
            for name in items::names(category) {
                let has = is_spot(name, 2e9);
                can += usize::from(has);
                scrolls += usize::from(name.contains(" Scroll: "));
                let kinds = || items::all_named(name).flat_map(|item| item.ids.iter().map(|id| (item.category, i64::from(*id))));
                assert!(!has || kinds().all(|(of, id)| matches!(of, Category::Etc | Category::Use) && !matches!(id, 2_040_000..=2_049_999 | 2_070_000..=2_079_999)), "{name}");
            }
        }
        assert!(can > 200 && scrolls > 100, "{can} {scrolls}"); // else nothing was looked at
    }
}
