//! What LeafPeek tells of itself: the logs, the view's `now`, which says what is being read and what is not, and the readings beside a report's
//! picture. All of it runs in the browser too, and none of it needs the host: the host hands in what is told.

pub mod logs;
pub mod now;
pub mod readings_file;
