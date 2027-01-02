use std::collections::BTreeMap;
use std::rc::Rc;
use std::sync::Arc;
use market::prices::{self, MarketValue};
use market::shops::LeftOut;
use market::store::{Outside, Store};
use market::checks::needs_hover;

type Found = BTreeMap<String, (Option<f64>, String)>;

fn value(into: &mut Found, key: String, one: &Option<MarketValue>) {
    if let Some(one) = one { into.insert(key, (Some(one.price), format!("{} {:?}", one.how, one.seen))); }
}

fn all(path: &str, now: f64, names: &[String]) -> Found {
    let db = rusqlite::Connection::open(path).unwrap();
    let store = Store::as_it_is(db, Outside::new(Rc::new(move || now), Arc::new(files::Memory::new(|| 0.0)))).unwrap();
    let mut out = Found::new();
    for w in [Some("Made-up world A"), Some("Made-up world B"), None] {
        let world = w.unwrap_or("any world");
        for name in names {
            let hover = needs_hover(name);
            if !hover {
                for days in [7, 14, 30] {
                    let v = prices::values(&store, name, now, &LeftOut::default(), days, w).unwrap();
                    value(&mut out, format!("1 beside a row, {days} days, sold|{name}|{world}"), &v.sold);
                    value(&mut out, format!("1 beside a row, {days} days, listed|{name}|{world}"), &v.listed);
                }
                let i = prices::item(&store, name, now, w).unwrap();
                out.insert(format!("3 page: an item in full, 7 days|{name}|{world}"), (None, format!("{:?} {:?} {:?} {}", i.summary, i.listings, i.history, i.for_spots)));
                out.insert(format!("7 page: number and category|{name}|{world}"), (None, format!("{:?} {:?}", i.id, i.category)));
            } else {
                for days in [7, 30] {
                    let v = prices::low(&store, name, now, &LeftOut::default(), days, w).unwrap();
                    value(&mut out, format!("4 clean price for the cost to make, {days} days|{name}|{world}"), &v);
                }
                let c = prices::checked(&store, name, now, w).unwrap();
                for (group, _) in c.groups.iter() {
                    let p = prices::piece(&c, group.as_ref(), now).unwrap();
                    let k = format!("{name}|{world}|{group:?}");
                    value(&mut out, format!("2 equipment by its stats, sold|{k}"), &p.values.sold);
                    value(&mut out, format!("2 equipment by its stats, listed|{k}"), &p.values.listed);
                    if p.few.sold.is_some() || p.few.listed.is_some() { out.insert(format!("2b equipment, the few prices there are|{k}"), (None, format!("{:?}", p.few))); }
                    out.insert(format!("3b page: a piece in full, 30 days|{k}"), (None, format!("{:?} {:?} {:?}", p.pieces, p.listings, p.history)));
                }
            }
            out.insert(format!("5 your last price|{name}|{world}"), (None, format!("{:?}", prices::own_last(&store, name, w).unwrap())));
            out.insert(format!("5b whether your shop had it|{name}|{world}"), (None, format!("{:?}", store.own_had(name, w).unwrap())));
        }
    }
    for (key, one) in out.iter_mut() { if key.starts_with('3') { for w in ["None", "Some(\"Made-up world A\")", "Some(\"Made-up world B\")"] { one.1 = one.1.replace(&format!("server: {w}"), "server"); } } }
    out.insert("8 worlds|every".into(), (None, format!("{:?}", store.worlds().unwrap())));
    out.insert("8 worlds|newest".into(), (None, format!("{:?}", store.newest_world().unwrap())));
    out.insert("8 worlds|last seen".into(), (None, format!("{:?}", store.last_seen().unwrap())));
    for (at, one) in store.newest_listings(20_000, 0).unwrap().iter().enumerate() { let mut one = one.clone(); let w = store.worlds_of(one.seller.as_deref().unwrap_or_default()).unwrap(); one.server = market::worlds::counts_for(one.server.as_deref(), &w).map(str::to_owned); out.insert(format!("9 the 20,000 newest listings|{at:05}"), (None, format!("{one:?}"))); }
    for i in store.items(now - 7.0 * 86400.0).unwrap() { out.insert(format!("6 page: the list of items|{}", i.name), (None, format!("{i:?}"))); }
    out
}

/// From which price for one each item's price is one for a spot.
fn spots(names: &str) {
    for name in std::fs::read_to_string(names).unwrap().lines() {
        let spots = market::spot_price::SpotPrices::of(name);
        if !spots.has(1e300) { continue }
        let (mut low, mut high) = (0_u64, 1 << 50); // in hundredths
        while high - low > 1 { let middle = (low + high) / 2; if spots.has(middle as f64 / 100.0) { high = middle } else { low = middle } }
        println!("{name}\t{}", high as f64 / 100.0);
    }
}

fn main() {
    if let Some(names) = std::env::args().nth(1).filter(|one| one == "spots").and(std::env::args().nth(2)) { return spots(&names) }
    let args: Vec<String> = std::env::args().skip(1).collect(); // now names.txt base other...
    let now: f64 = args[0].parse().unwrap();
    let names: Vec<String> = std::fs::read_to_string(&args[1]).unwrap().lines().map(str::to_owned).collect();
    let base = all(&args[2], now, &names);
    for other in &args[3..] {
        let found = all(other, now, &names);
        let mut told: BTreeMap<String, (usize, usize, usize, usize, Vec<f64>, usize, Vec<String>)> = BTreeMap::new();
        for key in base.keys().chain(found.keys().filter(|k| !base.contains_key(*k))) {
            let kind = key.split('|').next().unwrap().to_owned();
            let t = told.entry(kind).or_default();
            match (base.get(key), found.get(key)) {
                (Some(a), Some(b)) if a == b => t.0 += 1,
                (Some(a), Some(b)) => { t.0 += 1; match (a.0, b.0) { (Some(x), Some(y)) if x != y => { t.1 += 1; t.4.push((y / x - 1.0).abs() * 100.0); } _ => t.5 += 1 }; if t.6.len() < 2 { t.6.push(format!("{key}\n   {:?}\n   {:?}", a, b)); } }
                (Some(_), None) => { t.0 += 1; t.2 += 1 }
                _ => t.3 += 1,
            }
        }
        println!("== {other}");
        for (kind, (all, price, gone, new, mut by, rest, show)) in told {
            by.sort_by(f64::total_cmp);
            let mid = by.get(by.len() / 2).copied().unwrap_or(0.0);
            println!("{kind}\t{all}\tprice {price}\tgone {gone}\tnew {new}\tother {rest}\tmiddle {mid:.1}% most {:.1}%", by.last().copied().unwrap_or(0.0));
            if std::env::var("SHOW").is_ok() { for s in show { println!("   {}", s.chars().take(900).collect::<String>()); } }
        }
    }
}
