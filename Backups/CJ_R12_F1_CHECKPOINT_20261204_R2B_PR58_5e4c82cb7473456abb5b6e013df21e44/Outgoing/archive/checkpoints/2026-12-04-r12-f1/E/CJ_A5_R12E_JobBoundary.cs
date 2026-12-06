// Source-only Windows x64 Job primitive; no process creation, resumption or D adapter.
using System;
using System.ComponentModel;
using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;
using CoupleJudge.A5.R12D;
namespace CoupleJudge.A5.R12E;
internal sealed class JobBoundary : IDisposable
{
    [StructLayout(LayoutKind.Sequential)] private struct Basic {
        public long PerProcessTime, PerJobTime; public uint Flags;
        public UIntPtr MinWorkingSet, MaxWorkingSet; public uint ActiveLimit;
        public UIntPtr Affinity; public uint Priority, Scheduling;
    }
    [StructLayout(LayoutKind.Sequential)] private struct Io { public ulong ReadOps, WriteOps, OtherOps, ReadBytes, WriteBytes, OtherBytes; }
    [StructLayout(LayoutKind.Sequential)] private struct Extended {
        public Basic Basic; public Io Io; public UIntPtr ProcessMemory, JobMemory, PeakProcess, PeakJob;
    }
    [StructLayout(LayoutKind.Sequential)] private struct Accounting {
        public long TotalUser, TotalKernel, PeriodUser, PeriodKernel;
        public uint Faults, TotalProcesses, ActiveProcesses, TerminatedProcesses;
    }
    [DllImport("kernel32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    private static extern SafeFileHandle CreateJobObjectW(IntPtr attributes, string name);
    [DllImport("kernel32.dll", SetLastError=true)] [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool SetInformationJobObject(SafeFileHandle job, int cls, ref Extended data, uint size);
    [DllImport("kernel32.dll", SetLastError=true)] [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool QueryInformationJobObject(SafeFileHandle job, int cls, out Extended data, uint size, out uint returned);
    [DllImport("kernel32.dll", EntryPoint="QueryInformationJobObject", SetLastError=true)] [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool QueryAccounting(SafeFileHandle job, int cls, out Accounting data, uint size, out uint returned);
    [DllImport("kernel32.dll", SetLastError=true)] [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool TerminateJobObject(SafeFileHandle job, uint exitCode);
    private const uint RequiredFlags = 0x2000 | 0x0008 | 0x0200; // kill-on-close, active count, job memory
    private readonly SafeFileHandle handle;
    private JobBoundary(SafeFileHandle handle) { this.handle=handle; }
    // Caller must provision exclusive synthetic VM, trusted token, non-inherited handle and ACL first.
    // This primitive deliberately does not expose a handle, accept a process, or create a worker.
    internal static JobBoundary ConfigureEmpty(Limits limits) {
        if (!OperatingSystem.IsWindows() || RuntimeInformation.ProcessArchitecture != Architecture.X64 || limits == null || !limits.Valid ||
            Marshal.SizeOf<Basic>() != 64 || Marshal.SizeOf<Extended>() != 144 || Marshal.SizeOf<Accounting>() != 48)
            throw new InvalidOperationException("JOB_ABI_OR_LIMITS_UNVERIFIED");
        var h=CreateJobObjectW(IntPtr.Zero,null);
        if (h.IsInvalid) { int err=Marshal.GetLastWin32Error(); h.Dispose(); throw new Win32Exception(err); }
        try {
            var data=new Extended { Basic=new Basic { Flags=RequiredFlags, ActiveLimit=(uint)limits.MaxProcesses }, JobMemory=new UIntPtr((ulong)limits.MemoryBytes) };
            if (!SetInformationJobObject(h,9,ref data,144)) throw new Win32Exception(Marshal.GetLastWin32Error());
            if (!QueryInformationJobObject(h,9,out var got,144,out var size)) throw new Win32Exception(Marshal.GetLastWin32Error());
            if (size!=144 || got.Basic.Flags!=RequiredFlags || got.Basic.ActiveLimit!=data.Basic.ActiveLimit || got.JobMemory!=data.JobMemory)
                throw new InvalidOperationException("JOB_LIMIT_READBACK_MISMATCH");
            return new JobBoundary(h);
        } catch { h.Dispose(); throw; }
    }
    // Snapshot only. Zero is NOT proof of final closure while admission or late creation is possible.
    internal uint ActiveSnapshot() {
        if (!QueryAccounting(handle,1,out var got,48,out var size)) throw new Win32Exception(Marshal.GetLastWin32Error());
        if (size!=48) throw new InvalidOperationException("JOB_ACCOUNTING_SIZE");
        return got.ActiveProcesses;
    }
    internal void RequestTermination() { if (!TerminateJobObject(handle,1)) throw new Win32Exception(Marshal.GetLastWin32Error()); }
    public void Dispose() => handle.Dispose();
}
