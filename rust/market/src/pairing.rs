//! Which row of a player's shop a description is under. Follows the last part of `leafpeek/plugins/market_analyzer/verdict.py`, "Which shop row a description is
//! under".

/// A point in the pixels of the places.
pub type Point = (f64, f64);

/// Interface pixels: a point this near a row place's edge could be on the neighbour.
const NEAR: f64 = 4.0;

/// One of the shop's row places, in the same pixels as the points: its rectangle, and the row there.
#[derive(Debug, Clone, PartialEq)]
pub struct Place {
    pub x: f64,
    pub y: f64,
    pub width: f64,
    pub height: f64,
    /// None when the row is not read now nor usable from the memory.
    pub name: Option<String>,
    pub price: Option<f64>,
    pub sold: bool,
    pub equip: bool,
}

impl Place {
    /// A place whose row is not known.
    pub fn new((x, y, width, height): (f64, f64, f64, f64)) -> Self {
        Self { x, y, width, height, name: None, price: None, sold: false, equip: true }
    }
}

/// What a place is for a description of a certain name.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Kind {
    Matching,
    SoldMatch,
    Other,
    Unread,
    NoRow,
}

/// Whether a row's name is this one, whole or shortened.
pub fn shows(shown: &str, name: &str) -> bool {
    shown == name || shown.strip_suffix("...").is_some_and(|start| name.starts_with(start))
}

fn kind_of_place(place: Option<&Place>, name: &str) -> Kind {
    let Some(place) = place else { return Kind::NoRow };
    match &place.name {
        None => Kind::Unread,
        Some(shown) if place.equip && shows(shown, name) => {
            if place.sold {
                Kind::SoldMatch
            } else {
                Kind::Matching
            }
        }
        Some(_) => Kind::Other,
    }
}

pub fn holds(place: &Place, (x, y): Point) -> bool {
    place.x <= x && x < place.x + place.width && place.y <= y && y < place.y + place.height
}

fn holding(point: Point, places: &[Place]) -> Option<usize> {
    places.iter().position(|place| holds(place, point))
}

/// The two row places a point near a row's boundary could be on, in its column: the one holding it and its neighbour across the edge it is within `NEAR` pixels
/// of, or, for a point between two places, both of them. Otherwise none.
fn near((x, y): Point, places: &[Place]) -> Vec<usize> {
    let mut column: Vec<(usize, &Place)> = places.iter().enumerate().filter(|(_, place)| place.x <= x && x < place.x + place.width).collect();
    column.sort_by(|(_, one), (_, other)| one.y.total_cmp(&other.y));
    for (i, (number, place)) in column.iter().enumerate() {
        let above = i.checked_sub(1).and_then(|before| column.get(before));
        if place.y <= y && y < place.y + place.height {
            if let Some((above, _)) = above.filter(|_| y < place.y + NEAR) {
                return vec![*above, *number];
            }
            let below = column.get(i + 1).filter(|_| y >= place.y + place.height - NEAR);
            return below.map_or_else(Vec::new, |(below, _)| vec![*number, *below]);
        }
        if let Some((above, _)) = above.filter(|(_, above)| above.y + above.height <= y && y < place.y) {
            return vec![*above, *number];
        }
    }
    Vec::new()
}

/// The row places that decide what `pair` says of a point, by their numbers; it asks nothing of the others.
pub fn looked_at(point: Point, places: &[Place]) -> Vec<usize> {
    near(point, places).into_iter().chain(holding(point, places)).collect()
}

/// The row, by its number, whose asking price the description of `name` is under, from the two points the pointer can be on (with and without the line that
/// names the maker: `hovered_points`), or None when it cannot be told for certain:
///
/// - a row when both points are on it; when exactly one point is on a matching row and the other is on another row or on no row; or when both are on matching
///   rows at the same asking price (the first point's is returned; the price is the same);
/// - None when either point is on a sold row of the name or on an unread place, when neither is on a matching row, when they are on matching rows at different
///   prices, or when for either point the places within `NEAR` pixels of it are a matching row and a matching, sold matching or unread one.
pub fn pair(points: &[Point], places: &[Place], name: &str) -> Option<usize> {
    let mut sorts = Vec::new();
    for point in points {
        let kinds: Vec<Kind> = near(*point, places).into_iter().map(|number| kind_of_place(places.get(number), name)).collect();
        let doubtful = kinds.iter().filter(|kind| matches!(kind, Kind::Matching | Kind::SoldMatch | Kind::Unread)).count();
        if kinds.contains(&Kind::Matching) && doubtful > 1 {
            return None;
        }
        let number = holding(*point, places);
        sorts.push((number, kind_of_place(number.and_then(|number| places.get(number)), name)));
    }
    if sorts.iter().any(|(_, kind)| matches!(kind, Kind::SoldMatch | Kind::Unread)) {
        return None;
    }
    let matching: Vec<usize> = sorts.into_iter().filter(|(_, kind)| *kind == Kind::Matching).filter_map(|(number, _)| number).collect();
    let price = |number: usize| places.get(number).and_then(|place| place.price);
    match matching.as_slice() {
        [one] => Some(*one),
        [first, second] => (first == second || price(*first) == price(*second)).then_some(*first),
        _ => None,
    }
}
