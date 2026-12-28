using System;
using System.ComponentModel;
using System.Diagnostics;
using System.IO;
using System.IO.Pipes;
using System.Runtime.InteropServices;
using System.Security.Principal;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using Microsoft.Win32.SafeHandles;

namespace B53.R33;

internal sealed class LaunchedProcess : IDisposable
{
    internal readonly SafeProcessHandle SafeHandle;
    internal readonly int Id;
    internal LaunchedProcess(SafeProcessHandle h,int pid) {SafeHandle=h;Id=pid;}
    [DllImport("kernel32",SetLastError=true)] private static extern SafeProcessHandle OpenProcess(uint rights,bool inherit,int pid);
    [DllImport("kernel32",SetLastError=true)] private static extern bool GetProcessTimes(SafeProcessHandle h,out long created,out long end,out long kernel,out long user);
    [DllImport("kernel32",SetLastError=true)] private static extern uint WaitForSingleObject(SafeProcessHandle h,uint ms);
    [DllImport("kernel32",SetLastError=true)] private static extern bool GetExitCodeProcess(SafeProcessHandle h,out int code);
    [DllImport("kernel32",CharSet=CharSet.Unicode,SetLastError=true)] private static extern bool QueryFullProcessImageNameW(SafeProcessHandle h,uint flags,StringBuilder name,ref int length);
    internal static LaunchedProcess Query(int pid) {
        var h=OpenProcess(0x101000,false,pid); // SYNCHRONIZE | QUERY_LIMITED_INFORMATION
        if(h.IsInvalid) {h.Dispose();throw new Win32Exception();}
        return new LaunchedProcess(h,pid);
    }
    internal long Generation => GetProcessTimes(SafeHandle,out long created,out _,out _,out _) ? created : throw new Win32Exception();
    internal bool HasExited => WaitForSingleObject(SafeHandle,0) switch {0=>true,258=>false,_=>throw new Win32Exception()};
    internal int ExitCode => GetExitCodeProcess(SafeHandle,out int code) ? code : throw new Win32Exception();
    internal string Image {
        get {int size=32768;var name=new StringBuilder(size);
            if(!QueryFullProcessImageNameW(SafeHandle,0,name,ref size))throw new Win32Exception();return name.ToString();}
    }
    internal async Task WaitForExitAsync(CancellationToken token) {
        while(!HasExited) await Task.Delay(25,token);
    }
    public void Dispose() => SafeHandle.Dispose();
}

