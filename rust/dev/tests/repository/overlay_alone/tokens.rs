//! A file of Rust taken apart into its words, signs and texts, each with its line, and without comments and tests. So a call is found however it is spread over lines, and none in a comment.

/// One thing in the source. Of a text what stands between its quotes, as it is written there.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Thing {
    Word(String),
    Sign(char),
    Text(String),
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Token {
    pub thing: Thing,
    pub line: usize,
}

impl Token {
    pub fn word(&self) -> &str {
        if let Thing::Word(word) = &self.thing { word } else { "" }
    }

    fn is(&self, sign: char) -> bool {
        self.thing == Thing::Sign(sign)
    }
}

pub fn of_a_word(letter: char) -> bool {
    letter.is_alphanumeric() || letter == '_'
}

/// The place behind the text that begins at `from`, just after its first quote, and what is in it.
fn text(letters: &[char], from: usize, raw: Option<usize>) -> Result<(usize, String), String> {
    let mut at = from;
    while let Some(letter) = letters.get(at) {
        match (letter, raw) {
            ('\\', None) => at += 1, // whatever stands behind it does not end the text
            ('"', None) => return Ok((at + 1, letters[from..at].iter().collect())),
            ('"', Some(signs)) if letters[at + 1..].iter().take_while(|letter| **letter == '#').count() >= signs => {
                return Ok((at + 1 + signs, letters[from..at].iter().collect()));
            }
            _ => {}
        }
        at += 1;
    }
    Err("a text without an end".to_owned())
}

/// The error: it is no Rust that this understands, so nothing can be said of the file.
pub fn tokens(source: &str) -> Result<Vec<Token>, String> {
    let letters: Vec<char> = source.chars().collect();
    let next = |at: usize| letters.get(at).copied().unwrap_or(' ');
    let (mut found, mut at, mut line, mut counted) = (Vec::new(), 0, 1, 0);
    while at < letters.len() {
        line += letters[counted..at].iter().filter(|letter| **letter == '\n').count();
        counted = at;
        let letter = letters[at];
        let mut put = |thing| found.push(Token { thing, line });
        if letter.is_whitespace() {
            at += 1;
        } else if letter == '/' && next(at + 1) == '/' {
            at += letters[at..].iter().take_while(|letter| **letter != '\n').count();
        } else if letter == '/' && next(at + 1) == '*' {
            let mut deep = 0;
            loop {
                match (next(at), next(at + 1)) {
                    _ if at >= letters.len() => return Err(format!("line {line}: a comment without an end")),
                    ('/', '*') => (deep, at) = (deep + 1, at + 2),
                    ('*', '/') => (deep, at) = (deep - 1, at + 2),
                    _ => at += 1,
                }
                if deep == 0 {
                    break;
                }
            }
        } else if of_a_word(letter) {
            let word: String = letters[at..].iter().take_while(|letter| of_a_word(**letter)).collect();
            at += word.chars().count();
            let signs = letters[at..].iter().take_while(|letter| **letter == '#').count();
            let raw = ["r", "br", "cr"].contains(&word.as_str()) && next(at + signs) == '"';
            if raw || ["b", "c"].contains(&word.as_str()) && next(at) == '"' {
                let (end, inside) = text(&letters, at + 1 + if raw { signs } else { 0 }, raw.then_some(signs)).map_err(|why| format!("line {line}: {why}"))?;
                put(Thing::Text(inside));
                at = end;
            } else if word == "r" && signs == 1 {
                at += 1; // `r#name` is the name
            } else {
                put(Thing::Word(word));
            }
        } else if letter == '"' {
            let (end, inside) = text(&letters, at + 1, None).map_err(|why| format!("line {line}: {why}"))?;
            put(Thing::Text(inside));
            at = end;
        } else if letter == '\'' && next(at + 1) == '\\' {
            at += 3 + letters.iter().skip(at + 3).take_while(|letter| **letter != '\'').count() + 1;
        } else if letter == '\'' && next(at + 2) == '\'' {
            at += 3;
        } else {
            put(Thing::Sign(letter)); // the quote of a lifetime too
            at += 1;
        }
    }
    Ok(found)
}

/// How many tokens from `from` on belong to the bracket that opens there.
fn bracket(tokens: &[Token], from: usize) -> Result<usize, String> {
    let mut deep = 0;
    for (count, token) in tokens[from..].iter().enumerate() {
        match token.thing {
            Thing::Sign('(' | '[' | '{') => deep += 1,
            Thing::Sign(')' | ']' | '}') => deep -= 1,
            _ => {}
        }
        if deep == 0 {
            return Ok(count + 1);
        }
    }
    Err(format!("line {}: a bracket without an end", tokens[from].line))
}

fn attribute(tokens: &[Token], at: usize) -> bool {
    tokens.get(at).is_some_and(|token| token.is('#')) && tokens.get(at + 1).is_some_and(|token| token.is('['))
}

/// Whether what follows is there in tests alone: `#[cfg(test)]` or `#[cfg(all(test, …))]`. Any other form counts as code that players get.
fn for_tests(tokens: &[Token], at: usize) -> bool {
    let word = |ahead: usize| tokens.get(at + ahead).map_or("", Token::word);
    let ends = |ahead: usize, signs: &[char]| signs.iter().any(|sign| tokens.get(at + ahead).is_some_and(|token| token.is(*sign)));
    attribute(tokens, at) && word(2) == "cfg" && (word(4) == "test" && ends(5, &[')']) || word(4) == "all" && word(6) == "test" && ends(7, &[',', ')']))
}

