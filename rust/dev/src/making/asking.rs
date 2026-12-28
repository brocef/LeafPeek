//! Asks another program something, for what Rust has nothing of its own: Git, and curl for whole files over https.

use std::io::Read;
use std::process::{Child, Command, Stdio};
use std::thread::JoinHandle;
use std::time::{Duration, Instant};

fn all(from: Option<impl Read + Send + 'static>) -> JoinHandle<Vec<u8>> {
    std::thread::spawn(move || {
        let mut found = Vec::new();
        _ = from.map(|mut from| from.read_to_end(&mut found));
        found
    })
}

/// Whether it ended well; None when it took too long and was ended.
fn ended(child: &mut Child, patience: Duration) -> std::io::Result<Option<bool>> {
    let begun = Instant::now();
    loop {
        if let Some(status) = child.try_wait()? {
            return Ok(Some(status.success()));
        }
        if begun.elapsed() > patience {
            child.kill()?;
            child.wait()?;
            return Ok(None);
        }
        std::thread::sleep(Duration::from_millis(10));
    }
}

/// What it prints. `name`: what the errors call it.
pub fn asked(name: &str, command: &mut Command, patience: Duration) -> Result<String, String> {
    let mut child = command.stdin(Stdio::null()).stdout(Stdio::piped()).stderr(Stdio::piped()).spawn().map_err(|error| format!("{name} cannot be started: {error}"))?;
    let (output, errors) = (all(child.stdout.take()), all(child.stderr.take()));
    match ended(&mut child, patience).map_err(|error| error.to_string())? {
        None => return Err(format!("{name} took more than {} seconds", patience.as_secs())),
        Some(false) => return Err(format!("{name} could not do it: {}", String::from_utf8_lossy(&errors.join().unwrap_or_default()).trim())),
        Some(true) => {}
    }
    Ok(String::from_utf8_lossy(&output.join().unwrap_or_default()).trim().to_owned())
}
