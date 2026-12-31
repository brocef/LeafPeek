//! Turns LeafPeek's values into the JSON that a plugin gets, and back.
//!
//! The books of answers write a number with a fraction by its bits (`Serialize`). A plugin, a view and a file have it in digits (`ToJson`). Python
//! does the latter in `leafpeek.host.plugins.plain`.

use std::borrow::Cow;

use crate::{Json, Object};

/// How a value is written for a plugin, a view or a file.
pub trait ToJson {
    fn to_json(&self) -> Json;
}

/// Reads a value from what a plugin was sent. None when a field is missing or of another kind; fields that it does not know are passed over.
pub trait FromJson: Sized {
    fn from_json(json: &Json) -> Option<Self>;
}

/// A word of LeafPeek's own. The readers give fixed ones, which cost nothing to copy. A plugin keeps any word that it is sent, as Python's plugins do: a
/// newer host may know more of them than the plugin's kit.
pub type Word = Cow<'static, str>;

/// One of the words that this version knows, or another one, which a newer host sent.
#[derive(Debug, Clone, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub enum Known<T> {
    One(T),
    Other(String),
}

impl<T: Copy> Known<T> {
    /// None for a word that this version does not know.
    pub fn known(&self) -> Option<T> {
        if let Self::One(one) = self { Some(*one) } else { None }
    }
}

impl<T> From<T> for Known<T> {
    fn from(one: T) -> Self {
        Self::One(one)
    }
}

impl<T: PartialEq> PartialEq<T> for Known<T> {
    fn eq(&self, other: &T) -> bool {
        matches!(self, Self::One(one) if one == other)
    }
}

impl<T: serde::Serialize> serde::Serialize for Known<T> {
    fn serialize<S: serde::Serializer>(&self, serializer: S) -> Result<S::Ok, S::Error> {
        match self {
            Self::One(one) => one.serialize(serializer),
            Self::Other(word) => serializer.serialize_str(word),
        }
    }
}

impl<T: ToJson> ToJson for Known<T> {
    fn to_json(&self) -> Json {
        match self {
            Self::One(one) => one.to_json(),
            Self::Other(word) => word.to_json(),
        }
    }
}

impl<T: FromJson> FromJson for Known<T> {
    fn from_json(json: &Json) -> Option<Self> {
        T::from_json(json).map(Self::One).or_else(|| String::from_json(json).map(Self::Other))
    }
}

impl ToJson for &'static str {
    fn to_json(&self) -> Json {
        Json::from(*self)
    }
}

impl ToJson for Word {
    fn to_json(&self) -> Json {
        self.as_ref().into()
    }
}

impl FromJson for Word {
    fn from_json(json: &Json) -> Option<Self> {
        String::from_json(json).map(Self::Owned)
    }
}

macro_rules! simple {
    ($($kind:ty: $read:expr;)*) => {$(
        impl ToJson for $kind {
            fn to_json(&self) -> Json {
                Json::from(self.to_owned())
            }
        }
        impl FromJson for $kind {
            fn from_json(json: &Json) -> Option<Self> {
                ($read)(json)
            }
        }
    )*};
}

simple! {
    bool: Json::truth;
    i64: Json::whole;
    f64: Json::number;
    String: |json: &Json| json.text().map(str::to_owned);
}

impl ToJson for Json {
    fn to_json(&self) -> Json {
        self.clone()
    }
}

impl FromJson for Json {
    fn from_json(json: &Json) -> Option<Self> {
        Some(json.clone())
    }
}

impl ToJson for Object {
    fn to_json(&self) -> Json {
        self.clone().into()
    }
}

impl FromJson for Object {
    fn from_json(json: &Json) -> Option<Self> {
        json.object().cloned()
    }
}

impl<T: ToJson> ToJson for Option<T> {
    fn to_json(&self) -> Json {
        self.as_ref().map_or(Json::Null, T::to_json)
    }
}

impl<T: FromJson> FromJson for Option<T> {
    fn from_json(json: &Json) -> Option<Self> {
        if json.is_null() { Some(None) } else { T::from_json(json).map(Some) }
    }
}

impl<T: ToJson> ToJson for Vec<T> {
    fn to_json(&self) -> Json {
        self.iter().map(T::to_json).collect()
    }
}

impl<T: FromJson> FromJson for Vec<T> {
    fn from_json(json: &Json) -> Option<Self> {
        json.list()?.iter().map(T::from_json).collect()
    }
}

macro_rules! tuple {
    ($($kind:ident $name:ident)*) => {
        impl<$($kind: ToJson),*> ToJson for ($($kind,)*) {
            fn to_json(&self) -> Json {
                let ($($name,)*) = self;
                Json::List(vec![$($name.to_json()),*])
            }
        }
        impl<$($kind: FromJson),*> FromJson for ($($kind,)*) {
            fn from_json(json: &Json) -> Option<Self> {
                let [$($name),*] = json.list()? else { return None };
                Some(($($kind::from_json($name)?,)*))
            }
        }
    };
}

tuple!(A a B b);
tuple!(A a B b C c);
tuple!(A a B b C c D d);

/// Both ways for a struct, with its fields by name and in this order: `record!(Slot { name, count })`. A field whose name in JSON is another one is
/// written `kind = "type"`. One that an older LeafPeek does not send is written `near or false`, with what its absence means.
macro_rules! record {
    (@name $field:ident) => { stringify!($field) };
    (@name $field:ident $name:literal) => { $name };
    (@read $found:expr) => { $crate::FromJson::from_json($found?)? };
    (@read $found:expr, $without:expr) => { match $found { Some(found) => $crate::FromJson::from_json(found)?, None => $without } };
    ($kind:ident { $($field:ident $(= $name:literal)? $(or $without:expr)?),* $(,)? }) => {
        impl $crate::ToJson for $kind {
            fn to_json(&self) -> $crate::Json {
                let mut found = $crate::Object::new();
                $(found.set($crate::record::record!(@name $field $($name)?), self.$field.to_json());)*
                $crate::Json::Object(found)
            }
        }
        impl $crate::FromJson for $kind {
            fn from_json(json: &$crate::Json) -> Option<Self> {
                let fields = json.object()?;
                Some(Self { $($field: $crate::record::record!(@read fields.get($crate::record::record!(@name $field $($name)?)) $(, $without)?)),* })
            }
        }
    };
}

/// Both ways for an enum of words: `words!(GainKind { Exp = "exp" })`.
macro_rules! words {
    ($kind:ident { $($one:ident = $word:literal),* $(,)? }) => {
        impl $kind {
            /// The word for it, as Python and the plugins have it.
            pub fn word(self) -> &'static str {
                match self { $(Self::$one => $word),* }
            }

            /// What this word stands for.
            pub fn of_word(word: &str) -> Option<Self> {
                match word { $($word => Some(Self::$one),)* _ => None }
            }
        }
        impl serde::Serialize for $kind {
            fn serialize<S: serde::Serializer>(&self, serializer: S) -> Result<S::Ok, S::Error> {
                serializer.serialize_str(self.word())
            }
        }
        impl $crate::ToJson for $kind {
            fn to_json(&self) -> $crate::Json {
                self.word().into()
            }
        }
        impl $crate::FromJson for $kind {
            fn from_json(json: &$crate::Json) -> Option<Self> {
                Self::of_word(json.text()?)
            }
        }
    };
}

pub(crate) use {record, words};
