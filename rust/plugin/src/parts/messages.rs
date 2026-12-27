//! What a part sends to the host, whether it can be made at all, and which ids it can send back.

use super::*;

/// How a display sends an id: by a click, with what was typed, or with the row at which a page begins.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum Kind {
    Click,
    Input,
    Page,
}

/// One id that a part can send, and what it does. None does nothing by itself: a click then goes to `Plugin::clicked`.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Sends<'a, A> {
    pub kind: Kind,
    pub id: &'a str,
    pub action: Option<&'a A>,
    /// One of several choices, whose action is told which.
    pub choice: bool,
}

impl<'a, A> Sends<'a, A> {
    fn click(id: &'a str, action: Option<&'a A>) -> Self {
        Self { kind: Kind::Click, id, action, choice: false }
    }

    fn button(button: &'a Button<A>) -> Self {
        Self::click(button.key(), Some(&button.action))
    }
}

/// The host's own check of one part, as Python's kit asks it when a part is made.
fn checked(part: Object) -> Result<(), Wrong> {
    check::check_part(&part.into(), &At::NOWHERE, &mut Count::default()).map(|_| ())
}

/// A chart with one of its pieces alone, by which Python checks the piece.
fn chart_of(name: &str, piece: impl Into<Json>) -> Object {
    let mut found = Object::new().with("type", "chart").with("series", Json::List(Vec::new()));
    found.set(name, piece);
    found
}

impl<A> TableRow<A> {
    pub fn message(&self) -> Json {
        let mut found = Object::new().with("cells", self.cells.iter().map(Value::message).collect::<Json>());
        put(&mut found, "id", self.id.as_deref());
        put(&mut found, "tone", self.tone.as_deref());
        if !self.detail.is_empty() {
            found.set("detail", self.detail.iter().map(|part| Json::from(part.message())).collect::<Json>());
        }
        found.into()
    }

    fn check(&self) -> Result<(), Wrong> {
        self.cells.iter().try_for_each(Value::check)?;
        self.detail.iter().try_for_each(Part::check)?;
        if self.action.is_some() && self.id.is_none() {
            return Err(Wrong::new("ValueError", "a table row with an action needs an id"));
        }
        checked(Object::new().with("type", "table").with("columns", vec![""; self.cells.len().max(1)]).with("rows", vec![self.message()]))
    }

    fn sends<'a>(&'a self, found: &mut Vec<Sends<'a, A>>) {
        found.extend(self.id.as_deref().map(|id| Sends::click(id, self.action.as_ref())));
        found.extend(self.cells.iter().filter_map(Value::button).map(Sends::button));
        self.detail.iter().for_each(|part| part.sends(found));
    }
}

impl Chart {
    pub fn message(&self) -> Object {
        let mut found = Object::new().with("type", "chart").with("series", self.series.iter().map(Series::message).collect::<Json>());
        put(&mut found, "title", self.title.as_deref());
        put(&mut found, "kind", self.kind.as_deref());
        put(&mut found, "unit", self.unit.as_deref());
        put(&mut found, "range", self.range);
        put(&mut found, "end", self.end);
        put(&mut found, "empty", self.empty.as_deref());
        put(&mut found, "tone", self.tone.as_deref());
        put(&mut found, "band", self.band.as_ref().map(Band::message));
        if !self.references.is_empty() {
            found.set("references", self.references.iter().map(Reference::message).collect::<Json>());
        }
        if !self.ranges.is_empty() {
            found.set("ranges", self.ranges.iter().map(TimeRange::message).collect::<Json>());
        }
        if let Some((low, high)) = self.clip {
            let mut clip = Object::new();
            put(&mut clip, "low", low);
            put(&mut clip, "high", high);
            found.set("clip", clip);
        }
        found
    }

    fn check_pieces(&self) -> Result<(), Wrong> {
        self.series.iter().try_for_each(|series| checked(chart_of("series", vec![series.message()])))?;
        self.band.iter().try_for_each(|band| checked(chart_of("band", band.message())))?;
        self.references.iter().try_for_each(|reference| checked(chart_of("references", vec![reference.message()])))?;
        self.ranges.iter().try_for_each(|range| checked(chart_of("ranges", vec![range.message()])))
    }
}

impl<A> Row<A> {
    fn message(&self) -> Object {
        let piece = |piece: &Piece<A>| match piece {
            Piece::Text(text) => Json::from(Object::new().with("text", text.as_str())),
            Piece::Button(button) => Object::new().with("button", button.text.as_str()).with("id", button.key()).into(),
        };
        let pieces: Json = self.parts.iter().map(piece).collect();
        if !self.typed() {
            return Object::new().with("parts", pieces).with("colour", self.colour.as_deref().unwrap_or(OLD_ROW));
        }
        let mut found = Object::new().with("type", "row").with("pieces", pieces);
        put(&mut found, "mono", self.mono.then_some(true));
        put(&mut found, "wrap", self.wrap.then_some(true));
        // Python leaves an empty mark or tone out here, and only here.
        put(&mut found, "mark", self.mark.as_deref().filter(|mark| !mark.is_empty()));
        put(&mut found, "tone", self.tone.as_deref().filter(|tone| !tone.is_empty()));
        found
    }
}

