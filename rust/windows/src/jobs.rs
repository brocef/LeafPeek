//! Job objects, Windows' way of holding programs together: every program that one in a job starts belongs to it too, and one call ends them all. Only for jobs
//! that LeafPeek made and programs that it started. Follows `leafpeek/platform/win/_jobs.py`.

use std::io;
use std::os::windows::io::{AsRawHandle, FromRawHandle, OwnedHandle};
use std::process::Child;

use windows::Win32::Foundation::HANDLE;
use windows::Win32::System::JobObjects::{
    AssignProcessToJobObject, CreateJobObjectW, JOB_OBJECT_LIMIT_BREAKAWAY_OK, JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE, JOBOBJECT_EXTENDED_LIMIT_INFORMATION,
    JobObjectExtendedLimitInformation, SetInformationJobObject, TerminateJobObject,
};
use windows::Win32::System::Threading::GetCurrentProcess;

/// Everything in it ends when it is dropped, also when LeafPeek itself ends, however that happens. A program may leave it on purpose.
pub(crate) struct Job(OwnedHandle);

impl Job {
    pub(crate) fn new() -> io::Result<Self> {
        // SAFETY: the call gives a new handle or an error, and the handle belongs to nobody else.
        let job = Self(unsafe { OwnedHandle::from_raw_handle(CreateJobObjectW(None, None)?.0) });
        let mut limits = JOBOBJECT_EXTENDED_LIMIT_INFORMATION::default();
        limits.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE | JOB_OBJECT_LIMIT_BREAKAWAY_OK;
        // SAFETY: the job is open, and the call reads `limits`, which has the type and the size that it is told.
        unsafe { SetInformationJobObject(job.handle(), JobObjectExtendedLimitInformation, (&raw const limits).cast(), size_of_val(&limits) as u32) }?;
        Ok(job)
    }

    /// One without any limit, which holds this program and all that it starts from now on.
    pub(crate) fn around_this_program() -> io::Result<Self> {
        // SAFETY: the call gives a new handle or an error, and the handle belongs to nobody else.
        let job = Self(unsafe { OwnedHandle::from_raw_handle(CreateJobObjectW(None, None)?.0) });
        // SAFETY: the job is open, and so is this program's handle of itself.
        unsafe { AssignProcessToJobObject(job.handle(), GetCurrentProcess()) }?;
        Ok(job)
    }

    pub(crate) fn take_in(&self, program: &Child) -> io::Result<()> {
        // SAFETY: both handles are open: the job's, and the one that Rust holds of the program that it started.
        Ok(unsafe { AssignProcessToJobObject(self.handle(), HANDLE(program.as_raw_handle())) }?)
    }

    pub(crate) fn end(&self) -> io::Result<()> {
        // SAFETY: the job is open.
        Ok(unsafe { TerminateJobObject(self.handle(), 1) }?)
    }

    pub(crate) fn handle(&self) -> HANDLE {
        HANDLE(self.0.as_raw_handle())
    }
}
