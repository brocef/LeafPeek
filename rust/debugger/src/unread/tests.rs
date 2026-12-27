use plugin::protocol::Named;
use types::protocol::{Area, Fact, State, Unread};

use super::{SHORTEST, ShopRow, details, fitting, letter, other, row_words, rows_beside, said, within};
use crate::geometry::{LINE, wide};
use crate::shapes::{Shape, Text};

const RED: &str = "#ff5050";
const END: (f64, f64) = (1280.0, 720.0);

fn part(part: &str, facts: &[(&str, i64)], place: Option<(f64, f64, f64, f64)>) -> Unread {
    let facts = facts.iter().map(|(name, number)| ((*name).to_owned(), Fact::Whole(*number))).collect();
    Unread { reader: "somebody.radar".to_owned(), part: part.to_owned(), code: "torn".to_owned(), facts, place }
}

fn covered() -> Unread {
    let facts = [("row", Fact::Whole(1)), ("name", Fact::Word("not_read".to_owned())), ("price", Fact::Word("not_read".to_owned()))];
    let facts = facts.into_iter().map(|(name, fact)| (name.to_owned(), fact)).collect();
    Unread { reader: "player_shop".to_owned(), part: "row".to_owned(), code: "covered".to_owned(), facts, place: Some((505.0, 256.0, 199.0, 36.0)) }
}

/// What is said on the game of the row at (505, 256), beside a window from (500, 100) to (1012, 500), with these texts there already.
fn beside_the_window(others: &[(f64, f64, f64, f64)]) -> Vec<Shape> {
    let one = covered();
    let row = ShopRow { place: (505.0, 256.0, 704.0, 292.0), number: "1".to_owned(), one: &one, words: row_words(&one), colour: RED, since: None, past: None };
    let whole = Area { x: 0.0, y: 0.0, width: END.0, height: END.1, reason: String::new(), scale: 1 };
    let state = State { areas: Named(vec![("exp_text".to_owned(), whole)]), ..State::at(1.0) };
    rows_beside(&[row], (500.0, 100.0, 1012.0, 500.0), &state, others)
}

#[test]
fn the_item_details_are_kept_free_with_their_margins() {
    for scale in [1.0, 2.0] {
        let kept = details(&[(400.0, 200.0, 624.0, 465.0)], scale);
        assert_eq!(kept, [(400.0 - 4.0 * scale, 200.0 - 13.0 * scale, 624.0 + 3.0 * scale, 465.0)]);
    }
}

#[test]
fn a_width_counts_small_text_wider_and_an_unknown_letter_widest() {
    let each = |size: f64| wide("covered", size) / size;
    assert!(each(10.0) > each(15.0) && (each(15.0) - each(30.0)).abs() < 1e-12);
    assert!(wide("\u{8449}", 20.0) >= wide("W", 20.0) && wide("W", 20.0) > wide("i", 20.0));
}

#[test]
fn a_text_is_cut_to_the_room_and_left_whole_where_nothing_would_be_left_of_it() {
    let text = "under the mouse, the pointer lies on the place of the name's dot";
    let short = fitting(text, 10.0, 200.0);
    let letters = short.chars().count();
    assert!((SHORTEST..text.len()).contains(&letters) && (190.0..=200.0).contains(&wide(&short, 10.0)));
    assert_eq!([1000.0, 50.0].map(|room| fitting(text, 10.0, room)), [text, text]);
}

#[test]
fn without_any_room_there_is_no_letter_and_no_number_over_what_it_is_about() {
    let everywhere = [(0.0, 0.0, 1280.0, 720.0)];
    assert_eq!(letter("a", (505.0, 256.0, 704.0, 292.0), (500.0, 200.0, 724.0, 400.0), 1.0, RED, END, &everywhere), None);
    assert_eq!(beside_the_window(&everywhere), []);
}

#[test]
fn a_line_moves_within_its_row_before_it_is_shortened() {
    let size = 10.0;
    let crossings = [(None, 256.0 + (36.0 - size * LINE) / 2.0), (Some((0.0, 270.0, 1280.0, 275.0)), 256.0), (Some((0.0, 256.0, 1280.0, 272.0)), 292.0 - size * LINE)];
    for (crossing, top) in crossings {
        let found = beside_the_window(crossing.as_slice());
        let [Shape::Text(Text { y, text, right: true, .. })] = found.as_slice() else { unreachable!("one text on the left, and not {found:?}") };
        assert!((y - top).abs() < 1e-6 && text.ends_with("[row covered]"), "{text} at {y}, not {top}");
    }
}

#[test]
fn any_number_of_parts_is_one_line_with_as_many_outlines_as_a_drawing_takes() {
    let parts: Vec<Unread> = (0..5000).map(|n| part("dot", &[("dot", n)], Some((n as f64, 300.0, 5.0, 5.0)))).collect();
    let lines = said(&parts.iter().collect::<Vec<_>>(), 400, END);
    assert_eq!(lines.iter().map(|line| (line.parts.len(), line.places.len())).collect::<Vec<_>>(), [(5000, 60)]);
}

#[test]
fn lines_with_more_letters_than_there_are_left_are_left_out() {
    let parts: Vec<Unread> = (0..200).map(|n| part(&format!("step_{n}"), &[], None)).collect();
    let lines = said(&parts.iter().collect::<Vec<_>>(), 400, END);
    let (few, left) = within(&lines, 1000);
    assert!(0 < few && few < 200 && left < 200, "{few} lines, {left} letters left");
    assert_eq!(within(&lines, 1_000_000).0, 200);
}

/// LeafPeek's own sentences name every code of its readers (leafpeek/reasons.yaml); each needs words here too, since the general ones do not say why.
#[test]
fn each_code_of_the_item_details_and_of_a_shop_s_row_has_words() {
    let sentences = include_str!("../../../../leafpeek/reasons.yaml");
    let of_panel = |name: &str| sentences.split_once(&format!("\n  {name}:\n")).map_or("", |(_, rest)| rest.split("\n  player_shop:\n").next().unwrap_or(""));
    let mut seen = 0;
    for (reader, panel) in [("descriptions", of_panel("descriptions")), ("player_shop", of_panel("player_shop"))] {
        for line in panel.lines().take_while(|line| line.starts_with("    ")) {
            let Some((name, codes)) = line.split_once("{part: ").and_then(|(_, rest)| rest.split_once(", codes: [")) else { continue };
            if reader == "player_shop" && name != "row" {
                continue; // these have the general words
            }
            for code in codes.split(']').next().unwrap_or("").split(", ") {
                let facts = [("box", 1), ("line", 4), ("lines", 5), ("read", 3), ("row", 1)];
                let mut one = Unread { reader: reader.to_owned(), code: code.to_owned(), ..part(name, &facts, None) };
                one.facts.push(("need".to_owned(), Fact::Word("level".to_owned())));
                let words = if reader == "player_shop" { row_words(&one) } else { said(&[&one], 400, END).iter().map(|line| line.words.clone()).collect() };
                assert_ne!(words, other(&[&one]), "{reader} {name} {code}");
                seen += 1;
            }
        }
    }
    assert!(seen > 20, "only {seen} codes found in reasons.yaml");
}
