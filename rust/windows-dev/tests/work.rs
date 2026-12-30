//! What Windows tells of this program's own work. A test program of its own, since the first question puts it into a job.
#![cfg(windows)]
#![allow(clippy::unwrap_used)]

use std::os::windows::process::CommandExt;
use std::process::Command;

use leafpeek_windows_dev::memory::used;
use leafpeek_windows_dev::work::{processor_time, programs_time};

const NO_WINDOW: u32 = 0x0800_0000;

#[test]
fn work_is_counted_for_this_program_and_for_those_that_it_started() {
    let (own, others) = (processor_time().unwrap(), programs_time().unwrap());
    let counts = Command::new("cmd").args(["/d", "/c", "for /L %i in (1,1,200000) do @rem"]).creation_flags(NO_WINDOW).status().unwrap();
    assert!(counts.success());
    let theirs = programs_time().unwrap() - others;
    assert!(theirs > 0.02, "{theirs}");
    let mut sum = 0_u64;
    while processor_time().unwrap() - own < 0.1 {
        sum = (0..100_000).fold(sum, |sum, one| std::hint::black_box(sum ^ one));
    }
    let after = programs_time().unwrap() - others - theirs;
    assert!(after.abs() < 0.05, "this program's own work is no other's: {after}");
}

#[test]
fn memory_that_is_taken_is_counted() {
    let before = used().unwrap();
    let taken = vec![1_u8; 64 << 20];
    assert!(used().unwrap() >= before + (32 << 20), "{}", taken.len());
}
