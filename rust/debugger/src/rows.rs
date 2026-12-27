//! Why each part does not read, on the game and in the panel. Follows `unread_rows`, `unread` and `placed` in `leafpeek/plugins/debugger/main.py`.

use helpers::shop_window::ROWS;
use plugin::About;
use types::protocol::{State, Unread};

use crate::geometry::{Edges, edges};
use crate::items::{LEFT, PAST_THE_END, RED, REMEMBERED, drawn, group_of, items};
use crate::memory::Remembered;
use crate::shapes::{Outline, Shape};
use crate::unread::{
    MOST_DRAWN, MOST_LETTERS, ShopRow, beside, boxes, details, drawable, fact_number, in_panel, listed, picture_end, row_words, rows_beside, said, texts, within,
};
use crate::words::age;
use crate::{Group, Item};

/// The row, from 0, and its place, if this is a row of the player's shop that can be drawn. Anything else that its reader says is told as the parts of
/// other readers are. Follows `_a_row`.
fn a_row(one: &Unread) -> Option<(usize, Edges)> {
    let place = drawable(one.place).filter(|_| one.reader == "player_shop" && one.part == "row")?;
    let row = usize::try_from(fact_number(one, "row")?.checked_sub(1)?).ok()?;
    (row < ROWS).then(|| (row, edges(place)))
}

/// How old each row of the player's shop is that is drawn though it does not read now; None for the others. Follows `_shown_since`.
fn shown_since(state: &State, memory: &Remembered) -> Vec<Option<String>> {
    let Some((_, found)) = drawn(state, "player_shop") else { return Vec::new() };
    if !found.visible {
        let age = format!("from {}", age(state.time, found.read_at));
        let rows = found.value.get("rows").and_then(types::Json::list).unwrap_or_default();
        return rows.iter().map(|row| (!row.is_null()).then(|| age.clone())).collect();
    }
    let since = |read_at, left: bool| format!("from {}{}", age(state.time, read_at), if left { LEFT } else { "" });
    memory.player_shop.rows.iter().map(|row| row.read_at.filter(|_| row.remembered()).map(|read_at| since(read_at, row.left))).collect()
}

/// The rows that do not read for one reason.
struct Together<'a> {
    words: String,
    code: &'a str,
    numbers: Vec<String>,
    /// How old, and the rows that are so old.
    old: Vec<(String, Vec<String>)>,
    parts: Vec<&'a Unread>,
}

/// Why each row of the player's shop that does not read does not: on the game a line for each row, in the panel one for all rows with the same reason. A
/// row that is remembered keeps its violet outline, and its line says how old it is. `taken`: where other texts are, over which these may not lie.
fn unread_rows(state: &State, memory: &Remembered, taken: &[Edges]) -> Vec<Item> {
    let since = shown_since(state, memory);
    let in_sight = drawn(state, "player_shop").is_some_and(|(_, found)| found.visible);
    let places = if in_sight { memory.player_shop.rows.len().min(ROWS) } else { ROWS };
    let (mut found, mut lines, mut together) = (Vec::new(), Vec::new(), Vec::<Together>::new());
    for (one, (row, place)) in state.unread.iter().filter_map(|one| Some((one, a_row(one)?))) {
        let (number, words, since) = (memory.slots.text(row), row_words(one), since.get(row).cloned().flatten());
        let past = (row >= places).then_some(PAST_THE_END);
        let whole = past.map_or_else(|| words.clone(), |past| format!("{words}; {past}"));
        let at = together.iter().position(|its| its.words == whole && its.code == one.code).unwrap_or_else(|| {
            together.push(Together { words: whole, code: &one.code, numbers: Vec::new(), old: Vec::new(), parts: Vec::new() });
            together.len() - 1
        });
        if let Some(its) = together.get_mut(at) {
            its.numbers.push(number.clone());
            its.parts.push(one);
            if let Some(how) = &since {
                match its.old.iter_mut().find(|(known, _)| known == how) {
                    Some((_, of)) => of.push(number.clone()),
                    None => its.old.push((how.clone(), vec![number.clone()])),
                }
            }
        }
        if since.is_none() {
            let (left, top, right, bottom) = place;
            found.push(Item::Shape(Shape::Outline(Outline { x: left, y: top, width: right - left, height: bottom - top, colour: RED })));
        }
        lines.push(ShopRow { place, number, one, words, colour: if since.is_some() { REMEMBERED } else { RED }, since, past });
    }
    let Some(first) = lines.first() else { return found };
    let window = state.areas.get("player_shop").map_or(first.place, |area| edges((area.x, area.y, area.width, area.height)));
    let others = [&details(&boxes(state), state.scale as f64), taken].concat();
    found.extend(rows_beside(&lines, window, state, &others).into_iter().map(Item::Shape));
    for its in together {
        let whose = |of: &[String]| if of == its.numbers { String::new() } else { format!("{} ", listed(of)) };
        let ages: String = its.old.iter().map(|(how, of)| format!("; {}{how}", whose(of))).collect();
        let (many, numbers) = (if its.numbers.len() > 1 { "s" } else { "" }, listed(&its.numbers));
        let text = format!("row{many} {numbers}: {}{ages} [player_shop row {}]", its.words, its.code);
        found.push(Item::Explains { text, of: its.parts.into_iter().map(About::from).collect() });
    }
    found
}

