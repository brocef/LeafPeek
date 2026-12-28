//! Reads the TOML that Cargo's files and `approved.toml` are written in, as Python's `tomllib` does. A date is `Other`, since no rule asks for one.

use std::collections::BTreeMap;

pub type Table = BTreeMap<String, Toml>;

#[derive(Debug, Clone, PartialEq)]
pub enum Toml {
    Text(String),
    Truth(bool),
    /// A number or a date.
    Other,
    List(Vec<Toml>),
    Table(Table, Made),
}

/// How a table came to be, which says what may still be added to it.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Made {
    /// Only named on the way to another, so that its own head may still come.
    OnTheWay,
    /// By its head, `[name]`.
    ByHead,
    /// By a key with points, `name.key = …`.
    ByKey,
    /// In one line, `{ … }`: finished.
    InLine,
}

/// It is no TOML.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Broken;

type Read<T> = Result<T, Broken>;

struct Reading<'a> {
    text: &'a [char],
    at: usize,
}

/// The table in `within` that these names lead to; one that is not there is made. A list of tables means its newest.
fn inside<'a>(within: &'a mut Table, names: &[String], made: Made) -> Read<&'a mut Table> {
    let Some((name, rest)) = names.split_first() else { return Ok(within) };
    let next = within.entry(name.clone()).or_insert_with(|| Toml::Table(Table::new(), made));
    let next = if made == Made::OnTheWay && matches!(next, Toml::List(_)) {
        let Toml::List(all) = next else { return Err(Broken) };
        all.last_mut().ok_or(Broken)?
    } else {
        next
    };
    match next {
        Toml::Table(_, Made::InLine) => Err(Broken),
        Toml::Table(_, Made::ByHead) if made == Made::ByKey => Err(Broken),
        Toml::Table(table, _) => inside(table, rest, made),
        _ => Err(Broken),
    }
}

