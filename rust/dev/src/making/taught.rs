//! What lines of ink teach, for the comparison with Python (`tools/answers_making_letters.py` says what a case holds).

use types::{Json, Object};

use super::bold_learning::{self, Line, Size, Stop};
use super::groups::Known;
use super::letter_files::ink;
use super::minimap_font::{self, Title};

fn known(case: &Json) -> Option<Known> {
    let letters = case.get("known")?.object()?.iter().map(|(letter, rows)| Some((letter.to_owned(), ink(rows)?)));
    Some(Known(letters.collect::<Option<_>>()?))
}

fn title(case: &Json) -> Option<Result<Object, String>> {
    let line = |line: &Json| {
        let [rows, text] = line.list()? else { return None };
        Some((ink(rows)?, text.text()?.to_owned()))
    };
    let lines = case.get("lines")?.list()?.iter().map(line).collect::<Option<Vec<_>>>()?;
    let before = Title { letters: known(case)?, ..Title::default() };
    let learned = minimap_font::learn(&lines, &before);
    Some(learned.map(|(title, unsettled)| Object::new().with("letters", title.dump()).with("unsettled", unsettled)))
}

fn bold(case: &Json) -> Option<Result<Object, String>> {
    let line = |line: &Json| {
        let texts = line.get("candidates")?.list()?.iter().map(|text| text.text().map(str::to_owned));
        Some(Line {
            ink: ink(line.get("rows")?)?,
            candidates: texts.collect::<Option<_>>()?,
            label: line.get("label")?.text()?.to_owned(),
            table: line.get("table")?.truth()?,
            item: line.get("item")?.list()?.iter().map(Json::whole).collect::<Option<_>>()?,
            improved: line.get("improved")?.truth()?,
        })
    };
    let lines = case.get("lines")?.list()?.iter().map(line).collect::<Option<Vec<_>>>()?;
    let size = if case.get("size")?.whole()? == 14 { Size::Bold14 } else { Size::Bold12 };
    let learned = bold_learning::learn(&lines, known(case)?, size);
    Some(learned.map_err(|(Stop::Clash(why) | Stop::Empty(why))| why).map(|learned| {
        let report: Json = learned.report.into_iter().map(|(label, outcome)| Json::from(vec![label, outcome])).collect();
        let notes: Vec<String> = learned.note.map(str::to_owned).into_iter().collect();
        Object::new().with("letters", bold_learning::dumped(&learned.written)).with("report", report).with("notes", notes).with("one_text", learned.one_text)
    }))
}

/// The answer to a case; None for one that cannot be read.
pub fn answer(case: &Json) -> Option<Json> {
    let learned = if case.get("learn")?.text()? == "title" { title(case)? } else { bold(case)? };
    Some(learned.unwrap_or_else(|why| Object::new().with("stop", why)).into())
}
