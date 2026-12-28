using System;
using System.Buffers.Binary;
using System.Diagnostics;
using System.IO;
using System.IO.Pipes;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Security.Principal;
using System.Text.Json;
using System.Threading;
using System.Threading.Tasks;

namespace B53.R33;

public sealed record ReportBinding(Guid Approval,string Manifest,Guid Instance,Peer Observer,Peer Controller,string Scope);
internal sealed record PublishedReport(ReportBinding Binding,byte[] Bytes,string Sha256);
public static class WindowsGrantSession
{
    private static string PipeName(Guid id,string role) => "BTWN.R33."+id.ToString("N")+"."+role;
    private static long Now() => DateTimeOffset.UtcNow.ToUnixTimeSeconds();
    // Entry for the independently pinned provisioning-side PowerShell host.
    // A substituted issuer cannot be its own first verifier.
    public static async Task<int> StartVerifiedIssuer(string expectedHead)
    {
        using var store=new ProtectedStore();
        var (policy,release,_,_)=Bootstrap.Load(store);
        Bootstrap.Equal(release.Candidate,expectedHead);
        store.CheckPackage();
        var git=new GitSnapshot(id=>store.Read("objects/"+id[..2]+"/"+id[2..],32*1024*1024));
        git.Verify(release);
        if(release.Scope==GrantIssuer.Scope) git.VerifyArchivedSources();
        BuildVerification.Verify(policy,release,store.FileHash);
        var start=new ProcessStartInfo(Path.Combine(ProtectedStore.Root,"issuer.exe")){
            UseShellExecute=false,WorkingDirectory=ProtectedStore.Root
        };
        start.Environment.Clear();
        start.Environment["SystemRoot"]=@"C:\Windows";
        start.Environment["WINDIR"]=@"C:\Windows";
        using var issuer=Process.Start(start) ?? throw new IOException("issuer launch");
        await issuer.WaitForExitAsync();
        return issuer.ExitCode;
    }
    private static async Task<byte[]> ReadFrame(Stream pipe,int max,CancellationToken ct)
    {
        var prefix=new byte[4];
        await pipe.ReadExactlyAsync(prefix,ct);
        int count=BinaryPrimitives.ReadInt32LittleEndian(prefix);
        if(count<=0 || count>max) throw new InvalidDataException("frame size");
        byte[] data=new byte[count];
        await pipe.ReadExactlyAsync(data,ct);
        return data;
    }
    private static async Task SendFrame(Stream pipe,byte[] data,CancellationToken ct)
    {
        byte[] prefix=new byte[4];
        BinaryPrimitives.WriteInt32LittleEndian(prefix,data.Length);
        await pipe.WriteAsync(prefix,ct);
        await pipe.WriteAsync(data,ct);
        await pipe.FlushAsync(ct);
    }
    internal static ObservedRun AuthenticateReport(ReportBinding expected,Peer observed,PublishedReport frame,string evidenceHash)
    {
        if(observed!=expected.Observer || frame.Binding!=expected || frame.Bytes==null || frame.Bytes.Length>1048576)
            throw new UnauthorizedAccessException("report publisher or launch");
        Bootstrap.Equal(Bootstrap.Hash(frame.Bytes),frame.Sha256);
        using var json=JsonDocument.Parse(frame.Bytes);
        int count=0,observations=0;
        foreach(var property in json.RootElement.EnumerateObject()) {
            if(property.Name=="r33_evidence_sha256") {
                Bootstrap.Equal(property.Value.GetString(),evidenceHash);
                observations++;
            }
            if(property.Name!="r33_binding") continue;
            count++;
            if(property.Value.Deserialize<ReportBinding>(Bootstrap.Json)!=expected)
                throw new UnauthorizedAccessException("stale observer payload");
        }
        if(count!=1 || observations!=1) throw new InvalidDataException("missing or duplicate report binding");
        return new ObservedRun(0,0,false,true,true,new MemoryStream(frame.Bytes,false),frame.Sha256);
    }
    internal sealed record Seal(byte[] Content,byte[] Signature);
    internal static byte[] VerifySeal(Seal sealedRecord,ECDsa key)
    {
        if (!key.VerifyData(sealedRecord.Content,sealedRecord.Signature,HashAlgorithmName.SHA256))
            throw new InvalidDataException("audit signature");
        return sealedRecord.Content;
    }
    internal static void Audit(string dir,string name,object record,ECDsa key)
    {
        byte[] content=JsonSerializer.SerializeToUtf8Bytes(record);
        byte[] signature=key.SignData(content,HashAlgorithmName.SHA256);
        using var file=new FileStream(Path.Combine(dir,name),FileMode.CreateNew,FileAccess.ReadWrite,FileShare.None,4096,FileOptions.WriteThrough);
        file.Write(JsonSerializer.SerializeToUtf8Bytes(new Seal(content,signature)));
        file.Flush(true);
        file.Position=0;
        var persisted=JsonSerializer.Deserialize<Seal>(file,Bootstrap.Json);
        if (!VerifySeal(persisted,key).AsSpan().SequenceEqual(content)) throw new InvalidDataException("audit readback");
    }

