//! What a plugin's statement may do. SQLite asks here about every step of a statement before it runs, and again when it reads a statement anew after the tables have changed.

use std::sync::atomic::{AtomicBool, Ordering::Relaxed};
use std::sync::{Arc, Mutex};

use rusqlite::hooks::{AuthAction, AuthContext, Authorization};

/// SQLite's own table of the database's pages.
const PAGES: &str = "sqlite_dbpage";
/// All others are refused: with `journal_mode = wal`, for instance, no statement works any more.
const PRAGMAS: [&str; 7] = ["table_info", "index_list", "index_info", "user_version", "page_count", "freelist_count", "quick_check"];

/// Says whether the kit itself is asking, and keeps why a plugin's statement was refused: SQLite's own words are "not authorized" and no more.
#[derive(Debug, Clone, Default)]
pub struct Mark(Arc<Marked>);

#[derive(Debug, Default)]
struct Marked {
    kit: AtomicBool,
    why: Mutex<Option<String>>,
}

/// As long as this is there, the kit is asking.
#[derive(Debug)]
pub struct Kit(Arc<Marked>);

impl Mark {
    pub fn set(&self) -> Kit {
        self.0.kit.store(true, Relaxed);
        Kit(self.0.clone())
    }

    /// For `Connection::authorizer`.
    pub fn answer(&self, asked: &AuthContext<'_>) -> Authorization {
        if self.0.kit.load(Relaxed) {
            return Authorization::Allow;
        }
        let Some(why) = refuses(&asked.action) else { return Authorization::Allow };
        if let Ok(mut its) = self.0.why.lock() {
            *its = Some(why);
        }
        Authorization::Deny
    }

    /// Why a statement was refused here since the last call, in words for the plugin's author.
    pub fn why(&self) -> Option<String> {
        self.0.why.lock().ok().and_then(|mut its| its.take())
    }
}

impl Drop for Kit {
    fn drop(&mut self) {
        self.0.kit.store(false, Relaxed);
    }
}

/// Why a plugin may not do this, or nothing where it may.
fn refuses(action: &AuthAction<'_>) -> Option<String> {
    let why = match action {
        AuthAction::Transaction { .. } | AuthAction::Savepoint { .. } => {
            "`begin`, `commit`, `rollback`, `savepoint` and `release` are not allowed. `whole` keeps several changes together, or none of them"
        }
        AuthAction::Attach { .. } | AuthAction::Detach { .. } => "`attach` and `detach` are not allowed. A plugin has one database open at a time",
        // Under a name of its own such a table could be the one of the pages, and it would stay in the file
        AuthAction::CreateVtable { .. } => "a virtual table is not allowed, also none for a search in texts",
        AuthAction::Read { table_name, .. } | AuthAction::Insert { table_name } | AuthAction::Update { table_name, .. } | AuthAction::Delete { table_name }
            if table_name.eq_ignore_ascii_case(PAGES) =>
        {
            "the table sqlite_dbpage is not allowed. It is LeafPeek's own"
        }
        AuthAction::Pragma { pragma_name, .. } if !PRAGMAS.iter().any(|one| pragma_name.eq_ignore_ascii_case(one)) => {
            return Some(format!("this pragma is not allowed. There are only these pragmas: {}", PRAGMAS.join(", ")));
        }
        AuthAction::Unknown { .. } => "this statement is not allowed",
        _ => return None,
    };
    Some(why.to_owned())
}
