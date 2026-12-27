//! What a click, a drag and a turn of the wheel mean. Only the package `overlay` looks into these; a canvas keeps them and hands them back.

#[derive(Debug, Clone, PartialEq)]
pub enum Action {
    Nothing,
}

#[derive(Debug, Clone, PartialEq)]
pub struct Drag;

#[derive(Debug, Clone, PartialEq)]
pub struct Wheel;
