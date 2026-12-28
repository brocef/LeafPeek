//! Which Windows this is, for the reports and the recordings. Follows `system_details` in `leafpeek/platform/__init__.py`.

use windows::Wdk::System::SystemServices::RtlGetVersion;
use windows::Win32::System::SystemInformation::OSVERSIONINFOW;

fn told() -> OSVERSIONINFOW {
    let mut told = OSVERSIONINFOW { dwOSVersionInfoSize: size_of::<OSVERSIONINFOW>() as u32, ..OSVERSIONINFOW::default() };
    // SAFETY: `told` is a place of the right type that knows its size, and lives until the call is over. The call always succeeds.
    let _ = unsafe { RtlGetVersion(&mut told) };
    told
}

/// The number of this Windows, such as "10.0.26300".
pub fn version() -> String {
    let told = told();
    format!("{}.{}.{}", told.dwMajorVersion, told.dwMinorVersion, told.dwBuildNumber)
}

/// Its name and the processor, such as "Windows-11 (AMD64)".
pub fn system_details() -> String {
    let told = told();
    // A program for another kind of processor finds the computer's own in the first
    let machine = ["PROCESSOR_ARCHITEW6432", "PROCESSOR_ARCHITECTURE"].iter().find_map(|name| std::env::var(name).ok().filter(|told| !told.is_empty()));
    details((told.dwMajorVersion, told.dwMinorVersion, told.dwBuildNumber), &machine.unwrap_or_default())
}

fn details((major, minor, build): (u32, u32, u32), machine: &str) -> String {
    let name = match (major, minor) {
        (10, 0) if build >= 22000 => "11".to_owned(), // Windows 11 still calls itself 10.0
        (10, 0) => "10".to_owned(),
        other => format!("{}.{}", other.0, other.1),
    };
    format!("Windows-{name} ({machine})")
}

#[cfg(test)]
mod tests {
    use super::details;

    #[test]
    fn windows_by_its_build() {
        let told = [(10, 0, 26300), (10, 0, 22000), (10, 0, 19045), (12, 1, 1)].map(|version| details(version, "AMD64"));
        assert_eq!(told, ["Windows-11 (AMD64)", "Windows-11 (AMD64)", "Windows-10 (AMD64)", "Windows-12.1 (AMD64)"]);
        assert!(super::system_details().starts_with("Windows-1"));
    }
}
