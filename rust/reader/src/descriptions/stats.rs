//! What only the description of a piece of equipment has: the requirements, the jobs, and the lines of stats below the white line.

use picture::{Area, DigitFile, Mask, PerSet, View, any, columns, digits, either};
use types::{Equipment, Fact, Stat, Unread};

use super::{
    CAN, CANNOT, CREAM, HEIGHT, JOBS, JOBS_ABOVE, JOBS_HEIGHT, LESS, LINE, Letters, MARK, MARK_ROW, MET, MORE, NOT_MET, NOT_NEEDED, NUMBER, PITCH, REQUIREMENT_HEIGHT,
    REQUIREMENT_PITCH, REQUIREMENTS, REQUIREMENTS_ABOVE, STATS, TEXT, WHITE, WIDTH, across, down, filled, has, is, lit, plain, right_of, texts,
};
use crate::panels::{Context, Fault};

/// Some bold letters look alike, so these words are compared with a list. One that is missing here is read as None. Follows `TYPES` and `SPEEDS`.
pub(super) const TYPES: [&str; 23] = [
    "Hat",
    "Top",
    "Bottom",
    "Outfit",
    "Shoes",
    "Gloves",
    "Cape",
    "Shield",
    "Earrings",
    "Claw",
    "Dagger",
    "Bow",
    "Crossbow",
    "Wand",
    "Staff",
    "Spear",
    "Polearm",
    "One-handed Sword",
    "One-handed Axe",
    "One-handed Blunt Weapon",
    "Two-handed Sword",
    "Two-handed Axe",
    "Two-handed Blunt Weapon",
];
pub(super) const SPEEDS: [&str; 5] = ["Very Slow", "Slow", "Average", "Fast", "Very Fast"];
pub(super) const TYPE: &str = "Type";
pub(super) const SPEED: &str = "Attack Speed";
pub(super) const LAST_LINE: &str = "Remaining Enhancements";
/// The labels of the stat lines, the only ones that are passed on of a line that does not read.
pub(super) const LABELS: [&str; 20] = [
    "Accuracy",
    "Critical Damage",
    "Critical Rate",
    "DEX",
    "Evasion",
    "INT",
    "Jump",
    "LUK",
    "Magic Attack",
    "Magic Def.",
    "MaxHP",
    "MaxMP",
    "STR",
    "Speed",
    "Weapon Attack",
    "Weapon Def.",
    TYPE,
    SPEED,
    "Knockback Chance",
    LAST_LINE,
];

/// The digits of the requirements, without empty columns. Follows `_digits`.
static DIGITS: PerSet<Vec<(char, Mask)>> = PerSet::new(|letters| {
    let trimmed = |ink: &Mask| {
        let left = filled(ink.view());
        let column = |row: usize, n: usize| left.get(n).and_then(|column| ink.view().pixel(row, *column)).unwrap_or_default();
        Mask::by_rows(ink.height(), left.len(), |row, into| into.iter_mut().enumerate().for_each(|(n, pixel)| *pixel = column(row, n)))
    };
    digits(DigitFile::Requirements, letters).iter().filter_map(|(digit, ink)| Some((digit.chars().next()?, trimmed(ink)))).collect()
});

/// The number of one requirement, or None. Follows `_requirement`.
pub(super) fn requirement(row: View, context: &Context) -> Option<i64> {
    let ink = [MET, NOT_NEEDED, NOT_MET].into_iter().map(|colour| is(row, &[colour])).find(lit)?;
    let runs = columns(ink.view());
    let same = |one: View<1>, other: View<1>| (one.height(), one.width()) == (other.height(), other.width()) && one.rows().eq(other.rows());
    let digit = |run: &std::ops::Range<usize>| {
        let part = across(ink.view(), run.clone());
        DIGITS.of(context.letters).iter().rfind(|(_, shape)| same(shape.view(), part)).map(|(digit, _)| *digit)
    };
    let number: String = runs.iter().map(digit).collect::<Option<_>>()?;
    let near = runs.first().is_some_and(|run| run.start <= 1) && runs.windows(2).all(|pair| if let [one, next] = pair { next.start - one.end <= 2 } else { true });
    if near { number.parse().ok() } else { None }
}

/// The jobs that can wear it; None when one shows both colours or neither. Follows `_jobs`.
fn jobs(row: View) -> Option<Vec<String>> {
    let mut can = Vec::new();
    for (job, columns) in JOBS {
        let its = across(row, columns);
        match (has(its, &[CAN]), has(its, &[CANNOT])) {
            (true, false) => can.push(job.to_owned()),
            (false, true) => {}
            _ => return None,
        }
    }
    Some(can)
}

