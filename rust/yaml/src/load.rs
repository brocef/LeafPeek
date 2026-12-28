//! Turns the tokens into values. Follows `yaml/parser.py`, `composer.py` and `constructor.py`. PyYAML does this in passes that call each other for each
//! piece; here the first two are one, which asks for the tokens in the same order, so that of several faults in a text the same one is told.

use std::collections::HashMap;

use python::json::repr_text;

use crate::data::{Data, Id, Item};
use crate::error::{Error, Mark};
use crate::plain::{Tag, named, scalar, tag};
use crate::scan::{Scanner, What};

/// How deep lists and mappings may be nested. Python gives up a little above, at a depth that hangs on how deep in its own work it is.
const DEEPEST: usize = 480;

type Done<T> = Result<T, Error>;

/// What stands in the text, before anybody asks what kind of value it is.
enum Node {
    /// A text, and whether it was written without quotes and without a tag.
    Scalar(String, bool),
    Sequence(Vec<usize>),
    Mapping(Vec<(usize, usize)>),
}

struct Loader {
    scanner: Scanner,
    nodes: Vec<(Node, Mark)>,
    anchors: HashMap<String, usize>,
    /// What a word such as `!!int` says of a node.
    tags: HashMap<usize, Tag>,
    depth: usize,
}

/// `yaml.safe_load(text)`.
pub fn load(text: &str) -> Done<Data> {
    let mut loader = Loader { scanner: Scanner::new(text)?, nodes: Vec::new(), anchors: HashMap::new(), tags: HashMap::new(), depth: 0 };
    match loader.single_document()? {
        Some(root) => loader.construct(root),
        None => Ok(Data { items: vec![Item::Null], root: 0 }),
    }
}

impl Loader {
    // The parser and the composer

    fn next(&mut self) -> Done<What> {
        self.scanner.peek_token().map(|token| token.what.clone())
    }

    fn next_is(&mut self, choices: &[What]) -> Done<bool> {
        self.scanner.peek_token().map(|token| choices.contains(&token.what))
    }

    fn mark(&mut self) -> Done<Mark> {
        self.scanner.peek_token().map(|token| token.start)
    }

    /// Takes the next token if it is this one.
    fn take(&mut self, what: &What) -> Done<bool> {
        let there = self.scanner.peek_token()?.what == *what;
        if there {
            self.scanner.get_token()?;
        }
        Ok(there)
    }

    fn error<T>(&self, name: &'static str, context: Option<(String, Mark)>, problem: String, mark: Mark) -> Done<T> {
        Err(Error::marked(name, self.scanner.letters(), context, problem, mark))
    }

    /// The next token has no place here. `expected` is what does.
    fn unexpected<T>(&mut self, context: Option<(&str, Mark)>, expected: &str) -> Done<T> {
        let token = self.scanner.peek_token()?;
        let (problem, mark) = (format!("{expected} {}", repr_text(token.what.id())), token.start);
        self.error("ParserError", context.map(|(text, mark)| (text.to_string(), mark)), problem, mark)
    }

    fn add(&mut self, node: Node, mark: Mark) -> usize {
        self.nodes.push((node, mark));
        self.nodes.len() - 1
    }

    fn empty(&mut self) -> Done<usize> {
        let mark = self.mark()?;
        Ok(self.add(Node::Scalar(String::new(), true), mark))
    }

    /// What stands here, or an empty value when one of these signs already follows.
    fn node_unless(&mut self, ends: &[What], block: bool, indentless: bool) -> Done<usize> {
        if self.next_is(ends)? { self.empty() } else { self.node(block, indentless) }
    }

    fn single_document(&mut self) -> Done<Option<usize>> {
        self.scanner.get_token()?; // the start of the stream
        if self.next_is(&[What::StreamEnd])? {
            return Ok(None);
        }
        let root = if matches!(self.next()?, What::Directive(_) | What::DocumentStart) {
            self.directives()?;
            if !self.take(&What::DocumentStart)? {
                return self.unexpected(None, "expected '<document start>', but found");
            }
            if matches!(self.next()?, What::Directive(_)) { self.empty()? } else { self.node_unless(&[What::DocumentStart, What::DocumentEnd, What::StreamEnd], true, false)? }
        } else {
            self.node(true, false)?
        };
        while self.take(&What::DocumentEnd)? {}
        if self.take(&What::StreamEnd)? {
            return Ok(Some(root));
        }
        let second = self.mark()?;
        self.directives()?;
        if !self.next_is(&[What::DocumentStart])? {
            return self.unexpected(None, "expected '<document start>', but found");
        }
        let first = self.nodes.get(root).map(|&(_, mark)| mark);
        self.error("ComposerError", first.map(|mark| ("expected a single document in the stream".to_string(), mark)), "but found another document".to_string(), second)
    }

