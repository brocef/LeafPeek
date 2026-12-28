//! A file that got its new name and cannot lose its old one: a damaged settings file would stand there under two names, and be written over under one of them.
#![cfg(unix)]

use std::fs::{self, Permissions};
use std::io;
use std::os::unix::fs::PermissionsExt;

use leafpeek_files::{Disk, Files};

#[test]
fn a_move_that_fails_halfway_leaves_the_file_under_its_old_name_alone() -> io::Result<()> {
    let folder = std::env::temp_dir().join(format!("leafpeek-half-moved-{}", std::process::id()));
    let shut = folder.join("shut");
    fs::create_dir_all(&shut)?;
    let (from, to) = (shut.join("a"), folder.join("b"));
    fs::write(&from, b"a")?;
    fs::set_permissions(&shut, Permissions::from_mode(0o500))?; // no name in it can go
    let moved = Disk.move_new(&from, &to);
    let (there, copied) = (fs::read(&from), to.exists());
    fs::set_permissions(&shut, Permissions::from_mode(0o700))?;
    fs::remove_dir_all(&folder)?;
    assert_eq!(moved.map_err(|error| error.kind()), Err(io::ErrorKind::PermissionDenied));
    assert_eq!((there?, copied), (b"a".to_vec(), false));
    Ok(())
}