/// A stat line's parts.
pub(super) struct Parts {
    /// Its white ink, which is its value.
    pub white: Mask,
    /// The first and the last column with white ink.
    pub first: usize,
    pub last: usize,
    /// The plain text before the value, with its ":".
    pub label: String,
    pub cream: Mask,
    pub more: Mask,
    pub less: Mask,
}

/// None when the line has no white ink. Follows `_parts`.
pub(super) fn parts(area: View, context: &Context) -> Result<Option<Parts>, Fault> {
    let white = is(area, &[WHITE]);
    let columns = filled(white.view());
    let (Some(&first), Some(&last)) = (columns.first(), columns.last()) else { return Ok(None) };
    let cream = is(area, &[CREAM]);
    let label = plain(across(cream.view(), 0..first), context)?;
    Ok(Some(Parts { white, first, last, label, cream, more: is(area, &[MORE]), less: is(area, &[LESS]) }))
}

/// Whether the text has only digits, and one at least.
fn is_digits(text: &str) -> bool {
    !text.is_empty() && text.bytes().all(|digit| digit.is_ascii_digit())
}

/// A number with its sign, such as "+12".
fn signed(text: &str) -> Option<i64> {
    if is_digits(text.strip_prefix(['+', '-'])?) { text.parse().ok() } else { None }
}

/// The value of a stat, such as "+12", "12" or "5%".
pub(super) fn number(text: &str) -> Option<i64> {
    let text = text.strip_suffix('%').unwrap_or(text);
    if is_digits(text) { text.parse().ok() } else { signed(text) }
}

/// A changed stat's "(base", its change in `MORE` or `LESS` ink, and ")": the base and the change, or None when they do not read. Follows
/// `_base_and_change`.
pub(super) fn base_and_change(parts: &Parts, context: &Context) -> Result<Option<(i64, i64)>, Fault> {
    let changed = filled(either(parts.more.view(), parts.less.view()).view());
    let (Some(&first), Some(&last)) = (changed.first(), changed.last()) else { return Ok(None) };
    let cream = parts.cream.view();
    let base = plain(across(cream, parts.last + 1..first.max(parts.last + 1)), context)?;
    let mut change = plain(parts.less.view(), context)?;
    if change.is_empty() {
        change = texts(Letters::Changes, down(parts.more.view(), 0..8), context)?.concat(); // what was added is in smaller letters
    }
    let base = base.strip_prefix('(').filter(|digits| is_digits(digits)).and_then(|digits| digits.parse().ok());
    let (Some(base), Some(change)) = (base, signed(&change)) else { return Ok(None) };
    Ok((plain(right_of(cream, last + 1), context)? == ")").then_some((base, change)))
}

/// The row of the line under the name, and the top of each stat line below it (each begins with its mark); None when there is no white line or the box
/// is narrower than a description of equipment. Follows `_stat_tops`.
pub(super) fn stat_tops(area: View) -> Option<(usize, Vec<usize>)> {
    if area.width() < WIDTH {
        return None;
    }
    let line = LINE.take_while(|row| *row < area.height()).find(|row| across(area, 0..WIDTH).row(*row).iter().all(|pixel| *pixel == WHITE))?;
    let marked = |top: &usize| top + HEIGHT <= area.height() && across(area, MARK).row(top + MARK_ROW).iter().all(|pixel| *pixel == CAN);
    Some((line, (0..).map(|n| line + STATS + n * PITCH).take_while(marked).collect()))
}

/// What a stat line shows: a number, or a word of `TYPES` or `SPEEDS`, None when that does not read.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Shown {
    Number(i64),
    Word(Option<&'static str>),
}

/// A line's label, what it shows, and how much was added to it.
struct StatLine {
    label: String,
    shown: Shown,
    added: i64,
}

