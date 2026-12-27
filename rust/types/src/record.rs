//! Turns LeafPeek's values into the JSON that a plugin gets, and back.
//!
//! The books of answers write a number with a fraction by its bits (`Serialize`). A plugin, a view and a file have it in digits (`ToJson`). Python
//! does the latter in `leafpeek.host.plugins.plain`.

use crate::{Json, Object};

/// How a value is written for a plugin, a view or a file.
pub trait ToJson {
    fn to_json(&self) -> Json;
}

/// Reads a value from what a plugin was sent. None when a field is missing or of another kind; fields that it does not know are passed over.
pub trait FromJson: Sized {
    fn from_json(json: &Json) -> Option<Self>;
}

/// The words of LeafPeek's own that stand in a value as fixed text. Reading back gives only these.
const WORDS: [&str; 13] = ["", "equip", "use", "setup", "etc", "cash", "deco", "Equip", "Use", "Setup", "Etc", "Cash", "Windia"];

/// The fixed word that is the same as this text.
pub fn word(text: &str) -> Option<&'static str> {
    WORDS.into_iter().find(|word| *word == text)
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
    &'static str: |json: &Json| json.text().and_then(word);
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
/// written `kind = "type"`.
macro_rules! record {
    (@name $field:ident) => { stringify!($field) };
    (@name $field:ident $name:literal) => { $name };
    ($kind:ident { $($field:ident $(= $name:literal)?),* $(,)? }) => {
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
                Some(Self { $($field: $crate::FromJson::from_json(fields.get($crate::record::record!(@name $field $($name)?))?)?),* })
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
