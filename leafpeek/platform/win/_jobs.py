"""The Windows functions for job objects, declared through ctypes (spec decision 1 of "LeafPeek's tests pass on Windows").

A job object is Windows' way of grouping processes: every process assigned to a job, and every process those start, belongs to
it, and `TerminateJobObject` ends them all. Kept apart from `_system.py`, whose functions all ask about a window or the screen.
Every function here acts only on a job LeafPeek made and on the process handle of a program LeafPeek itself started; none opens
or asks about any other process. Declarations are built on the first call and kept, so importing this module touches nothing.
"""

from __future__ import annotations

import ctypes
import functools
from ctypes import wintypes

JOB_OBJECT_LIMIT_BREAKAWAY_OK = 0x00000800  # a program started with CREATE_BREAKAWAY_FROM_JOB leaves the job
JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x00002000  # everything in the job ends when its last handle is closed
JOB_OBJECT_EXTENDED_LIMIT_INFORMATION = 9  # the information class SetInformationJobObject is given


class _BasicLimits(ctypes.Structure):
    _fields_ = [("PerProcessUserTimeLimit", ctypes.c_longlong), ("PerJobUserTimeLimit", ctypes.c_longlong),
                ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD), ("SchedulingClass", wintypes.DWORD)]


class _IoCounters(ctypes.Structure):
    _fields_ = [(name, ctypes.c_ulonglong) for name in ("ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
                                                         "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]


class ExtendedLimits(ctypes.Structure):
    """JOBOBJECT_EXTENDED_LIMIT_INFORMATION."""

    _fields_ = [("BasicLimitInformation", _BasicLimits), ("IoInfo", _IoCounters), ("ProcessMemoryLimit", ctypes.c_size_t),
                ("JobMemoryLimit", ctypes.c_size_t), ("PeakProcessMemoryUsed", ctypes.c_size_t),
                ("PeakJobMemoryUsed", ctypes.c_size_t)]


def _declare(function, result, *arguments):
    function.restype = result
    function.argtypes = list(arguments)
    return function


@functools.cache
def kernel32():
    lib = ctypes.WinDLL("kernel32", use_last_error=True)
    handle = wintypes.HANDLE
    _declare(lib.CreateJobObjectW, handle, ctypes.c_void_p, wintypes.LPCWSTR)
    _declare(lib.SetInformationJobObject, wintypes.BOOL, handle, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD)
    _declare(lib.AssignProcessToJobObject, wintypes.BOOL, handle, handle)
    _declare(lib.TerminateJobObject, wintypes.BOOL, handle, wintypes.UINT)
    _declare(lib.CloseHandle, wintypes.BOOL, handle)
    return lib


def failed(what: str) -> OSError:
    """An OSError naming Windows' error for the call that just failed."""
    code = ctypes.get_last_error()
    error = ctypes.WinError(code)
    return OSError(error.errno, f"{what} failed: {error.strerror}", None, code)


def new_job() -> int:
    """A job that ends everything in it when its last handle closes, and lets a program leave it on purpose."""
    lib = kernel32()
    job = lib.CreateJobObjectW(None, None)
    if not job:
        raise failed("CreateJobObjectW")
    limits = ExtendedLimits()
    limits.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE | JOB_OBJECT_LIMIT_BREAKAWAY_OK
    if not lib.SetInformationJobObject(job, JOB_OBJECT_EXTENDED_LIMIT_INFORMATION, ctypes.byref(limits), ctypes.sizeof(limits)):
        error = failed("SetInformationJobObject")
        lib.CloseHandle(job)
        raise error
    return job


def assign(job: int, process_handle: int) -> None:
    if not kernel32().AssignProcessToJobObject(job, process_handle):
        raise failed("AssignProcessToJobObject")


def terminate(job: int) -> None:
    """Ends every process in the job. Raises OSError when Windows refuses."""
    if not kernel32().TerminateJobObject(job, 1):
        raise failed("TerminateJobObject")


def close(job: int) -> None:
    kernel32().CloseHandle(job)
