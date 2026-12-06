using System;
using System.ComponentModel;
using System.Diagnostics;
using System.IO.Pipes;
using System.Runtime.InteropServices;
using System.Security.Principal;
using Microsoft.Win32.SafeHandles;

namespace B53.R33;

// Host retains ownership of all handles. One authenticated pipe connection per
// call. The issuer serializes dispatch and selects the connection internally.
internal sealed class WindowsLaunchBoundary : ILaunchBoundary
{
    // R3.2 native layouts and flags. Query the retained launch Job itself.
    [StructLayout(LayoutKind.Sequential)] internal struct BasicLimits { public long perProcess,perJob; public uint flags; public UIntPtr minWorking,maxWorking; public uint activeLimit; public UIntPtr affinity; public uint priority,scheduling; }
    [StructLayout(LayoutKind.Sequential)] internal struct IOCounts { public ulong a,b,c,d,e,f; }
    [StructLayout(LayoutKind.Sequential)] internal struct ExtendedLimits { public BasicLimits basic; public IOCounts io; public UIntPtr processMem,jobMem,peakProcess,peakJob; }
    [StructLayout(LayoutKind.Sequential)] struct Accounting { public long a,b,c,d; public uint faults,total,active,terminated; }
    [DllImport("kernel32", EntryPoint="QueryInformationJobObject", SetLastError=true)]
    private static extern bool Limits(SafeFileHandle job,int kind,out ExtendedLimits info,uint size,IntPtr returned);
    [DllImport("kernel32", EntryPoint="QueryInformationJobObject", SetLastError=true)]
    private static extern bool Counts(SafeFileHandle job,int kind,out Accounting info,uint size,IntPtr returned);
    [DllImport("kernel32", SetLastError=true)]
    private static extern bool GetNamedPipeClientProcessId(SafePipeHandle pipe, out uint pid);
    [DllImport("kernel32", SetLastError=true)]
    private static extern bool GetNamedPipeServerProcessId(SafePipeHandle pipe, out uint pid);
    [DllImport("kernel32", SetLastError=true)]
    private static extern bool IsProcessInJob(SafeProcessHandle process, SafeFileHandle job, out bool member);
    [DllImport("advapi32", SetLastError=true)]
    private static extern bool OpenProcessToken(SafeProcessHandle process, uint access, out SafeAccessTokenHandle token);
    private readonly LaunchedProcess observer, child;
    private readonly SafeFileHandle job;
    private readonly Func<NamedPipeServerStream> connection;
    private readonly Func<string> measure;

    public WindowsLaunchBoundary(LaunchedProcess retainedObserver, LaunchedProcess retainedChild, SafeFileHandle exactJob,
                                 Func<NamedPipeServerStream> issuerConnection, Func<string> lockedManifest)
    {
        observer = retainedObserver;
        child = retainedChild;
        job = exactJob;
        connection = issuerConnection;
        measure = lockedManifest;
    }

    public string MeasuredManifest() => measure();
    public string IssuerSid
    {
        get { using var identity = WindowsIdentity.GetCurrent(); return identity.User.Value; }
    }
    internal static Peer Observe(LaunchedProcess process)
    {
        if (!OpenProcessToken(process.SafeHandle, 8, out var token)) throw new Win32Exception();
        using (token)
        using (var identity = new WindowsIdentity(token.DangerousGetHandle()))
            return new Peer(identity.User.Value, process.Id, process.Generation);
    }

    internal static void CheckServer(NamedPipeClientStream pipe, LaunchedProcess heldIssuer, Peer pinnedIssuer)
    {
        if (!GetNamedPipeServerProcessId(pipe.SafePipeHandle, out uint pid)) throw new Win32Exception();
        if (pid != heldIssuer.Id || Observe(heldIssuer) != pinnedIssuer || heldIssuer.HasExited)
            throw new UnauthorizedAccessException("issuer endpoint");
    }

    public Peer ConnectedPeer()
    {
        var pipe = connection();
        if (!GetNamedPipeClientProcessId(pipe.SafePipeHandle, out uint pid)) throw new Win32Exception();
        // Only accept the two retained process objects. Never reopen a PID.
        var process = pid == observer.Id ? observer : pid == child.Id ? child : null;
        if (process == null || process.HasExited) throw new UnauthorizedAccessException("unknown peer");
        Peer peer = Observe(process);
        string sid = null;
        pipe.RunAsClient(() => {
            using var client = WindowsIdentity.GetCurrent(true);
            sid = client?.User?.Value;
        });
        if (sid != peer.Sid || process.HasExited) throw new UnauthorizedAccessException("peer changed");
        return peer;
    }

    public Launch HeldLaunch()
    {
        if (job.IsInvalid || job.IsClosed || child.HasExited) throw new UnauthorizedAccessException("inactive job");
        if (!IsProcessInJob(child.SafeHandle, job, out bool member)) throw new Win32Exception();
        if (!IsProcessInJob(observer.SafeHandle, job, out bool observerMember)) throw new Win32Exception();
        if (!Limits(job,9,out var limits,(uint)Marshal.SizeOf<ExtendedLimits>(),IntPtr.Zero)) throw new Win32Exception();
        ValidateContainment(observerMember,member,limits.basic.flags);
        return new Launch(Observe(observer), Observe(child), member, !observer.HasExited);
    }

    internal static void ValidateContainment(bool observerMember,bool childMember,uint flags)
    {
        if (!observerMember || !childMember || (flags & 0x2000)==0 || (flags & 0x1800)!=0)
            throw new UnauthorizedAccessException("job limits");
    }

    internal ObservedRun MeasureExit(ObservedRun evidence)
    {
        if (!observer.HasExited || !child.HasExited) throw new UnauthorizedAccessException("live process");
        if (!Counts(job,1,out var counts,(uint)Marshal.SizeOf<Accounting>(),IntPtr.Zero)) throw new Win32Exception();
        return evidence with { ObserverExit=observer.ExitCode, ControllerExit=child.ExitCode,
            TreeEmpty=evidence.TreeEmpty && counts.active==0 };
    }

    internal static bool Empty(SafeFileHandle job)
    {
        if (!Counts(job,1,out var counts,(uint)Marshal.SizeOf<Accounting>(),IntPtr.Zero)) throw new Win32Exception();
        return counts.active==0;
    }
    internal static LaunchedProcess Server(NamedPipeClientStream pipe,RootPolicy policy)
    {
        if (!GetNamedPipeServerProcessId(pipe.SafePipeHandle,out uint pid)) throw new Win32Exception();
        var process=LaunchedProcess.Query(checked((int)pid));
        try {
            var peer=Observe(process);
            Bootstrap.Equal(peer.Sid,policy.Issuer);
            Bootstrap.Equal(process.Image,System.IO.Path.Combine(ProtectedStore.Root,"issuer.exe"));
            CheckServer(pipe,process,peer);
            return process;
        } catch {process.Dispose();throw;}
    }
}
