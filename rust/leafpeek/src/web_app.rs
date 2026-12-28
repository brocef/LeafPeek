//! LeafPeek's page, as it was built: inside this program.

use server::web_page::App;

use crate::task_folders;

include!(concat!(env!("OUT_DIR"), "/web_app.rs"));

/// The page that is shown. While LeafPeek is worked on (`LEAFPEEK_DEVELOPMENT=1`), the folder of the repository, so that a rebuild shows with the next load.
pub fn app(development: bool) -> App {
    // Found from where this program lies: a folder written into it would tell everybody who built it
    let folder = task_folders::beside().filter(|_| development).map(|tasks| tasks.with_file_name("leafpeek").join("host/web/app"));
    folder.filter(|folder| folder.is_dir()).map_or(App::Inside(FILES), App::Folder)
}