impl<A> Table<A> {
    fn message(&self) -> Object {
        let columns: Json = self.columns.iter().map(|column| column.as_str().into()).collect();
        let mut found = Object::new().with("type", "table").with("columns", columns).with("rows", self.rows.iter().map(TableRow::message).collect::<Json>());
        put(&mut found, "title", self.title.as_deref());
        put(&mut found, "empty", self.empty.as_deref());
        put(&mut found, "id", self.id.as_deref());
        put(&mut found, "total", self.total);
        put(&mut found, "offset", self.offset);
        put(&mut found, "tone", self.tone.as_deref());
        if self.id.is_some() {
            found.set("offset", self.offset); // null when the plugin forgot it, which is refused
        }
        if let Some(column) = self.sort {
            let mut sort = Object::new().with("column", column);
            put(&mut sort, "descending", self.descending.then_some(true));
            found.set("sort", sort);
        }
        found
    }
}

impl<A> Part<A> {
    /// The part as the protocol sends it.
    pub fn message(&self) -> Object {
        let of = |kind: &str| Object::new().with("type", kind);
        let (mut found, tone) = match self {
            Self::Row(part) => return part.message(),
            Self::Table(part) => return part.message(),
            Self::Chart(part) => return part.message(),
            Self::Pairs(part) => {
                let pair = |(label, value): &(String, Value<A>)| Json::from(Object::new().with("label", label.as_str()).with("value", value.message()));
                (of("pairs").with("pairs", part.pairs.iter().map(pair).collect::<Json>()), &part.tone)
            }
            Self::Stat(part) => (of("stat").with("label", part.label.as_str()).with("value", part.value.message()), &part.tone),
            Self::Progress(part) => {
                let mut found = of("progress").with("label", part.label.as_str()).with("fraction", part.fraction);
                put(&mut found, "text", part.text.as_deref());
                (found, &part.tone)
            }
            Self::Notice(part) => (of("notice").with("text", part.text.as_str()), &part.tone),
            Self::Section(part) => {
                let parts: Json = part.parts.iter().map(|part| part.message().into()).collect();
                let mut found = of("section").with("title", part.title.as_str()).with("parts", parts);
                put(&mut found, "folded", part.folded.then_some(true));
                (found, &part.tone)
            }
            Self::Chips(part) => {
                let mut found = of("chips").with("choices", part.choices.iter().map(Choice::message).collect::<Json>());
                put(&mut found, "chosen", part.chosen.as_deref());
                (found, &part.tone)
            }
            Self::Input(part) => {
                let mut found = of("input").with("id", part.id.as_str()).with("button", part.button.as_str());
                put(&mut found, "placeholder", part.placeholder.as_deref());
                put(&mut found, "value", part.value.as_deref());
                (found, &part.tone)
            }
        };
        put(&mut found, "tone", tone.as_deref());
        found
    }

    /// Whether Python would let it be made: what is inside it first, then the part itself.
    pub fn check(&self) -> Result<(), Wrong> {
        match self {
            Self::Row(row) if row.colour.is_some() && (row.tone.is_some() || row.mark.is_some() || row.wrap) => {
                return Err(Wrong::new("TypeError", "a Row has a colour (today's row) or a tone, mark and wrap, not both"));
            }
            Self::Row(row) if !row.typed() => return Ok(()), // the host checks today's row, and the kit does not
            Self::Pairs(part) => part.pairs.iter().try_for_each(|(_, value)| value.check())?,
            Self::Stat(part) => part.value.check()?,
            Self::Table(part) => {
                part.rows.iter().try_for_each(TableRow::check)?;
                if part.page.is_some() && part.id.is_none() {
                    return Err(Wrong::new("ValueError", "a table that pages needs an id, total and offset"));
                }
            }
            Self::Section(part) => part.parts.iter().try_for_each(Self::check)?,
            Self::Chart(part) => part.check_pieces()?,
            Self::Chips(part) => {
                part.choices.iter().try_for_each(|choice| checked(Object::new().with("type", "chips").with("choices", vec![choice.message()])))?;
            }
            Self::Row(_) | Self::Progress(_) | Self::Notice(_) | Self::Input(_) => {}
        }
        checked(self.message())
    }

    /// Every id that it can send, in the order in which Python lists them (`actions`).
    pub fn sends<'a>(&'a self, found: &mut Vec<Sends<'a, A>>) {
        match self {
            Self::Row(row) => found.extend(row.parts.iter().filter_map(|piece| if let Piece::Button(button) = piece { Some(Sends::button(button)) } else { None })),
            Self::Pairs(part) => found.extend(part.pairs.iter().filter_map(|(_, value)| value.button()).map(Sends::button)),
            Self::Stat(part) => found.extend(part.value.button().map(Sends::button)),
            Self::Table(part) => {
                found.extend(part.id.as_deref().map(|id| Sends { kind: Kind::Page, ..Sends::click(id, part.page.as_ref()) }));
                part.rows.iter().for_each(|row| row.sends(found));
            }
            Self::Section(part) => part.parts.iter().for_each(|part| part.sends(found)),
            Self::Chips(part) => found.extend(part.choices.iter().map(|choice| Sends { choice: true, ..Sends::click(&choice.id, part.action.as_ref()) })),
            Self::Input(part) => found.push(Sends { kind: Kind::Input, ..Sends::click(&part.id, Some(&part.action)) }),
            Self::Progress(_) | Self::Notice(_) | Self::Chart(_) => {}
        }
    }
}
