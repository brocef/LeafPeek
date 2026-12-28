//! How deep a guide's lists may stand in each other, which Python does not limit, and the smallest numbers. After `tests/test_guide.py`.

mod common;

use std::io;
use std::path::Path;

use common::World;
use leafpeek_frames::guide::{Guide, Wrong, load};

fn read(world: &World, purpose: &str, step: &str) -> io::Result<Result<Guide, Wrong>> {
    world.put("/g.yaml", &format!("purpose: {purpose}\nsteps:\n  - {{id: a, instructions: b{step}}}\n"))?;
    Ok(load(&*world.files, Path::new("/g.yaml")))
}

#[test]
fn fifty_lists_in_each_other_are_read_and_one_more_is_not() -> io::Result<()> {
    let world = World::new();
    // The guide itself is the outermost, and what stands in the innermost counts too
    for (open, close) in [("[", "]"), ("{a: ", "}")] {
        let nested = |depth: usize| format!("{}x{}", open.repeat(depth), close.repeat(depth));
        let at_most = read(&world, &nested(49), "")?;
        assert!(at_most.is_ok(), "{open}: {:?}", at_most.err());
        let deeper = read(&world, &nested(50), "")?;
        assert!(matches!(&deeper, Err(Wrong::Guide(why)) if why == "the guide's lists stand too deep in each other"), "{open}: {deeper:?}");
    }
    Ok(())
}

#[test]
fn a_rate_and_a_duration_just_above_0_are_taken() -> io::Result<()> {
    let guide = read(&World::new(), "x", ", rate: 0.015625, duration: 0.03125")?;
    let step = guide.ok().and_then(|guide| guide.steps.into_iter().next());
    assert_eq!(step.map(|step| (step.rate.to_bits(), step.duration.to_bits())), Some((0.015_625_f64.to_bits(), 0.031_25_f64.to_bits())));
    Ok(())
}
