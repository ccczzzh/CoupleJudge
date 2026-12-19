using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Security.Cryptography;
using System.Security.Principal;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;
using System.Text.RegularExpressions;

namespace B53.R33;

internal sealed record RootPolicy(string Owner,string OwnerSpki,string KeyId,int Epoch,string ManifestHash,string AuditKeyId,
    string Issuer,string Observer,string Controller,string ObserverAccount,string ControllerAccount,string BuilderSpki=null);
internal sealed record Release(string Candidate,string CandidateTree,string Governance,string GovernanceTree,
    string RegistryBlob,string RegistryVersion,int RegistryCount,string PolicyBinding,
    Dictionary<string,string> SourceHashes,Dictionary<string,string> Images, BuildProof Build=null,string Scope=null);
internal sealed record BuildProof(byte[] Statement,byte[] Signature);
internal sealed record BuildStatement(string Candidate,string Tree,string Sdk,string Runtime,string Target,
    string Recipe,string Toolchain,string Launcher,Dictionary<string,string> Images);
internal static class BuildVerification
{
    internal static void Verify(RootPolicy policy,Release release,Func<string,string> measure)
    {
        var proof=release.Build ?? throw new InvalidDataException("missing build proof");
        byte[] spki=Convert.FromBase64String(policy.BuilderSpki ?? throw new InvalidDataException("builder key missing"));
        if(spki.AsSpan().SequenceEqual(Convert.FromBase64String(policy.OwnerSpki))) throw new InvalidDataException("builder must be independent");
        using var signer=ECDsa.Create();
        signer.ImportSubjectPublicKeyInfo(spki,out int used);
        if(used!=spki.Length || signer.KeySize!=256 ||
            !signer.VerifyData(proof.Statement,proof.Signature,HashAlgorithmName.SHA256))
            throw new UnauthorizedAccessException("builder signature");
        var b=Bootstrap.Parse<BuildStatement>(proof.Statement);
        Bootstrap.Equal(b.Candidate,release.Candidate);
        Bootstrap.Equal(b.Tree,release.CandidateTree);
        Bootstrap.Equal(b.Sdk,"10.0.401");
        Bootstrap.Equal(b.Runtime,"10.0.12");
        Bootstrap.Equal(b.Target,"win-x64");
        Bootstrap.Equal(b.Recipe,release.SourceHashes["Development/Review/B53_F06_R33/Build-Roles.ps1"]);
        if(!Regex.IsMatch(b.Toolchain,@"\A[0-9A-F]{64}\z") || b.Images.Count!=3 || release.Images.Count!=3)
            throw new InvalidDataException("build inputs or role set");
        foreach(string name in new[]{"issuer.exe","observer.exe","controller.exe"}) {
            Bootstrap.Equal(b.Images[name],release.Images[name]);
            Bootstrap.Equal(measure(name),b.Images[name]);
        }
    }
}
internal sealed record SignedApproval(Approval Approval,string Signature);
internal static class Bootstrap
{
    // Offline pin for this reviewed candidate. Advancing policy is explicit.
    internal const string ApprovedGovernance="807d6df69375632bccd2276227f101aa5903aeff";
    internal static void VerifyScope(Release release,string requested)
    {
        Equal(release.Governance,ApprovedGovernance);
        if(requested!=release.Scope || requested is not (GrantIssuer.Scope or GrantIssuer.NativeScope))
            throw new UnauthorizedAccessException("release scope");
    }
    internal static readonly JsonSerializerOptions Json = new() { UnmappedMemberHandling=JsonUnmappedMemberHandling.Disallow };
    internal static T Parse<T>(byte[] raw) => JsonSerializer.Deserialize<T>(raw,Json) ?? throw new InvalidDataException("empty record");
    internal static string Hash(byte[] raw) => Convert.ToHexString(SHA256.HashData(raw));
    internal static void Equal(string actual,string expected)
    {
        if (actual!=expected || String.IsNullOrEmpty(actual)) throw new InvalidDataException("protected binding mismatch");
    }
    internal static byte[] VerifyRoot(RootPolicy policy,byte[] manifest,byte[] signature)
    {
        // The administrator-only policy pins exactly one active epoch, SPKI and
        // manifest. Rotation requires replacing that policy offline; no request,
        // fallback key, online enrollment or prior-epoch signature changes it.
        byte[] key=Convert.FromBase64String(policy.OwnerSpki);
        Equal(Hash(key),policy.KeyId);
        Equal(Hash(manifest),policy.ManifestHash);
        if(policy.Epoch<1 || String.IsNullOrWhiteSpace(policy.Owner)) throw new InvalidDataException("root policy");
        using var verifier=ECDsa.Create();
        verifier.ImportSubjectPublicKeyInfo(key,out int used);
        if(used!=key.Length || verifier.KeySize!=256 || !verifier.VerifyData(manifest,signature,HashAlgorithmName.SHA256))
            throw new UnauthorizedAccessException("manifest signature");
        return key;
    }
    internal static string PolicyDigest(RootPolicy p) => Hash(JsonSerializer.SerializeToUtf8Bytes(
        new {p.Owner,p.KeyId,p.Epoch,p.AuditKeyId,p.Issuer,p.Observer,p.Controller,p.ObserverAccount,p.ControllerAccount,p.BuilderSpki}));
    internal static (RootPolicy,Release,byte[],SignedApproval) Load(ProtectedStore store)
    {
        var p=Parse<RootPolicy>(store.Read("policy.json"));
        using var id=WindowsIdentity.GetCurrent();
        Equal(id.User.Value,p.Issuer);
        if(new WindowsPrincipal(id).IsInRole(WindowsBuiltInRole.Administrator) ||
            new[]{p.Issuer,p.Observer,p.Controller}.Distinct().Count()!=3) throw new UnauthorizedAccessException("role isolation");
        foreach(string sid in new[]{p.Issuer,p.Observer,p.Controller}) {
            var identity=new SecurityIdentifier(sid);
            if(identity.AccountDomainSid==null || !sid.StartsWith("S-1-5-21-",StringComparison.Ordinal))
                throw new UnauthorizedAccessException("dedicated account SID required");
            Equal(identity.Value,sid);
        }
        byte[] manifest=store.Read("manifest.json");
        byte[] key=VerifyRoot(p,manifest,store.Read("manifest.sig",256));
        var release=Parse<Release>(manifest);
        Equal(PolicyDigest(p),release.PolicyBinding);
        var approval=Parse<SignedApproval>(store.Read("approval.json"));
        VerifyApproval(p,release,key,approval,DateTimeOffset.UtcNow.ToUnixTimeSeconds());
        return (p,release,key,approval);
    }
    internal static void VerifyApproval(RootPolicy p,Release release,byte[] key,SignedApproval approval,long now)
    {
        Equal(approval.Approval.Manifest,p.ManifestHash);
        Equal(approval.Approval.Owner,p.Owner);
        // Authenticate scope and time again at issue/redemption.
        using var verifier=ECDsa.Create();
        verifier.ImportSubjectPublicKeyInfo(key,out _);
        if (!verifier.VerifyData(approval.Approval.Payload(),Convert.FromBase64String(approval.Signature),HashAlgorithmName.SHA256)
            || approval.Approval.Id==Guid.Empty ||
            now<approval.Approval.From || now>=approval.Approval.Until)
            throw new UnauthorizedAccessException("approval before launch");
        VerifyScope(release,approval.Approval.Scope);
    }
}

