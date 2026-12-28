using System;
using System.Diagnostics;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Threading;
using System.Threading.Tasks;

namespace B53.R33;

internal static class ReviewedRoles
{
    internal const int MaxEvidence=64*1024*1024;
    internal static int EvidenceLimit(string scope) => scope switch {
        GrantIssuer.NativeScope => 4096, GrantIssuer.Scope => MaxEvidence,
        _ => throw new UnauthorizedAccessException("unknown evidence scope")
    };
    internal static byte[] NativePayload(ReportBinding binding) =>
        JsonSerializer.SerializeToUtf8Bytes(new {fixture="R33-NATIVE-IPC-1",binding});

    internal static byte[] NativeReport(ReportBinding binding,int exit,byte[] evidence)
    {
        if(binding.Scope!=GrantIssuer.NativeScope || exit!=0 || evidence==null ||
            !NativePayload(binding).AsSpan().SequenceEqual(evidence))
            throw new UnauthorizedAccessException("native observation");
        return JsonSerializer.SerializeToUtf8Bytes(new {
            status="NATIVE_ONLY_FIXTURE_OBSERVED_PENDING_SUPERVISOR",scope=binding.Scope,
            r33_binding=binding,r33_evidence_sha256=Bootstrap.Hash(evidence),controller_actual_exit=exit,
            business_acceptance="NOT_EXECUTED",full_integration="BLOCKED",release_gate="V1_NO_GO"});
    }
    private const string Pwsh=@"C:\Program Files\PowerShell\7\pwsh.exe";
    private const string PwshDigest="E94166ED9F376559C1359BAFB08BC49E463A494C330F67644EC1D9F1FFEB5EE5";
    // Only the embedded adapter is evaluated. IPC data is a separate JSON value.
    private const string Loader="$ErrorActionPreference='Stop';try {$request=[Console]::In.ReadToEnd()|ConvertFrom-Json -AsHashtable -Depth 48 -DateKind String; & ([scriptblock]::Create($request.Adapter)) $request} catch {[Console]::Error.WriteLine($_.Exception.Message);exit 1}";

    internal static Task<byte[]> Control(ReportBinding binding,ProtectedStore store,CancellationToken ct) =>
        Run("controller",binding,null,null,store,ct);
    internal static Task<byte[]> Observe(ReportBinding binding,int exit,byte[] evidence,ProtectedStore store,CancellationToken ct) =>
        Run("observer",binding,exit,evidence,store,ct);

    private static async Task<byte[]> Capture(Stream stream,int limit,CancellationToken ct)
    {
        using var result=new MemoryStream();
        var buffer=new byte[32768];
        int n;
        while((n=await stream.ReadAsync(buffer,ct))!=0) {
            if(result.Length+n>limit) throw new InvalidDataException("role output limit");
            result.Write(buffer,0,n);
        }
        return result.ToArray();
    }

    private static async Task<byte[]> Run(string role,ReportBinding binding,int? exit,byte[] evidence,
        ProtectedStore store,CancellationToken ct)
    {
        var policy=Bootstrap.Parse<RootPolicy>(store.Read("policy.json"));
        byte[] manifest=store.Read("manifest.json");
        Bootstrap.VerifyRoot(policy,manifest,store.Read("manifest.sig",256));
        Bootstrap.Equal(binding.Manifest,Bootstrap.Hash(manifest));
        var release=Bootstrap.Parse<Release>(manifest);
        return await Dispatch(release,role,binding,exit,evidence,store,ct);
    }
    internal static async Task<byte[]> Dispatch(Release release,string role,ReportBinding binding,int? exit,
        byte[] evidence,ProtectedStore store,CancellationToken ct)
    {
        Bootstrap.VerifyScope(release,binding.Scope);
        if(binding.Scope==GrantIssuer.NativeScope) {
            ct.ThrowIfCancellationRequested();
            return role switch {
                "controller" when exit==null && evidence==null => NativePayload(binding),
                "observer" when exit.HasValue => NativeReport(binding,exit.Value,evidence),
                _ => throw new UnauthorizedAccessException("native role")
            };
        }
        using var script=typeof(ReviewedRoles).Assembly.GetManifestResourceStream("B53.Observe.ps1")
            ?? throw new InvalidDataException("missing embedded role adapter");
        using var bytes=new MemoryStream();
        script.CopyTo(bytes);
        Bootstrap.Equal(Bootstrap.Hash(bytes.ToArray()),release.SourceHashes["Development/Review/B53_F06_R33/Observe.ps1"]);
        var request=new {Role=role,Binding=binding,Exit=exit,Evidence=evidence,release.Governance,release.RegistryBlob,
            Adapter=new UTF8Encoding(false,true).GetString(bytes.ToArray())};
        // Pin the registered host and retain its protected installation path through exit.
        Bootstrap.Equal(store.ExternalToolHash(Pwsh),PwshDigest);
        var start=new ProcessStartInfo(Pwsh){UseShellExecute=false,RedirectStandardInput=true,
            RedirectStandardOutput=true,RedirectStandardError=true,CreateNoWindow=true,
            StandardInputEncoding=new UTF8Encoding(false),WorkingDirectory=ProtectedStore.Root};
        foreach(string arg in new[]{"-NoLogo","-NoProfile","-NonInteractive","-Command",Loader}) start.ArgumentList.Add(arg);
        using var process=Process.Start(start) ?? throw new IOException("PowerShell launch");
        try {
            var stdout=Capture(process.StandardOutput.BaseStream,role=="observer"?1048576:MaxEvidence,ct);
            var stderr=Capture(process.StandardError.BaseStream,65536,ct);
            await JsonSerializer.SerializeAsync(process.StandardInput.BaseStream,request,cancellationToken:ct);
            process.StandardInput.Close();
            await Task.WhenAll(stdout,stderr,process.WaitForExitAsync(ct)).WaitAsync(ct);
            if(process.ExitCode!=0 || stderr.Result.Length!=0 || stdout.Result.Length==0)
                throw new InvalidDataException("reviewed "+role+" adapter failed");
            return stdout.Result;
        } finally {if(!process.HasExited) process.Kill(true);}
    }
}