impl Reading<'_> {
    fn peek(&self) -> Option<char> {
        self.text.get(self.at).copied()
    }

    fn has(&self, word: &str) -> bool {
        word.chars().enumerate().all(|(number, letter)| self.text.get(self.at + number) == Some(&letter))
    }

    fn takes(&mut self, word: &str) -> bool {
        let has = self.has(word);
        if has {
            self.at += word.chars().count();
        }
        has
    }

    fn needs(&mut self, word: &str) -> Read<()> {
        if self.takes(word) { Ok(()) } else { Err(Broken) }
    }

    fn next(&mut self) -> Read<char> {
        let letter = self.peek().ok_or(Broken)?;
        self.at += 1;
        Ok(letter)
    }

    fn blanks(&mut self) {
        while matches!(self.peek(), Some(' ' | '\t')) {
            self.at += 1;
        }
    }

    /// A remark, if one begins here, up to the end of its line.
    fn remark(&mut self) -> Read<()> {
        if self.peek() == Some('#') {
            while let Some(letter) = self.peek().filter(|letter| *letter != '\n') {
                if letter != '\t' && (letter < ' ' || letter == '\u{7f}') {
                    return Err(Broken);
                }
                self.at += 1;
            }
        }
        Ok(())
    }

    /// Everything up to the next thing that says something, over several lines.
    fn gap(&mut self) -> Read<()> {
        loop {
            self.blanks();
            self.remark()?;
            if !self.takes("\n") {
                return Ok(());
            }
        }
    }

    fn key(&mut self) -> Read<Vec<String>> {
        let mut names = Vec::new();
        loop {
            self.blanks();
            names.push(match self.peek() {
                Some('"') if !self.has("\"\"\"") => self.basic(false)?,
                Some('\'') if !self.has("'''") => self.literal(false)?,
                _ => {
                    let from = self.at;
                    while self.peek().is_some_and(|letter| letter.is_ascii_alphanumeric() || letter == '-' || letter == '_') {
                        self.at += 1;
                    }
                    let name = self.text.get(from..self.at).filter(|name| !name.is_empty()).ok_or(Broken)?;
                    name.iter().collect()
                }
            });
            self.blanks();
            if !self.takes(".") {
                return Ok(names);
            }
        }
    }

    /// A text between single quotes, or three of them, which stands as it is.
    fn literal(&mut self, long: bool) -> Read<String> {
        let quote = if long { "'''" } else { "'" };
        self.needs(quote)?;
        if long {
            self.takes("\n");
        }
        let mut found = String::new();
        while !self.takes(quote) {
            found.push(self.shown(long)?);
        }
        self.quotes_at_the_end(long, '\'', &mut found);
        Ok(found)
    }

    /// The letter here, if it may stand in a text.
    fn shown(&mut self, long: bool) -> Read<char> {
        match self.next()? {
            '\n' if long => Ok('\n'),
            letter if letter != '\t' && (letter < ' ' || letter == '\u{7f}') => Err(Broken),
            letter => Ok(letter),
        }
    }

    /// Up to two quotes can stand just before the three that end a long text.
    fn quotes_at_the_end(&mut self, long: bool, quote: char, found: &mut String) {
        for _ in 0..2 {
            if long && self.peek() == Some(quote) {
                self.at += 1;
                found.push(quote);
            }
        }
    }

    fn basic(&mut self, long: bool) -> Read<String> {
        let quote = if long { "\"\"\"" } else { "\"" };
        self.needs(quote)?;
        if long {
            self.takes("\n");
        }
        let mut found = String::new();
        while !self.takes(quote) {
            if self.takes("\\") {
                self.escaped(long, &mut found)?;
            } else {
                found.push(self.shown(long)?);
            }
        }
        self.quotes_at_the_end(long, '"', &mut found);
        Ok(found)
    }

    fn escaped(&mut self, long: bool, found: &mut String) -> Read<()> {
        let letter = self.next()?;
        found.push(match letter {
            'b' => '\u{8}',
            't' => '\t',
            'n' => '\n',
            'f' => '\u{c}',
            'r' => '\r',
            '"' | '\\' => letter,
            'u' | 'U' => {
                let digits = if letter == 'u' { 4 } else { 8 };
                let code = self.text.get(self.at..self.at + digits).ok_or(Broken)?;
                let code = code.iter().try_fold(0, |code, digit| Some(code * 16 + digit.to_digit(16)?)).ok_or(Broken)?;
                self.at += digits;
                char::from_u32(code).ok_or(Broken)?
            }
            ' ' | '\t' | '\n' if long => {
                // The line goes on at its next letter
                if letter != '\n' {
                    self.blanks();
                    self.needs("\n")?;
                }
                while matches!(self.peek(), Some(' ' | '\t' | '\n')) {
                    self.at += 1;
                }
                return Ok(());
            }
            _ => return Err(Broken),
        });
        Ok(())
    }

    fn value(&mut self) -> Read<Toml> {
        Ok(match self.peek().ok_or(Broken)? {
            '"' => Toml::Text(self.basic(self.has("\"\"\""))?),
            '\'' => Toml::Text(self.literal(self.has("'''"))?),
            '[' => self.list()?,
            '{' => self.in_line()?,
            _ if self.takes("true") => Toml::Truth(true),
            _ if self.takes("false") => Toml::Truth(false),
            _ => self.other()?,
        })
    }

    fn list(&mut self) -> Read<Toml> {
        self.needs("[")?;
        let mut found = Vec::new();
        loop {
            self.gap()?;
            if self.takes("]") {
                return Ok(Toml::List(found));
            }
            found.push(self.value()?);
            self.gap()?;
            if !self.takes(",") {
                self.needs("]")?;
                return Ok(Toml::List(found));
            }
        }
    }

    fn in_line(&mut self) -> Read<Toml> {
        self.needs("{")?;
        let mut table = Table::new();
        self.blanks();
        if !self.takes("}") {
            loop {
                self.pair(&mut table)?;
                self.blanks();
                if self.takes("}") {
                    break;
                }
                self.needs(",")?;
            }
        }
        Ok(Toml::Table(table, Made::InLine))
    }

    fn pair(&mut self, table: &mut Table) -> Read<()> {
        let names = self.key()?;
        self.needs("=")?;
        self.blanks();
        let value = self.value()?;
        let (last, before) = names.split_last().ok_or(Broken)?;
        let table = inside(table, before, Made::ByKey)?;
        if table.insert(last.clone(), value).is_some() { Err(Broken) } else { Ok(()) }
    }

    /// A number or a date: only that it can be one.
    fn other(&mut self) -> Read<Toml> {
        let from = self.at;
        while self.peek().is_some_and(|letter| letter.is_ascii_alphanumeric() || matches!(letter, '+' | '-' | '.' | '_' | ':')) {
            self.at += 1;
        }
        let word: String = self.text.get(from..self.at).unwrap_or_default().iter().collect();
        let plain = word.trim_start_matches(['+', '-']);
        let is = plain.starts_with(|first: char| first.is_ascii_digit()) || plain == "inf" || plain == "nan";
        if is { Ok(Toml::Other) } else { Err(Broken) }
    }

    fn head(&mut self, all: &mut Table) -> Read<Vec<String>> {
        let many = self.takes("[[");
        if !many {
            self.needs("[")?;
        }
        let names = self.key()?;
        self.needs(if many { "]]" } else { "]" })?;
        let (last, before) = names.split_last().ok_or(Broken)?;
        let table = inside(all, before, Made::OnTheWay)?;
        if many {
            let new = Toml::Table(Table::new(), Made::ByHead);
            match table.entry(last.clone()).or_insert_with(|| Toml::List(Vec::new())) {
                Toml::List(all) if all.iter().all(|one| matches!(one, Toml::Table(_, Made::ByHead))) => all.push(new),
                _ => return Err(Broken),
            }
        } else {
            match table.entry(last.clone()).or_insert_with(|| Toml::Table(Table::new(), Made::OnTheWay)) {
                Toml::Table(_, made @ Made::OnTheWay) => *made = Made::ByHead,
                _ => return Err(Broken),
            }
        }
        Ok(names)
    }
}

/// The table that a head names, to write its pairs into: of a list, the newest.
fn headed<'a>(all: &'a mut Table, names: &[String]) -> Read<&'a mut Table> {
    let Some((name, rest)) = names.split_first() else { return Ok(all) };
    match all.get_mut(name) {
        Some(Toml::Table(table, _)) => headed(table, rest),
        Some(Toml::List(all)) => match all.last_mut() {
            Some(Toml::Table(table, _)) => headed(table, rest),
            _ => Err(Broken),
        },
        _ => Err(Broken),
    }
}

pub fn read(text: &str) -> Read<Table> {
    let text: Vec<char> = text.replace("\r\n", "\n").chars().collect();
    let mut reading = Reading { text: &text, at: 0 };
    let (mut all, mut here) = (Table::new(), Vec::new());
    loop {
        reading.gap()?;
        match reading.peek() {
            None => return Ok(all),
            Some('[') => here = reading.head(&mut all)?,
            Some(_) => reading.pair(headed(&mut all, &here)?)?,
        }
        reading.blanks();
        reading.remark()?;
        if reading.peek().is_some() {
            reading.needs("\n")?;
        }
    }
}
