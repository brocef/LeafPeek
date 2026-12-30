//! No test in Rust waits for a fixed time. Such a wait makes the tests slow when it is long enough to be safe, and unsteady when it is short enough to be quick.
//! A test waits for a channel, a condition or a program's end, with a time only as a limit that makes it fail. Follows `tests/test_no_fixed_sleeps.py`.
//!
//! It reads lines, not Rust's grammar, and finds three forms: a `sleep` or `park_timeout`; "nothing came within this time" (`recv_timeout(…).is_err()`), which
//! passes too when it came a little later; and a `recv_timeout` of a number written there whose answer is thrown away.
//!
//! A `sleep` of `Duration::from_secs_f64(seconds)` is left alone: so a test hands the program the pause that the program itself asks for and measures.

use crate::{read, top, tracked};

/// The file, what stands in the line, and why it has to be.
const ALLOWED: [(&str, &str, &str); 3] = [
    ("rust/leafpeek/tests/old_folder.rs", "std::thread::sleep(longest);", "a made-up canvas, which waits as long as the program's loop asks"),
    ("rust/leafpeek/tests/run.rs", "std::thread::sleep(longest);", "a made-up canvas, which waits as long as the program's loop asks"),
    ("rust/windows-dev/tests/here.rs", "std::thread::sleep(Duration::from_millis(5));", "a program that is asked to stop, which nothing else can wake"),
];

/// The part of a file in `src/` that holds its tests: what follows `#[cfg(test)]`, when a module with a body begins there.
fn tests_of<'a>(name: &str, text: &'a str) -> &'a str {
    if name.contains("/tests/") || name.ends_with("/tests.rs") {
        return text;
    }
    text.split_once("#[cfg(test)]\nmod ").filter(|(_, rest)| rest.lines().next().is_some_and(|line| line.ends_with('{'))).map_or("", |(_, rest)| rest)
}

fn fixed(text: &str) -> Vec<&str> {
    let is_one = |line: &&str| {
        let code = line.split("//").next().unwrap_or_default();
        let thrown = code.starts_with("let _ =") || code.starts_with("_ =");
        code.contains("sleep(") && !code.contains("fn sleep(") && !code.contains("Duration::from_secs_f64(seconds)")
            || code.contains("park_timeout(")
            || code.contains("recv_timeout(") && (code.contains(").is_err()") || thrown && code.contains("recv_timeout(Duration::from_"))
    };
    text.lines().map(str::trim).filter(is_one).collect()
}

#[test]
fn no_test_waits_for_a_fixed_time() {
    let (mut found, mut used) = (Vec::new(), [false; ALLOWED.len()]);
    for name in tracked(&top(), &["rust"]).iter().filter(|name| name.ends_with(".rs") && !name.starts_with("rust/dev/tests/repository/")) {
        let text = read(&top().join(name)).replace("\r\n", "\n");
        for line in fixed(tests_of(name, &text)) {
            match ALLOWED.iter().zip(&mut used).find(|((file, part, _), _)| file == name && line.contains(part)) {
                Some((_, used)) => *used = true,
                None => found.push(format!("{name}: {line}")),
            }
        }
    }
    assert!(found.is_empty(), "wait for what the code tells instead, or add the line to ALLOWED with its reason:\n{}", found.join("\n"));
    assert_eq!(used, [true; ALLOWED.len()], "an entry of ALLOWED is not needed any more");
}

#[test]
fn each_form_is_found_and_a_limit_is_not() {
    let wrong = [
        "std::thread::sleep(TIME);",
        "thread::park_timeout(Duration::from_secs(1));",
        "assert!(told.recv_timeout(SHORT).is_err());",
        "let _ = told.recv_timeout(Duration::from_millis(50));",
        "_ = told.recv_timeout(Duration::from_millis(50));",
    ];
    let right = [
        "told.recv_timeout(LONG).unwrap();",
        "let _ = go.recv_timeout(PATIENCE);",
        "// sleep(1)",
        "fn sleep(&self) {",
        "std::thread::sleep(Duration::from_secs_f64(seconds));",
        "child.wait()?;",
    ];
    let all = [wrong.as_slice(), right.as_slice()].concat().join("\n");
    assert_eq!(fixed(&all), wrong);
    assert_eq!(fixed(tests_of("rust/a/src/b.rs", "sleep(1);\n#[cfg(test)]\nmod tests {\n    sleep(2);\n}\n")), ["sleep(2);"]);
    assert_eq!(tests_of("rust/a/src/b.rs", "#[cfg(test)]\nmod tests;\nsleep(1);\n"), "");
}