/// Why something of a line does not read, and its label as far as that reads.
type Why = (&'static str, String);

/// A stat line, None when it does not read. Of Type and Attack Speed, whose value is a word, a label that reads is given also when the word does not; the
/// reason stands beside it. Follows `_line`.
fn line(area: View, context: &Context) -> Result<(Option<StatLine>, Option<Why>), Fault> {
    let gave_up = |code, label: &str| Ok((None, Some((code, label.to_owned()))));
    let Some(parts) = parts(area, context)? else { return gave_up("no_value", "") };
    let Some(label) = parts.label.strip_suffix(':') else { return gave_up("label_unread", "") };
    let values = texts(Letters::Bold12, parts.white.view(), context)?;
    if label == TYPE || label == SPEED {
        let words: &[&'static str] = if label == TYPE { &TYPES } else { &SPEEDS };
        let mut known = values.iter().filter_map(|value| words.iter().find(|word| *word == value));
        let word = if let (Some(word), None) = (known.next(), known.next()) { Some(*word) } else { None };
        let why = word.is_none().then(|| ("word_unread", label.to_owned()));
        return Ok((Some(StatLine { label: label.to_owned(), shown: Shown::Word(word), added: 0 }), why));
    }
    let total = if let [value] = values.as_slice() { number(value) } else { None };
    let Some(total) = total else { return gave_up("value_unread", label) };
    let read = |added| Ok((Some(StatLine { label: label.to_owned(), shown: Shown::Number(total), added }), None));
    if !any(right_of(parts.cream.view(), parts.last + 1)) {
        return read(0);
    }
    match base_and_change(&parts, context)? {
        Some((base, change)) if base.checked_add(change) == Some(total) => read(change),
        Some(_) => gave_up("sum_differs", label),
        None => gave_up("change_unread", label),
    }
}

/// What an equipment description says, where only the words after Type and Attack Speed may be unread.
#[derive(Debug, Clone, PartialEq, Eq)]
pub(super) struct Lines {
    /// The word after Type, None when it does not read.
    pub kind: Option<&'static str>,
    /// The word after Attack Speed; the outer None where there is no such line.
    speed: Option<Option<&'static str>>,
    requirements: Vec<(String, i64)>,
    jobs: Vec<String>,
    pub stats: Vec<Stat>,
    pub enhancements: i64,
    /// Where the description ends, in rows from the name's top.
    pub end: usize,
}

impl Lines {
    /// The equipment, when every word was read too. Follows `_whole`.
    pub fn whole(&self) -> Option<Equipment> {
        let attack_speed = match self.speed {
            Some(word) => Some(word?.to_owned()),
            None => None,
        };
        Some(Equipment {
            kind: self.kind?.to_owned(),
            attack_speed,
            requirements: self.requirements.clone(),
            jobs: self.jobs.clone(),
            stats: self.stats.clone(),
            enhancements: self.enhancements,
        })
    }
}

/// The lines of the description that begins at the area's corner, None when anything but a word does not read; and the parts that do not, with their
/// places in the area. Follows `_equipment_lines`.
pub(super) fn equipment_lines(area: View, context: &Context) -> Result<(Option<Lines>, Vec<Unread>), Fault> {
    let Some((white, tops)) = stat_tops(area) else { return Ok((None, Vec::new())) };
    let needs = (0..REQUIREMENTS.len()).map(|n| {
        let top = white - REQUIREMENTS_ABOVE + REQUIREMENT_PITCH * n;
        requirement(area.cut(Area { top, left: NUMBER.start, height: REQUIREMENT_HEIGHT, width: NUMBER.len() }), context)
    });
    let needs: Vec<Option<i64>> = needs.collect();
    let jobs = jobs(down(area, white - JOBS_ABOVE..white - JOBS_ABOVE + JOBS_HEIGHT));
    let (mut lines, mut why) = (Vec::new(), Vec::new());
    for top in &tops {
        let (read, told) = line(area.cut(Area { top: *top, left: TEXT, height: HEIGHT, width: WIDTH - TEXT }), context)?;
        lines.push(read);
        why.push(told);
    }
    let unread = unread_lines(white, &tops, &lines, &why, &needs, jobs.is_some());
    Ok((read_lines(white, lines, &needs, jobs), unread))
}

fn read_lines(white: usize, lines: Vec<Option<StatLine>>, needs: &[Option<i64>], jobs: Option<Vec<String>>) -> Option<Lines> {
    let end = white + STATS + PITCH * lines.len();
    let lines = lines.into_iter().collect::<Option<Vec<_>>>()?;
    let requirements = REQUIREMENTS.iter().zip(needs).map(|(name, need)| Some(((*name).to_owned(), (*need)?))).collect::<Option<_>>()?;
    let jobs = jobs?;
    // Without the last line, some could be hidden.
    let (LAST_LINE, Shown::Number(enhancements)) = lines.last().map(|last| (last.label.as_str(), last.shown))? else { return None };
    // Of two lines with one label the last counts, as in Python's dictionary.
    let word = |label: &str| lines.iter().rfind(|line| line.label == label).map(|line| if let Shown::Word(word) = line.shown { word } else { None });
    let (kind, speed) = (word(TYPE)?, word(SPEED));
    let stats = lines.into_iter().filter(|line| line.label != LAST_LINE).filter_map(|line| match line.shown {
        Shown::Number(total) => Some(Stat { name: line.label, total, added: line.added }),
        Shown::Word(_) => None,
    });
    Some(Lines { kind, speed, requirements, jobs, stats: stats.collect(), enhancements, end })
}

/// What did not read. Nothing where no line of stats has its mark: some items of the Cash Shop show none, and scenery below another item's box can look
/// like the white line. Follows `_unread_lines`.
fn unread_lines(white: usize, tops: &[usize], lines: &[Option<StatLine>], why: &[Option<Why>], needs: &[Option<i64>], jobs: bool) -> Vec<Unread> {
    let (Some(first), Some(last)) = (tops.first(), tops.last()) else { return Vec::new() };
    let place = |left: usize, top: usize, width: usize, height: usize| Some((left as i64, top as i64, width as i64, height as i64));
    let whole = |number: usize| Fact::Whole(number as i64);
    let counted = [("lines", whole(tops.len())), ("read", whole(why.iter().filter(|why| why.is_none()).count()))];
    let mut found = Vec::new();
    for (n, (need, _)) in REQUIREMENTS.iter().zip(needs).enumerate().filter(|(_, (_, number))| number.is_none()) {
        let top = white - REQUIREMENTS_ABOVE + REQUIREMENT_PITCH * n;
        found.push(Unread { part: "requirement", code: "unread", facts: vec![("need", Fact::Word(need))], place: place(NUMBER.start, top, NUMBER.len(), REQUIREMENT_HEIGHT) });
    }
    if !jobs {
        found.push(Unread { part: "jobs", code: "unread", facts: vec![], place: place(0, white - JOBS_ABOVE, WIDTH, JOBS_HEIGHT) });
    }
    for (n, (top, why)) in tops.iter().zip(why).enumerate() {
        let Some((code, label)) = why else { continue };
        // What else a label reads as is not passed on.
        let known = LABELS.iter().find(|known| *known == label).map(|known| ("stat", Fact::Word(known)));
        let facts = std::iter::once(("line", whole(n + 1))).chain(known).chain(counted).collect();
        found.push(Unread { part: "stat", code, facts, place: place(TEXT, *top, WIDTH - TEXT, HEIGHT) });
    }
    // An item of the Cash Shop can show its Type alone, and lacks nothing: only a piece that shows a stat has the last line.
    let labels: Option<Vec<&str>> = lines.iter().map(|line| Some(line.as_ref()?.label.as_str())).collect();
    if let Some(labels) = labels.filter(|labels| labels.iter().any(|label| ![TYPE, SPEED, LAST_LINE].contains(label))) {
        let code = match (labels.last() == Some(&LAST_LINE), labels.contains(&TYPE)) {
            (false, _) => Some("no_last_line"),
            (true, false) => Some("no_type"),
            (true, true) => None,
        };
        found.extend(code.map(|code| Unread { part: "stats", code, facts: counted.to_vec(), place: place(0, *first, WIDTH, last + HEIGHT - first) }));
    }
    found
}

/// The words of a set of Python's, sorted.
fn sorted<const N: usize>(mut words: [&'static str; N]) -> [&'static str; N] {
    words.sort_unstable();
    words
}

crate::constants::constants! {
    "descriptions:TYPES" => sorted(TYPES),
    "descriptions:SPEEDS" => sorted(SPEEDS),
    "descriptions:LAST_LINE" => LAST_LINE,
    "descriptions:LABELS" => sorted(LABELS),
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_value_is_a_number_with_or_without_its_sign() {
        assert_eq!(["12", "+12", "-3", "5%", "+5%"].map(number), [Some(12), Some(12), Some(-3), Some(5), Some(5)]);
        assert_eq!(["", "+", "%", "1%2", "--3", "+-3", "12a"].map(number), [None; 7]);
        assert_eq!((signed("+3"), signed("-3"), signed("3"), signed("+")), (Some(3), Some(-3), None, None));
        // One that is too large to hold does not read. Python has no such limit.
        assert_eq!(["9223372036854775807", "+9223372036854775808", "9223372036854775808%"].map(number), [Some(i64::MAX), None, None]);
    }

    /// No digit is another one with some of its pixels hidden, so a partly covered digit is not read as a different one.
    #[test]
    fn a_requirement_s_digit_is_never_a_part_of_another() {
        for letters in [picture::LetterSet::Crossover, picture::LetterSet::Windows] {
            let all = DIGITS.of(letters);
            assert_eq!(all.iter().map(|(digit, _)| *digit).collect::<String>(), "0123456789");
            for (a, whole) in all {
                for (b, other) in all.iter().filter(|(b, other)| b != a && other.width() == whole.width()) {
                    let beyond = other.view().rows().flatten().zip(whole.view().rows().flatten()).any(|(other, whole)| other[0] != 0 && whole[0] == 0);
                    assert!(beyond, "{b} is a part of {a}");
                }
            }
        }
    }
}