    /// The lines that begin with `%` before a document: `process_directives`.
    fn directives(&mut self) -> Done<()> {
        let mut known = false;
        while let What::Directive(version) = self.next()? {
            let mark = self.scanner.get_token()?.start;
            let problem = match version {
                None => continue,
                Some(_) if known => "found duplicate YAML directive",
                Some(false) => "found incompatible YAML document (version 1.* is required)",
                Some(true) => {
                    known = true;
                    continue;
                }
            };
            return self.error("ParserError", None, problem.to_string(), mark);
        }
        Ok(())
    }

    /// `parse_node` with the `compose_…` of what it finds. `block`: a list or mapping without brackets may stand here; `indentless`: also a list as
    /// far to the left as the name before it.
    fn node(&mut self, block: bool, indentless: bool) -> Done<usize> {
        let start = self.mark()?;
        let (mut anchor, mut tag) = (None, None);
        if let What::Alias(name) = self.next()? {
            self.scanner.get_token()?;
            return match self.anchors.get(&name) {
                Some(&node) => Ok(node),
                None => self.error("ComposerError", None, format!("found undefined alias {}", repr_text(&name)), start),
            };
        }
        // One of each, in any order
        let next = loop {
            match self.next()? {
                What::Anchor(name) if anchor.is_none() => anchor = Some(name),
                What::Tag(named) if tag.is_none() => tag = Some(named),
                next => break next,
            }
            self.scanner.get_token()?;
        };
        let node = match &next {
            What::BlockEntry if indentless => Node::Sequence(Vec::new()),
            What::Scalar(text, plain) => {
                self.scanner.get_token()?;
                Node::Scalar(text.clone(), *plain && tag.is_none())
            }
            What::FlowSequenceStart => Node::Sequence(Vec::new()),
            What::FlowMappingStart => Node::Mapping(Vec::new()),
            What::BlockSequenceStart if block => Node::Sequence(Vec::new()),
            What::BlockMappingStart if block => Node::Mapping(Vec::new()),
            _ if anchor.is_some() || tag.is_some() => Node::Scalar(String::new(), tag.is_none()),
            _ => {
                let doing = if block { "while parsing a block node" } else { "while parsing a flow node" };
                return self.unexpected(Some((doing, start)), "expected the node content, but found");
            }
        };
        if let Some(name) = &anchor
            && let Some(first) = self.anchors.get(name).and_then(|&node| self.nodes.get(node)).map(|&(_, mark)| mark)
        {
            return self.error("ComposerError", Some((format!("found duplicate anchor {}; first occurrence", repr_text(name)), first)), "second occurrence".to_string(), start);
        }
        let holds = !matches!(node, Node::Scalar(..));
        let made = self.add(node, start);
        if let Some(tag) = tag {
            self.tags.insert(made, tag);
        }
        if let Some(name) = anchor {
            self.anchors.insert(name, made);
        }
        if holds {
            self.deeper(|loader| match next {
                What::BlockEntry => loader.indentless_sequence(made),
                What::FlowSequenceStart => loader.flow_sequence(made),
                What::FlowMappingStart => loader.flow_mapping(made),
                What::BlockSequenceStart => loader.block_sequence(made),
                _ => loader.block_mapping(made),
            })?;
        }
        Ok(made)
    }

    fn deeper(&mut self, work: impl FnOnce(&mut Self) -> Done<()>) -> Done<()> {
        if self.depth == DEEPEST {
            return Err(Error::deep());
        }
        self.depth += 1;
        work(self)?;
        self.depth -= 1;
        Ok(())
    }

    fn hold(&mut self, list: usize, item: usize) {
        if let Some((Node::Sequence(items), _)) = self.nodes.get_mut(list) {
            items.push(item);
        }
    }