    // Sole issuer entry. All inputs, including current approval, are selected
    // by protected offline provisioning. No command-line or peer policy input.
    public static async Task AuthorizeChild()
    {
        try { await RunProtected(); }
        catch(Exception failure) {
            // Independent Windows Application log for bootstrap failures and
            // unavailable journals. Never register/configure a source here.
            try { LogFailure(failure.GetType().Name); }
            catch(Exception auditFailure) {throw new AggregateException("issuer and fallback audit failed",failure,auditFailure);}
            throw;
        }
    }
    [DllImport("advapi32",CharSet=CharSet.Unicode,SetLastError=true)]
    private static extern IntPtr RegisterEventSourceW(string server,string source);
    [DllImport("advapi32",CharSet=CharSet.Unicode,SetLastError=true)]
    private static extern bool ReportEventW(IntPtr source,ushort type,ushort category,uint id,IntPtr sid,
        ushort count,uint size,[MarshalAs(UnmanagedType.LPArray,ArraySubType=UnmanagedType.LPWStr)] string[] message,IntPtr raw);
    [DllImport("advapi32")] private static extern bool DeregisterEventSource(IntPtr source);
    private static void LogFailure(string kind)
    {
        IntPtr source=RegisterEventSourceW(null,"BTWN-R33-Issuer");
        if(source==IntPtr.Zero) throw new System.ComponentModel.Win32Exception();
        try {
            if(!ReportEventW(source,1,0,3306,IntPtr.Zero,1,0,new[]{"R3.3 issuance denied: "+kind},IntPtr.Zero))
                throw new System.ComponentModel.Win32Exception();
        } finally {DeregisterEventSource(source);}
    }
    private static async Task RunProtected()
    {
        using var store=new ProtectedStore();
        var (policy,release,ownerKey,record)=Bootstrap.Load(store);
        Bootstrap.Equal(Environment.ProcessPath,Path.Combine(ProtectedStore.Root,"issuer.exe"));
        if(typeof(WindowsGrantSession).Assembly.IsDynamic || typeof(WindowsGrantSession).Assembly.Location.Length!=0)
            throw new UnauthorizedAccessException("issuer must contain its reviewed implementation in the measured executable");
        store.CheckPackage();
        store.HoldLedger(policy.Issuer);
        store.HoldFaultLedger(policy.Issuer);
        using var key=CngKey.Open("BTWN-R33-Audit-v1",CngProvider.MicrosoftSoftwareKeyStorageProvider);
        using var audit=new ECDsaCng(key);
        Bootstrap.Equal(Bootstrap.Hash(audit.ExportSubjectPublicKeyInfo()),policy.AuditKeyId);
        var approval=record.Approval;
        Guid instance=Guid.NewGuid();
        string prefix=approval.Id.ToString("N");
        var watch=Stopwatch.StartNew();
        using var lifetime=new CancellationTokenSource(TimeSpan.FromMinutes(30));
        var ct=lifetime.Token;
        using var job=WindowsLauncher.Job(policy.Issuer);
        try {
            // Reserve before launch. A partial journal or crash requires a new approval.
            Audit(ProtectedStore.Ledger,prefix+".attempt",new {approval.Id,approval.Manifest,approval.Scope,instance},audit);
            var git=new GitSnapshot(id=>store.Read("objects/"+id[..2]+"/"+id[2..],32*1024*1024));
            git.Verify(release);
            if(release.Scope==GrantIssuer.Scope) git.VerifyArchivedSources();
            BuildVerification.Verify(policy,release,store.FileHash);
            using var op=WindowsLauncher.Pipe(PipeName(instance,"observer"),policy.Issuer,policy.Observer);
            using var cp=WindowsLauncher.Pipe(PipeName(instance,"controller"),policy.Issuer,policy.Controller);
            using var observer=WindowsLauncher.Start("observer",policy.ObserverAccount,policy.Observer,instance,job);
            using var child=WindowsLauncher.Start("controller",policy.ControllerAccount,policy.Controller,instance,job);
            NamedPipeServerStream active=op;
            var boundary=new WindowsLaunchBoundary(observer,child,job,()=>active,()=>policy.ManifestHash);
            var issuer=new GrantIssuer(ownerKey,policy.Owner,policy.Issuer,policy.Observer,policy.Controller,
                policy.ManifestHash,ProtectedStore.Ledger,boundary,Now,instance,audit,release.Scope);
            var channel=new GrantChannel(issuer);
            await op.WaitForConnectionAsync(ct);
            await Hello(op,1,ct);
            channel.ObserverConnected(approval,Convert.FromBase64String(record.Signature));
            var launch=boundary.HeldLaunch();
            var binding=new ReportBinding(approval.Id,approval.Manifest,instance,launch.Observer,launch.Child,approval.Scope);
            await SendFrame(op,JsonSerializer.SerializeToUtf8Bytes(binding),ct);
            await Hello(op,1,ct);
            active=cp;
            await cp.WaitForConnectionAsync(ct);
            await Hello(cp,2,ct);
            await channel.ChildConnected(cp,ct);
            await SendFrame(cp,JsonSerializer.SerializeToUtf8Bytes(binding),ct);
            byte[] evidence=await ReadFrame(cp,ReviewedRoles.EvidenceLimit(binding.Scope),ct);
            if(boundary.ConnectedPeer()!=binding.Controller) throw new UnauthorizedAccessException("controller evidence sender");
            await cp.WriteAsync(new byte[]{1},ct);
            await cp.FlushAsync(ct);
            await child.WaitForExitAsync(ct);
            if(child.ExitCode!=0) throw new InvalidDataException("controller role failed");
            active=op;
            await SendFrame(op,evidence,ct);
            // Verify the sender after the final pipe read, while it waits for our receipt.
            var frame=Bootstrap.Parse<PublishedReport>(await ReadFrame(op,1500000,ct));
            var observed=AuthenticateReport(binding,boundary.ConnectedPeer(),frame,Bootstrap.Hash(evidence));
            string reportName=prefix+"."+instance.ToString("N")+".report";
            Audit(ProtectedStore.Ledger,reportName,frame,audit);
            await op.WriteAsync(new byte[]{1},ct);
            await op.FlushAsync(ct);
            await Task.WhenAll(observer.WaitForExitAsync(ct),child.WaitForExitAsync(ct));
            ct.ThrowIfCancellationRequested();
            issuer.Complete(()=>boundary.MeasureExit(observed with {TimedOut=watch.Elapsed>=TimeSpan.FromMinutes(30)}));
        } catch(Exception error) {
            bool empty=false;
            try {
                if(!WindowsLauncher.TerminateJobObject(job,1)) throw new System.ComponentModel.Win32Exception();
                var cleanup=Stopwatch.StartNew();
                while(!(empty=WindowsLaunchBoundary.Empty(job)) && cleanup.Elapsed<TimeSpan.FromSeconds(5))
                    await Task.Delay(25);
            } finally {
                var failure=new {approval.Id,approval.Manifest,approval.Scope,instance,error=error.GetType().Name,elapsedMs=watch.ElapsedMilliseconds,empty};
                string name=prefix+"."+instance.ToString("N")+".failure";
                try { Audit(ProtectedStore.Ledger,name,failure,audit); }
                catch { Audit(ProtectedStore.FaultLedger,name,new {auditFault=true,failure},audit); }
            }
            throw;
        }
    }
    private static async Task Hello(Stream pipe,byte expected,CancellationToken ct)
    {
        var hello=new byte[1]; await pipe.ReadExactlyAsync(hello,ct);
        if(hello[0]!=expected) throw new InvalidDataException("unexpected role");
    }
    private static async Task<NamedPipeClientStream> Connect(Guid id,string role,RootPolicy policy,CancellationToken ct)
    {
        var pipe=new NamedPipeClientStream(".",PipeName(id,role),PipeDirection.InOut,PipeOptions.Asynchronous,TokenImpersonationLevel.Identification);
        try {
            await pipe.ConnectAsync(ct);
            using var server=WindowsLaunchBoundary.Server(pipe,policy);
            await pipe.WriteAsync(new byte[]{role=="observer"?(byte)1:(byte)2},ct);
            await pipe.FlushAsync(ct);
            return pipe;
        } catch {pipe.Dispose();throw;}
    }
    // Called only by the measured role image. Observer retains its live
    // connection until the issuer acknowledges its exact report bytes.
    internal static async Task RunObserver(Guid instance)
    {
        using var store=new ProtectedStore();
        var policy=Bootstrap.Parse<RootPolicy>(store.Read("policy.json"));
        using var ct=new CancellationTokenSource(TimeSpan.FromMinutes(30));
        using var pipe=await Connect(instance,"observer",policy,ct.Token);
        var binding=Bootstrap.Parse<ReportBinding>(await ReadFrame(pipe,4096,ct.Token));
        using var me=LaunchedProcess.Query(Environment.ProcessId);
        if(binding.Instance!=instance || binding.Observer!=WindowsLaunchBoundary.Observe(me)) throw new UnauthorizedAccessException("observer binding");
        using var child=LaunchedProcess.Query(binding.Controller.Pid);
        if(WindowsLaunchBoundary.Observe(child)!=binding.Controller) throw new UnauthorizedAccessException("controller generation");
        // Retain the controller process object before it receives its grant.
        await pipe.WriteAsync(new byte[]{1},ct.Token);
        await pipe.FlushAsync(ct.Token);
        byte[] input=await ReadFrame(pipe,ReviewedRoles.EvidenceLimit(binding.Scope),ct.Token);
        await child.WaitForExitAsync(ct.Token);
        if(child.ExitCode!=0) throw new InvalidDataException("observed controller exit");
        byte[] report=await ReviewedRoles.Observe(binding,child.ExitCode,input,store,ct.Token);
        await SendFrame(pipe,JsonSerializer.SerializeToUtf8Bytes(new PublishedReport(binding,report,Bootstrap.Hash(report))),ct.Token);
        await Hello(pipe,1,ct.Token);
    }
    internal static async Task RunController(Guid instance)
    {
        using var store=new ProtectedStore();
        var policy=Bootstrap.Parse<RootPolicy>(store.Read("policy.json"));
        using var ct=new CancellationTokenSource(TimeSpan.FromMinutes(30));
        using var pipe=await Connect(instance,"controller",policy,ct.Token);
        byte[] grant=new byte[32];
        try {
            await pipe.ReadExactlyAsync(grant,ct.Token);
            await pipe.WriteAsync(grant,ct.Token);
            await pipe.FlushAsync(ct.Token);
            await Hello(pipe,1,ct.Token);
        } finally {CryptographicOperations.ZeroMemory(grant);}
        var binding=Bootstrap.Parse<ReportBinding>(await ReadFrame(pipe,4096,ct.Token));
        using var me=LaunchedProcess.Query(Environment.ProcessId);
        if(binding.Instance!=instance || WindowsLaunchBoundary.Observe(me)!=binding.Controller)
            throw new UnauthorizedAccessException("controller binding");
        byte[] evidence=await ReviewedRoles.Control(binding,store,ct.Token);
        await SendFrame(pipe,evidence,ct.Token);
        await Hello(pipe,1,ct.Token);
    }
}