/// The end of the item that begins at `at`, and its name when it is a module in a file of its own. None for what is no item, such as a line within a function: that stays, since its end is not plain.
fn item(tokens: &[Token], mut at: usize) -> Result<Option<(usize, Option<String>)>, String> {
    while attribute(tokens, at) {
        at += 1 + bracket(tokens, at + 1)?;
    }
    let word = |at: usize| tokens.get(at).map_or("", Token::word);
    if word(at) == "pub" {
        at += 1;
        if tokens.get(at).is_some_and(|token| token.is('(')) {
            at += bracket(tokens, at)?;
        }
    }
    while ["unsafe", "async"].contains(&word(at)) || word(at) == "const" && ["fn", "unsafe", "async"].contains(&word(at + 1)) {
        at += 1;
    }
    let kind = word(at);
    let to_the_sign = ["use", "const", "static", "type"].contains(&kind);
    if !to_the_sign && !["mod", "fn", "struct", "enum", "trait", "impl"].contains(&kind) {
        return Ok(None);
    }
    let first = at;
    while let Some(token) = tokens.get(at) {
        match token.thing {
            Thing::Sign(';') => return Ok(Some((at + 1, (kind == "mod").then(|| word(first + 1).to_owned())))),
            Thing::Sign('{') if !to_the_sign => return Ok(Some((at + bracket(tokens, at)?, None))),
            Thing::Sign('(' | '[' | '{') => at += bracket(tokens, at)?,
            Thing::Sign(')' | ']' | '}') => return Ok(None),
            _ => at += 1,
        }
    }
    Err(format!("line {}: a test without an end", tokens[first].line))
}

/// The tokens without what is there in tests alone, and the names of the modules of tests that lie in files of their own.
pub fn without_tests(tokens: &[Token]) -> Result<(Vec<Token>, Vec<String>), String> {
    let (mut kept, mut modules, mut at) = (Vec::new(), Vec::new(), 0);
    while at < tokens.len() {
        if for_tests(tokens, at)
            && let Some((end, module)) = item(tokens, at)?
        {
            modules.extend(module);
            at = end;
        } else {
            kept.push(tokens[at].clone());
            at += 1;
        }
    }
    Ok((kept, modules))
}

/// The tokens as one line, without a space but between two words: so a piece of code can be compared, however it was written.
pub fn as_one(tokens: &[Token]) -> String {
    let mut line = String::new();
    for token in tokens {
        match &token.thing {
            Thing::Word(word) => {
                if line.ends_with(of_a_word) {
                    line.push(' ');
                }
                line += word;
            }
            Thing::Sign(sign) => line.push(*sign),
            Thing::Text(text) => line += &format!("\"{text}\""),
        }
    }
    line
}

#[test]
fn a_file_is_taken_apart_without_its_comments_and_tests() {
    let line = |source: &str| as_one(&without_tests(&tokens(source).unwrap()).unwrap().0);
    let same = [
        ("a // b\n/* c /* d */ e */ f", "a f"),
        (r##"r#"a"b"# "c\"d" b"e" 'f' '"' '\'' '\u{7f}' b'g' h"##, r#""a"b""c\"d""e"b h"#),
        ("fn a<'b>(c: &'b str) {}", "fn a<'b>(c:&'b str){}"),
        ("#[cfg(test)]\nmod tests { fn a() {} }\nfn b() {}", "fn b(){}"),
        ("#[cfg(all(test, unix))]\n#[allow(a)]\npub(crate) mod tests { }\nfn b() {}", "fn b(){}"),
        ("#[cfg(test)]\nuse a::{b, c};\nfn b() {}", "fn b(){}"),
        ("#[cfg(test)] const A: [B; 2] = [B {}, B {}]; fn b() {}", "fn b(){}"),
        ("#[cfg(test)] fn a(b: [u8; 2]) -> C { d; } fn b() {}", "fn b(){}"),
        // All of these are in what players get, or could be
        ("#[cfg(not(test))] fn a() {}", "#[cfg(not(test))]fn a(){}"),
        ("#[cfg(any(test, unix))] fn a() {}", "#[cfg(any(test,unix))]fn a(){}"),
        ("A { #[cfg(test)] b: 1, c: 2 }", "A{#[cfg(test)]b:1,c:2}"),
    ];
    for (source, wanted) in same {
        assert_eq!(line(source), wanted, "{source}");
    }
    assert_eq!(without_tests(&tokens("#[cfg(test)]\nmod checks;\nmod a;").unwrap()).unwrap().1, ["checks"]);
    assert_eq!(tokens("a\n/*\n*/ \"\n\" b").unwrap().iter().map(|token| token.line).collect::<Vec<_>>(), [1, 3, 4]);
    for broken in ["\"a", "/* a", "r#\"a\""] {
        assert!(tokens(broken).is_err(), "{broken}");
    }
    assert!(without_tests(&tokens("#[cfg(test)] mod a {").unwrap()).is_err());
}
