//! Two programs that write the labels of one recording. After `tests/test_labels.py`.

mod common;

use std::path::Path;

use common::{World, pixels, window};
use leafpeek_frames::labelling::{Field, Labelling, State};
use leafpeek_frames::recording::{Folder, Writer};
use leafpeek_frames::{Problem, cutting, labels};
use types::{Json, Object};

#[test]
fn a_draft_that_another_program_writes_meanwhile_stays() -> Result<(), Problem> {
    let world = World::new();
    let path = Path::new("/r");
    let mut writer = Writer::new(&world.tools, path, "", Some(0.0), Folder::New)?;
    writer.frame(&pixels(1), 0.0, &window(), None)?;
    writer.frame(&pixels(2), 1.0, &window(), None)?;
    // A recording can be described while it is being written
    cutting::describe(&*world.files, path, "checking", None)?;
    writer.frame(&pixels(3), 2.0, &window(), None)?;
    writer.close()?;
    let mut form = Labelling::new(world.files.clone(), path, "a person")?;
    let mut draft = labels::new("frames/000002.png", &Object::new(), "a program");
    draft.set("covered", Json::List(vec!["hp".into()]));
    labels::save(&*world.files, path, &draft)?;
    let level = Field { state: State::Value, text: "12".to_owned() };
    form.save(&[("level", level)], None).map_err(|why| Problem::Fault(format!("{why:?}")))?;
    let found = labels::read(&*world.files, path)?;
    let drafted = |name: &str| found.iter().find(|(frame, _)| *frame == name).and_then(|(_, label)| label.get("drafted_by")).and_then(Json::text);
    assert_eq!((drafted("frames/000001.png"), drafted("frames/000002.png")), (Some("a person"), Some("a program")));
    assert_eq!(form.counts()?, (2, 0));
    let header = leafpeek_frames::recording::read_entries(&*world.files, path).next().transpose()?;
    assert_eq!(header.as_ref().and_then(|header| header.get("category")).and_then(Json::text), Some("checking"));
    Ok(())
}

#[test]
fn a_label_that_nobody_checked_is_not_counted_and_nothing_is_written_for_nothing() -> Result<(), Problem> {
    let world = World::new();
    let path = Path::new("/r");
    let mut writer = Writer::new(&world.tools, path, "", Some(0.0), Folder::New)?;
    writer.frame(&pixels(1), 0.0, &window(), None)?;
    writer.close()?;
    let label = labels::new("frames/000001.png", &Object::new(), "a program");
    labels::save(&*world.files, path, &label)?;
    labels::mark_checked(&*world.files, path, "frames/000001.png", "")?; // to Python an empty name is none
    assert_eq!(Labelling::new(world.files.clone(), path, "a person")?.counts()?, (1, 0));
    common::locked(&world.files.done).clear();
    assert_eq!(labels::prefill(&*world.files, path, &["frames/000001.png"], &Object::new(), "a program")?, 0);
    assert!(common::locked(&world.files.done).is_empty());
    Ok(())
}