internal static class WindowsLauncher
{
    [StructLayout(LayoutKind.Sequential)] private struct SA { internal int size; internal IntPtr descriptor; internal int inherit; }
    [StructLayout(LayoutKind.Sequential)] private struct Startup {
        internal int cb; internal IntPtr reserved,desktop,title; internal uint x,y,cx,cy,xc,yc,fill,flags;
        internal ushort show,unused; internal IntPtr reserved2,input,output,error;
    }
    [StructLayout(LayoutKind.Sequential)] private struct Extended { internal Startup startup; internal IntPtr attributes; }
    [StructLayout(LayoutKind.Sequential)] private struct Pi { internal IntPtr process,thread; internal int pid,tid; }
    [StructLayout(LayoutKind.Sequential)] private struct Credential {
        internal uint flags,type; internal IntPtr target,comment; internal uint lo,hi,size; internal IntPtr secret;
        internal uint persist,count; internal IntPtr attrs,alias,user;
    }
    [DllImport("advapi32",CharSet=CharSet.Unicode,SetLastError=true)]
    private static extern bool ConvertStringSecurityDescriptorToSecurityDescriptorW(string text,uint revision,out IntPtr sd,IntPtr size);
    [DllImport("kernel32")] private static extern IntPtr LocalFree(IntPtr p);
    [DllImport("kernel32",CharSet=CharSet.Unicode,SetLastError=true)]
    private static extern SafePipeHandle CreateNamedPipeW(string name,uint access,uint mode,uint instances,uint output,uint input,uint timeout,ref SA sa);
    [DllImport("kernel32",CharSet=CharSet.Unicode,SetLastError=true)]
    private static extern SafeFileHandle CreateJobObjectW(ref SA sa,string name);
    [DllImport("kernel32",SetLastError=true)] private static extern bool SetInformationJobObject(SafeFileHandle h,int kind,ref WindowsLaunchBoundary.ExtendedLimits limits,int size);
    [DllImport("kernel32",SetLastError=true)] internal static extern bool TerminateJobObject(SafeFileHandle h,uint code);
    [DllImport("advapi32",CharSet=CharSet.Unicode,SetLastError=true)] private static extern bool CredReadW(string target,uint type,uint flags,out IntPtr credential);
    [DllImport("advapi32")] private static extern void CredFree(IntPtr credential);
    [DllImport("advapi32",CharSet=CharSet.Unicode,SetLastError=true)] private static extern bool LogonUserW(string name,string domain,IntPtr password,int type,int provider,out SafeAccessTokenHandle token);
    [DllImport("advapi32",CharSet=CharSet.Unicode,SetLastError=true)] private static extern bool CreateProcessAsUserW(SafeAccessTokenHandle token,string exe,StringBuilder args,IntPtr pa,IntPtr ta,bool inherit,uint flags,IntPtr env,string cwd,ref Extended start,out Pi info);
    [DllImport("kernel32",SetLastError=true)] private static extern bool InitializeProcThreadAttributeList(IntPtr p,int count,int flags,ref IntPtr length);
    [DllImport("kernel32",SetLastError=true)] private static extern bool UpdateProcThreadAttribute(IntPtr p,uint flags,IntPtr attr,IntPtr value,IntPtr size,IntPtr previous,IntPtr returned);
    [DllImport("kernel32")] private static extern void DeleteProcThreadAttributeList(IntPtr p);
    [DllImport("kernel32",SetLastError=true)] private static extern uint ResumeThread(SafeFileHandle thread);
    private static void Require(bool ok) { if (!ok) throw new Win32Exception(); }
    private static SA Descriptor(string sddl) {
        Require(ConvertStringSecurityDescriptorToSecurityDescriptorW(sddl,1,out var sd,IntPtr.Zero));
        return new SA{size=Marshal.SizeOf<SA>(),descriptor=sd};
    }
    internal static SafeFileHandle Job(string issuer) {
        var sa=Descriptor("D:P(A;;GA;;;SY)(A;;GA;;;"+issuer+")");
        try {
            var job=CreateJobObjectW(ref sa,null);
            try {
                Require(!job.IsInvalid);
                var limits=new WindowsLaunchBoundary.ExtendedLimits();
                limits.basic.flags=0x2000;
                Require(SetInformationJobObject(job,9,ref limits,Marshal.SizeOf(limits)));
                return job;
            } catch {job.Dispose();throw;}
        } finally {LocalFree(sa.descriptor);}
    }
    internal static NamedPipeServerStream Pipe(string name,string issuer,string client) {
        var sa=Descriptor("D:P(A;;GA;;;"+issuer+")(A;;GRGW;;;"+client+")");
        try {
            // FIRST_PIPE_INSTANCE, OVERLAPPED, DUPLEX; local connections only.
            var h=CreateNamedPipeW(@"\\.\pipe\"+name,0x40080003,8,1,4096,4096,0,ref sa);
            try {Require(!h.IsInvalid);return new NamedPipeServerStream(PipeDirection.InOut,true,false,h);}
            catch {h.Dispose();throw;}
        } finally {LocalFree(sa.descriptor);}
    }
    private static SafeAccessTokenHandle Token(string role,string account,string sid)
    {
        // Credential Manager entry belongs to the dedicated issuer user.
        Require(CredReadW("BTWN/R33/"+role,1,0,out var ptr));
        IntPtr password=IntPtr.Zero;
        int length=0;
        try {
            var cred=Marshal.PtrToStructure<Credential>(ptr);
            Bootstrap.Equal(Marshal.PtrToStringUni(cred.user),account);
            if(cred.size==0 || cred.size>512 || cred.size%2!=0) throw new InvalidDataException("credential encoding");
            var parts=account.Split('\\');
            if(parts.Length!=2) throw new InvalidDataException("role account");
            length=(int)cred.size;
            password=Marshal.AllocHGlobal(length+2);
            for(int i=0;i<length;i++) Marshal.WriteByte(password,i,Marshal.ReadByte(cred.secret,i));
            Marshal.WriteInt16(password,length,0);
            Require(LogonUserW(parts[1],parts[0],password,4,0,out var token));
            try {
                using var id=new WindowsIdentity(token.DangerousGetHandle());
                Bootstrap.Equal(id.User.Value,sid);
                if(new WindowsPrincipal(id).IsInRole(WindowsBuiltInRole.Administrator)) throw new UnauthorizedAccessException("privileged role");
                return token;
            } catch {token.Dispose();throw;}
        } finally {
            if(password!=IntPtr.Zero) {
                for(int i=0;i<length+2;i++) Marshal.WriteByte(password,i,0);
                Marshal.FreeHGlobal(password);
            }
            CredFree(ptr);
        }
    }
    internal static LaunchedProcess Start(string role,string account,string sid,Guid launch,SafeFileHandle job)
    {
        using var token=Token(role,account,sid);
        string exe=Path.Combine(ProtectedStore.Root,role+".exe");
        var args=new StringBuilder("\""+exe+"\" "+launch.ToString("N"));
        IntPtr size=IntPtr.Zero;
        InitializeProcThreadAttributeList(IntPtr.Zero,1,0,ref size);
        if(size==IntPtr.Zero) throw new Win32Exception();
        var list=Marshal.AllocHGlobal(size);
        var value=Marshal.AllocHGlobal(IntPtr.Size);
        var env=Marshal.StringToHGlobalUni("SystemRoot=C:\\Windows\0WINDIR=C:\\Windows\0\0");
        bool initialized=false;
        try {
            Require(InitializeProcThreadAttributeList(list,1,0,ref size)); initialized=true;
            Marshal.WriteIntPtr(value,job.DangerousGetHandle());
            Require(UpdateProcThreadAttribute(list,0,(IntPtr)0x2000D,value,(IntPtr)IntPtr.Size,IntPtr.Zero,IntPtr.Zero));
            var start=new Extended{attributes=list};
            start.startup.cb=Marshal.SizeOf<Extended>();
            // R3.2 atomic JOB_LIST assignment. No handles or caller environment inherited.
            Require(CreateProcessAsUserW(token,exe,args,IntPtr.Zero,IntPtr.Zero,false,0x08080404,env,ProtectedStore.Root,ref start,out var pi));
            var process=new LaunchedProcess(new SafeProcessHandle(pi.process,true),pi.pid);
            using var thread=new SafeFileHandle(pi.thread,true);
            try {
                // Retain the creation handle itself through exit, without PID lookup.
                Bootstrap.Equal(WindowsLaunchBoundary.Observe(process).Sid,sid);
                Require(ResumeThread(thread)==1);
                return process;
            } catch {process.Dispose();throw;}
        } finally {
            if(initialized) DeleteProcThreadAttributeList(list);
            Marshal.FreeHGlobal(list); Marshal.FreeHGlobal(value); Marshal.FreeHGlobal(env);
            GC.KeepAlive(job);
        }
    }
}
