//! What a plugin's statement may do. SQLite asks here about every step of a statement before it runs, and again when it reads a statement anew after the tables have changed.

use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering::Relaxed};

use rusqlite::hooks::{AuthAction, AuthContext, Authorization};

/// SQLite's own table of the database's pages.
const PAGES: &str = "sqlite_dbpage";
/// All others are refused: with `journal_mode = wal`, for instance, no statement works any more.
const PRAGMAS: [&str; 7] = ["table_info", "index_list", "index_info", "user_version", "page_count", "freelist_count", "quick_check"];

/// Says whether the kit itself is asking.
#[derive(Debug, Clone, Default)]
pub struct Mark(Arc<AtomicBool>);

/// As long as this is there, the kit is asking.
#[derive(Debug)]
pub struct Kit(Arc<AtomicBool>);

impl Mark {
    pub fn set(&self) -> Kit {
        self.0.store(true, Relaxed);
        Kit(self.0.clone())
    }

    /// For `Connection::authorizer`.
    pub fn answer(&self, asked: &AuthContext<'_>) -> Authorization {
        if self.0.load(Relaxed) || may(&asked.action) { Authorization::Allow } else { Authorization::Deny }
    }
}

impl Drop for Kit {
    fn drop(&mut self) {
        self.0.store(false, Relaxed);
    }
}

fn may(action: &AuthAction<'_>) -> bool {
    match action {
        // `vacuum` attaches a second database too, and is refused with it
        AuthAction::Attach { .. } | AuthAction::Detach { .. } | AuthAction::Transaction { .. } | AuthAction::Savepoint { .. } | AuthAction::Unknown { .. } => false,
        // Under a name of its own such a table could be the one of the pages, and it would stay in the file
        AuthAction::CreateVtable { .. } => false,
        AuthAction::Read { table_name, .. } | AuthAction::Insert { table_name } | AuthAction::Update { table_name, .. } | AuthAction::Delete { table_name } => {
            !table_name.eq_ignore_ascii_case(PAGES)
        }
        AuthAction::Pragma { pragma_name, .. } => PRAGMAS.iter().any(|one| pragma_name.eq_ignore_ascii_case(one)),
        _ => true,
    }
}