    fn hold_pair(&mut self, map: usize, name: usize, value: usize) {
        if let Some((Node::Mapping(pairs), _)) = self.nodes.get_mut(map) {
            pairs.push((name, value));
        }
    }

    fn block_sequence(&mut self, made: usize) -> Done<()> {
        let start = self.scanner.get_token()?.start;
        while self.take(&What::BlockEntry)? {
            let item = self.node_unless(&[What::BlockEntry, What::BlockEnd], true, false)?;
            self.hold(made, item);
        }
        if self.take(&What::BlockEnd)? { Ok(()) } else { self.unexpected(Some(("while parsing a block collection", start)), "expected <block end>, but found") }
    }

    fn indentless_sequence(&mut self, made: usize) -> Done<()> {
        while self.take(&What::BlockEntry)? {
            let item = self.node_unless(&[What::BlockEntry, What::Key, What::Value, What::BlockEnd], true, false)?;
            self.hold(made, item);
        }
        Ok(())
    }

    fn block_mapping(&mut self, made: usize) -> Done<()> {
        const ENDS: [What; 3] = [What::Key, What::Value, What::BlockEnd];
        let start = self.scanner.get_token()?.start;
        while self.take(&What::Key)? {
            let name = self.node_unless(&ENDS, true, true)?;
            let value = if self.take(&What::Value)? { self.node_unless(&ENDS, true, true)? } else { self.empty()? };
            self.hold_pair(made, name, value);
        }
        if self.take(&What::BlockEnd)? { Ok(()) } else { self.unexpected(Some(("while parsing a block mapping", start)), "expected <block end>, but found") }
    }

    /// Between two entries in brackets, or before the end. Whether another entry comes.
    fn flow_goes_on(&mut self, first: bool, end: &What, context: (&str, Mark)) -> Done<bool> {
        if self.take(end)? {
            return Ok(false);
        }
        if !first && !self.take(&What::FlowEntry)? {
            return self.unexpected(Some(context), &format!("expected ',' or '{}', but got", end.id()));
        }
        Ok(!self.take(end)?)
    }

    /// A name after `?`, or before `:`, in brackets, with its value.
    fn flow_pair(&mut self, made: usize, end: &What) -> Done<()> {
        let name = self.node_unless(&[What::Value, What::FlowEntry, end.clone()], false, false)?;
        let value = if self.take(&What::Value)? { self.node_unless(&[What::FlowEntry, end.clone()], false, false)? } else { self.empty()? };
        self.hold_pair(made, name, value);
        Ok(())
    }

    fn flow_sequence(&mut self, made: usize) -> Done<()> {
        const END: What = What::FlowSequenceEnd;
        let start = self.scanner.get_token()?.start;
        let mut first = true;
        while self.flow_goes_on(first, &END, ("while parsing a flow sequence", start))? {
            first = false;
            let mark = self.mark()?;
            let item = if self.take(&What::Key)? {
                // One pair without braces is a mapping of its own.
                let pair = self.add(Node::Mapping(Vec::new()), mark);
                self.deeper(|loader| loader.flow_pair(pair, &END))?;
                pair
            } else {
                self.node(false, false)?
            };
            self.hold(made, item);
        }
        Ok(())
    }

    fn flow_mapping(&mut self, made: usize) -> Done<()> {
        const END: What = What::FlowMappingEnd;
        let start = self.scanner.get_token()?.start;
        let mut first = true;
        while self.flow_goes_on(first, &END, ("while parsing a flow mapping", start))? {
            first = false;
            if self.take(&What::Key)? {
                self.flow_pair(made, &END)?;
            } else {
                let (name, value) = (self.node(false, false)?, self.empty()?);
                self.hold_pair(made, name, value);
            }
        }
        Ok(())
    }

    // The constructor

    /// Lists and mappings are made empty and filled later, in rounds, as PyYAML does: so one can hold itself, and the first fault told is the same.
    fn construct(self, root: usize) -> Done<Data> {
        let mut made = Made { data: Data::default(), of_node: vec![None; self.nodes.len()], waiting: Vec::new() };
        made.data.root = self.object(&mut made, root)?;
        while !made.waiting.is_empty() {
            for (node, item) in std::mem::take(&mut made.waiting) {
                let filled = match self.nodes.get(node) {
                    Some((Node::Sequence(items), _)) => Item::List(items.iter().map(|&child| self.object(&mut made, child)).collect::<Done<_>>()?),
                    Some((Node::Mapping(pairs), start)) => self.mapping(&mut made, pairs, *start)?,
                    _ => continue,
                };
                if let Some(empty) = made.data.items.get_mut(item) {
                    *empty = filled;
                }
            }
        }
        Ok(made.data)
    }