/// Why each other part does not read, each reader's in its group: LeafPeek's own item details first, and the others as far as there is room. `taken`:
/// where other texts are, over which no line may lie.
fn unread(state: &State, taken: &[Edges]) -> Vec<Group> {
    let mut readers: Vec<(&str, Vec<&Unread>)> = Vec::new();
    for one in state.unread.iter().filter(|one| a_row(one).is_none()) {
        match readers.iter_mut().find(|(reader, _)| *reader == one.reader) {
            Some((_, its)) => its.push(one),
            None => readers.push((&one.reader, vec![one])),
        }
    }
    readers.sort_by_key(|(reader, _)| *reader != "descriptions");
    let (around, end) = (boxes(state), picture_end(state));
    let (others, mut taken) = (details(&around, state.scale as f64), taken.to_vec());
    let (mut letters, mut outlines) = (MOST_LETTERS, MOST_DRAWN);
    let (mut found, mut left) = (Vec::new(), Vec::<(&'static str, usize)>::new());
    for (reader, its) in readers {
        let (every, group) = (said(&its, outlines, end), group_of(reader));
        let many;
        (many, letters) = within(&every, letters);
        let (lines, rest) = every.split_at_checked(many).unwrap_or((&every, &[]));
        outlines -= lines.iter().map(|line| line.places.len()).sum::<usize>();
        if !rest.is_empty() {
            let more: usize = rest.iter().map(|line| line.parts.len()).sum();
            match left.iter_mut().find(|(known, _)| *known == group) {
                Some((_, count)) => *count += more,
                None => left.push((group, more)),
            }
        }
        if lines.is_empty() {
            continue;
        }
        let drawn = beside(lines, if reader == "descriptions" { &around } else { &[] }, state, RED, &others, &taken);
        taken.extend(texts(&drawn));
        let about = |line: &crate::unread::Said| line.parts.iter().copied().map(About::from).collect();
        let rows = lines.iter().enumerate().map(|(number, line)| Item::Explains { text: in_panel(number, line), of: about(line) });
        found.push(Group { items: drawn.into_iter().map(Item::Shape).chain(rows).collect(), name: group });
    }
    let more = |(name, count)| Group { items: vec![Item::Explains { text: format!("{count} more parts do not read: too many to show"), of: Vec::new() }], name };
    found.extend(left.into_iter().map(more));
    found
}

/// Where the texts of these groups are.
pub fn texts_of(groups: &[Group]) -> Vec<Edges> {
    texts(groups.iter().flat_map(|group| &group.items).filter_map(|item| if let Item::Shape(shape) = item { Some(shape) } else { None }))
}

/// The items with the lines of the shop's rows that do not read, and the lines of all other parts that do not. The Debugger's own texts have their fixed
/// places, so they come first; then the lines of the other parts, clear of them; then those of the rows, clear of both. `taken`: where still other texts
/// are.
pub fn placed(state: &State, memory: &mut Remembered, taken: &[Edges]) -> (Vec<Group>, Vec<Group>) {
    let mut found = items(state, memory);
    if state.unread.is_empty() {
        return (found, Vec::new());
    }
    let taken = [taken, &texts_of(&found)].concat();
    let others = unread(state, &taken);
    let rows = unread_rows(state, memory, &[&*taken, &texts_of(&others)].concat());
    if !rows.is_empty() {
        // In the panel they follow the shop's other rows
        let at = found.iter().rposition(|group| group.name == "player_shops").map_or(found.len(), |at| at + 1);
        found.insert(at, Group { items: rows, name: "player_shops" });
    }
    (found, others)
}