// Offline projection of ordinary loose Git objects exported at provisioning.
// Resolve commit -> binary tree entries -> regular blob, verifying every object
// header, length and object ID. No inherited Git config, hooks, refs or filters.
internal sealed class GitSnapshot
{
    private readonly Func<string,byte[]> read;
    internal GitSnapshot(Func<string,byte[]> readCompressed) { read=readCompressed; }
    internal static readonly string[] Implementation = {
        "GrantChannel.cs","GrantIssuer.cs","Manifest.cs","ObservedRun.cs","WindowsGrantSession.cs",
        "WindowsLaunchBoundary.cs","SyntheticTests.cs","Run-Synthetic.ps1","ProtectedStore.cs","Release.cs",
        "WindowsLauncher.cs","ReviewCases.cs","RoleMain.cs","ReviewedRoles.cs","Observe.ps1","Roles.csproj","global.json","Build-Roles.ps1"
    };
    internal static readonly string[] GovernanceFiles = {
        "PROJECT_CONTROL_CENTER.md","AGENTS.md","TODOLIST.md","docs/INDEX.md","docs/LESSONS_LEARNED.md","docs/BASELINE_REGISTRY.json",
        "docs/BTWN_V1_0_Daily_Handover_2026-12-05_EOD.md","docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md",
        "docs/standards/WINDOWS_DOCKER_DAILY_OPERATING_PROCEDURE.md","docs/standards/MULTI_ACCOUNT_AI_COLLABORATION_POLICY.md",
        "docs/product/BTWN_PROGRAM_SCOPE_POLICY.md","docs/product/BTWN_V1_0_RELEASE_SCOPE.md",
        "docs/security-privacy/SECURE_DEVELOPMENT_AND_PRIVACY_PRIORITY_POLICY.md","docs/technical/STEP09_API_SECURITY.md"
    };
    private byte[] Object(string id,string kind)
    {
        if(!Regex.IsMatch(id,@"\A[0-9a-f]{40}\z")) throw new InvalidDataException("Git ID");
        using var input=new MemoryStream(read(id));
        using var z=new ZLibStream(input,CompressionMode.Decompress);
        using var output=new MemoryStream();
        byte[] buffer=new byte[8192];
        int n;
        while((n=z.Read(buffer))>0) {
            if(output.Length+n>32*1024*1024) throw new InvalidDataException("Git object too large");
            output.Write(buffer,0,n);
        }
        byte[] raw=output.ToArray();
        Bootstrap.Equal(Convert.ToHexString(SHA1.HashData(raw)).ToLowerInvariant(),id);
        int end=Array.IndexOf(raw,(byte)0);
        if(end<0) throw new InvalidDataException("Git header");
        Bootstrap.Equal(Encoding.ASCII.GetString(raw,0,end),kind+" "+(raw.Length-end-1).ToString(System.Globalization.CultureInfo.InvariantCulture));
        return raw[(end+1)..];
    }
    internal string Tree(string commit)
    {
        var match=Regex.Match(Encoding.UTF8.GetString(Object(commit,"commit")),@"\Atree ([0-9a-f]{40})\n");
        if(!match.Success) throw new InvalidDataException("commit tree");
        return match.Groups[1].Value;
    }
    internal string Resolve(string tree,string path)
    {
        string[] parts=path.Split('/');
        for(int depth=0;depth<parts.Length;depth++)
        {
            byte[] data=Object(tree,"tree");
            string found=null;
            for(int i=0;i<data.Length;)
            {
                int sp=Array.IndexOf(data,(byte)32,i), nul=Array.IndexOf(data,(byte)0,i);
                if(sp<=i || nul<=sp || nul+21>data.Length) throw new InvalidDataException("Git tree entry");
                string name=Encoding.UTF8.GetString(data,sp+1,nul-sp-1);
                if(name==parts[depth]) {
                    if(found!=null) throw new InvalidDataException("duplicate tree name");
                    string mode=Encoding.ASCII.GetString(data,i,sp-i);
                    if(depth==parts.Length-1 ? mode!="100644" && mode!="100755" : mode!="40000")
                        throw new InvalidDataException("Git entry type");
                    found=Convert.ToHexString(data.AsSpan(nul+1,20)).ToLowerInvariant();
                }
                i=nul+21;
            }
            tree=found ?? throw new InvalidDataException("missing Git path");
        }
        return tree;
    }
    internal void Verify(Release r)
    {
        Bootstrap.Equal(Tree(r.Candidate),r.CandidateTree);
        Bootstrap.Equal(Tree(r.Governance),r.GovernanceTree);
        const string folder="Development/Review/B53_F06_R33/";
        var expected=Implementation.Select(name=>folder+name).Concat(GovernanceFiles).ToArray();
        if(r.SourceHashes.Count!=expected.Length) throw new InvalidDataException("source set");
        foreach(string path in expected) {
            string tree=path.StartsWith(folder,StringComparison.Ordinal)?r.CandidateTree:r.GovernanceTree;
            string blob=Resolve(tree,path);
            byte[] bytes=Object(blob,"blob");
            Bootstrap.Equal(Bootstrap.Hash(bytes),r.SourceHashes[path]);
            if(path=="docs/BASELINE_REGISTRY.json") {
                Bootstrap.Equal(blob,r.RegistryBlob);
                using var json=JsonDocument.Parse(bytes);
                Bootstrap.Equal(json.RootElement.GetProperty("version").GetString(),r.RegistryVersion);
                var records=json.RootElement.GetProperty("records");
                if(records.ValueKind!=JsonValueKind.Object || records.EnumerateObject().Count()!=r.RegistryCount) throw new InvalidDataException("registry count");
            }
        }
    }

    internal void VerifyArchivedSources()
    {
        const string directory="Development/Review/B53_INTEGRATION_RESUME_R3_2_20261205/CJ_B53_INTEGRATION_RESUME_R3_2";
        string tree=Tree("736bf0e596d92483593cd79ee99f501eb634c319");
        string controller=Resolve(tree,directory+".ps1"), observer=Resolve(tree,directory+"_OBSERVER.ps1");
        Bootstrap.Equal(Bootstrap.Hash(Object(controller,"blob")),"2A7616682A0EC1BD22E1E8588B2CBB7AB17E44C83C17A4F9A04B040998BDCD9F");
        Bootstrap.Equal(Bootstrap.Hash(Object(observer,"blob")),"0D038ED4D891BA74EBBFE339E4064E505A0FAE2054B2A857F0A04E08B878CA36");
    }
}
