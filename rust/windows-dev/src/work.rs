//! How long the processor worked for this program and for those that it started, for a command that measures LeafPeek. No other program is asked about.

use std::sync::OnceLock;

use windows::Win32::Foundation::FILETIME;
use windows::Win32::System::JobObjects::{JOBOBJECT_BASIC_ACCOUNTING_INFORMATION, JobObjectBasicAccountingInformation, QueryInformationJobObject};
use windows::Win32::System::Threading::{GetCurrentProcess, GetProcessTimes};

use crate::jobs::Job;

/// Windows counts in steps of 100 ns.
const STEPS: f64 = 1e7;

/// Seconds that this program's threads have worked, all added up.
pub fn processor_time() -> Option<f64> {
    let [mut begun, mut ended, mut kernel, mut user] = [FILETIME::default(); 4];
    // SAFETY: the handle of this program itself is always open, and the four places live until the call is over.
    unsafe { GetProcessTimes(GetCurrentProcess(), &mut begun, &mut ended, &mut kernel, &mut user) }.ok()?;
    let steps = |time: FILETIME| (u64::from(time.dwHighDateTime) << 32 | u64::from(time.dwLowDateTime)) as f64;
    Some((steps(kernel) + steps(user)) / STEPS)
}

/// Seconds that the programs worked which this one has started since the first call, also those that have ended. Only the difference between two calls says
/// something. From the first call on this program is in a job of its own, to which all that it starts belongs; the job sets no limit.
pub fn programs_time() -> Option<f64> {
    static JOB: OnceLock<Option<Job>> = OnceLock::new();
    let job = JOB.get_or_init(|| Job::around_this_program().ok()).as_ref()?;
    let mut told = JOBOBJECT_BASIC_ACCOUNTING_INFORMATION::default();
    // SAFETY: the job is open, and `told` has the type that belongs to this question and the size that is said.
    unsafe { QueryInformationJobObject(Some(job.handle()), JobObjectBasicAccountingInformation, (&raw mut told).cast(), size_of_val(&told) as u32, None) }.ok()?;
    Some((told.TotalKernelTime + told.TotalUserTime) as f64 / STEPS - processor_time()?)
}
