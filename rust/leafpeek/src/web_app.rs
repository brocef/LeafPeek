//! LeafPeek's page, as it was built: inside this program.

use server::web_page::App;

include!(concat!(env!("OUT_DIR"), "/web_app.rs"));

/// The page that is shown. While LeafPeek is worked on (`LEAFPEEK_DEVELOPMENT=1`), the folder of the repository, so that a rebuild shows with the next load.
pub fn app(development: bool) -> App {
    let folder = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../../leafpeek/host/web/app");
    if development && folder.is_dir() { App::Folder(folder) } else { App::Inside(FILES) }
}