    fn object(&self, made: &mut Made, node: usize) -> Done<Id> {
        if let Some(Some(item)) = made.of_node.get(node) {
            return Ok(*item);
        }
        let value = match self.nodes.get(node) {
            _ if self.tags.contains_key(&node) => named(self.text_of(node)?, self.tags.get(&node).copied().unwrap_or(Tag::Text))?,
            Some((Node::Scalar(text, true), mark)) => match scalar(text, tag(text))? {
                Ok(value) => value,
                Err(tag) => return self.error("ConstructorError", None, format!("could not determine a constructor for the tag {}", repr_text(tag)), *mark),
            },
            Some((Node::Scalar(text, false), _)) => Item::Text(text.clone()),
            Some((Node::Sequence(_), _)) => Item::List(Vec::new()),
            Some((Node::Mapping(_), _)) => Item::Map(Vec::new()),
            None => Item::Null,
        };
        let fill = matches!(value, Item::List(_) | Item::Map(_));
        let item = made.data.add(value);
        if fill {
            made.waiting.push((node, item));
        }
        if let Some(place) = made.of_node.get_mut(node) {
            *place = Some(item);
        }
        Ok(item)
    }

    /// The text of a node that a tag names a text or a number. A mapping has one under the name `=`. Follows `construct_scalar`.
    fn text_of(&self, mut node: usize) -> Done<&str> {
        for _ in 0..DEEPEST {
            let (kind, mark) = match self.nodes.get(node) {
                Some((Node::Scalar(text, _), _)) => return Ok(text),
                Some((Node::Mapping(pairs), mark)) => match pairs.iter().find(|&&(name, _)| self.special(name, Tag::Value)) {
                    Some(&(_, value)) => {
                        node = value;
                        continue;
                    }
                    None => ("mapping", *mark),
                },
                Some((Node::Sequence(_), mark)) => ("sequence", *mark),
                None => break,
            };
            return self.error("ConstructorError", None, format!("expected a scalar node, but found {kind}"), mark);
        }
        Err(Error::deep()) // it holds itself
    }

    /// `=` or `<<`, without quotes and without a tag.
    fn special(&self, node: usize, wanted: Tag) -> bool {
        matches!(self.nodes.get(node), Some((Node::Scalar(text, true), _)) if tag(text) == wanted)
    }

    fn mapping(&self, made: &mut Made, pairs: &[(usize, usize)], start: Mark) -> Done<Item> {
        if let Some(mark) = pairs.iter().find(|&&(name, _)| self.special(name, Tag::Merge)).and_then(|&(name, _)| self.nodes.get(name)).map(|&(_, mark)| mark) {
            return Err(Error::not_read(self.scanner.letters(), "the name << (put it in quotes)", mark));
        }
        let (mut found, mut places): (Vec<(Id, Id)>, HashMap<_, usize>) = (Vec::new(), HashMap::new());
        for &(name, value) in pairs {
            // A single = means nothing as a name but itself; anywhere else it is refused, as in PyYAML.
            let key = if self.special(name, Tag::Value) { made.data.add(Item::Text("=".to_string())) } else { self.object(made, name)? };
            let Some(known) = made.data.get(key).name() else {
                let mark = self.nodes.get(name).map_or(start, |&(_, mark)| mark);
                return self.error("ConstructorError", Some(("while constructing a mapping".to_string(), start)), "found unhashable key".to_string(), mark);
            };
            let value = self.object(made, value)?;
            match places.get(&known).and_then(|&place| found.get_mut(place)) {
                Some(pair) => pair.1 = value, // the first name stays, the last value counts
                None => {
                    places.insert(known, found.len());
                    found.push((key, value));
                }
            }
        }
        Ok(Item::Map(found))
    }
}

struct Made {
    data: Data,
    /// The item made of each node, so that an alias gives the same one.
    of_node: Vec<Option<Id>>,
    /// Lists and mappings that are still empty: the node and the item.
    waiting: Vec<(usize, Id)>,
}
