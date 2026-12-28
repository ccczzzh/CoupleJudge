using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Security.AccessControl;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace B53.R33;

public static class ReviewCases
{
    public static void VerifyBuiltRoles(string dir,string expectedHead)
    {
        byte[] raw=File.ReadAllBytes(Path.Combine(dir,"statement.json"));
        var b=Bootstrap.Parse<BuildStatement>(raw);
        Bootstrap.Equal(b.Candidate,expectedHead);
        Bootstrap.Equal(b.Launcher,Bootstrap.Hash(File.ReadAllBytes(Path.Combine(dir,"Start-VerifiedIssuer.ps1"))));
        using var builder=ECDsa.Create(ECCurve.NamedCurves.nistP256);
        using var other=ECDsa.Create(ECCurve.NamedCurves.nistP256);
        var p=new RootPolicy("fixture",Convert.ToBase64String(other.ExportSubjectPublicKeyInfo()),"key",1,"manifest","audit","i","o","c","oa","ca",
            Convert.ToBase64String(builder.ExportSubjectPublicKeyInfo()));
        var proof=new BuildProof(raw,builder.SignData(raw,HashAlgorithmName.SHA256));
        var r=new Release(expectedHead,b.Tree,"g","t","r","v",1,"p",new() {
            ["Development/Review/B53_F06_R33/Build-Roles.ps1"]=b.Recipe},b.Images,proof);
        string ImagePath(string name)=>Path.Combine(dir,Path.GetFileNameWithoutExtension(name),name);
        string Measure(string name)=>Bootstrap.Hash(File.ReadAllBytes(ImagePath(name)));
        BuildVerification.Verify(p,r,Measure);
        foreach(string name in b.Images.Keys) {
            byte[] changed=File.ReadAllBytes(ImagePath(name));
            changed[^1]^=1;
            Reject(()=>BuildVerification.Verify(p,r,n=>n==name?Bootstrap.Hash(changed):Measure(n)),typeof(InvalidDataException));
        }
        Reject(()=>BuildVerification.Verify(p,r with {Candidate=b.Tree},Measure),typeof(InvalidDataException));
        Reject(()=>BuildVerification.Verify(p,r with {Build=null},Measure),typeof(InvalidDataException));
        Reject(()=>BuildVerification.Verify(p,r with {Build=proof with {Signature=other.SignData(raw,HashAlgorithmName.SHA256)}},Measure),typeof(UnauthorizedAccessException));
    }
    private static void Reject(Action test,Type error)
    {
        try { test(); } catch(Exception ex) when(ex.GetType()==error) {return;}
        throw new Exception("expected rejection: "+error.Name);
    }
    private sealed class Objects
    {
        internal readonly Dictionary<string,byte[]> Data=new();
        internal string Add(string type,byte[] data)
        {
            byte[] raw=Encoding.ASCII.GetBytes(type+" "+data.Length+"\0").Concat(data).ToArray();
            string id=Convert.ToHexString(SHA1.HashData(raw)).ToLowerInvariant();
            using var output=new MemoryStream();
            using(var z=new ZLibStream(output,CompressionLevel.Fastest,true)) z.Write(raw);
            Data[id]=output.ToArray();
            return id;
        }
        internal string Tree(Dictionary<string,byte[]> files)
        {
            using var tree=new MemoryStream();
            foreach(var group in files.GroupBy(pair=>pair.Key.Split('/')[0]).OrderBy(group=>group.Key,StringComparer.Ordinal)) {
                string name=group.Key,mode,id;
                if(group.First().Key==name) {
                    byte[] data=group.Single().Value;
                    mode="100644"; id=Add("blob",data);
                } else {
                    mode="40000"; id=Tree(group.ToDictionary(p=>p.Key[(name.Length+1)..],p=>p.Value));
                }
                tree.Write(Encoding.UTF8.GetBytes(mode+" "+name+"\0"));
                tree.Write(Convert.FromHexString(id));
            }
            return Add("tree",tree.ToArray());
        }
        internal Release Build(string registry = "{\"version\":\"1.95\",\"records\":{\"first\":{},\"second\":{}}}")
        {
            var files=GitSnapshot.GovernanceFiles.Concat(GitSnapshot.Implementation.Select(n=>"Development/Review/B53_F06_R33/"+n))
                .ToDictionary(n=>n,n=>Encoding.UTF8.GetBytes(n));
            files["docs/BASELINE_REGISTRY.json"]=Encoding.UTF8.GetBytes(registry);
            var hashes=files.ToDictionary(p=>p.Key,p=>Bootstrap.Hash(p.Value));
            var technical=files.Where(p=>p.Key.StartsWith("Development/",StringComparison.Ordinal)).ToDictionary();
            var governance=files.Where(p=>!technical.ContainsKey(p.Key)).ToDictionary();
            technical["AGENTS.md"]="obsolete policy"u8.ToArray();
            string implementation="Development/Review/B53_F06_R33/Release.cs";
            governance[implementation]="unapproved technical source"u8.ToArray();
            string tree=Tree(technical),govTree=Tree(governance);
            string Commit(string id)=>Add("commit",Encoding.ASCII.GetBytes("tree "+id+"\n\nfixture\n"));
            string blob=Add("blob",files["docs/BASELINE_REGISTRY.json"]);
            return new(Commit(tree),tree,Commit(govTree),govTree,blob,"1.95",2,"fixture",hashes,new());
        }
    }
    public static void Run(int number)
    {
        switch(number)
        {
        case 19: {
            using var owner=ECDsa.Create(ECCurve.NamedCurves.nistP256);
            using var other=ECDsa.Create(ECCurve.NamedCurves.nistP256);
            byte[] manifest="fixture"u8.ToArray(),pub=owner.ExportSubjectPublicKeyInfo();
            var p=new RootPolicy("owner",Convert.ToBase64String(pub),Bootstrap.Hash(pub),1,Bootstrap.Hash(manifest),"audit","I","O","C","obs","ctl");
            byte[] sig=owner.SignData(manifest,HashAlgorithmName.SHA256);
            Bootstrap.VerifyRoot(p,manifest,sig);
            Reject(()=>Bootstrap.VerifyRoot(p,manifest,other.SignData(manifest,HashAlgorithmName.SHA256)),typeof(UnauthorizedAccessException));
            Reject(()=>Bootstrap.VerifyRoot(p with {OwnerSpki=Convert.ToBase64String(other.ExportSubjectPublicKeyInfo())},manifest,
                other.SignData(manifest,HashAlgorithmName.SHA256)),typeof(InvalidDataException));
            Reject(()=>Bootstrap.VerifyRoot(p,"stale"u8.ToArray(),sig),typeof(InvalidDataException));
            Reject(()=>Bootstrap.Equal(Bootstrap.PolicyDigest(p),Bootstrap.PolicyDigest(p with {Epoch=2})),typeof(InvalidDataException));
            var package=new[]{"policy.json","manifest.json","manifest.sig","approval.json","objects","ledger","audit-fault","issuer.exe","observer.exe","controller.exe"};
            ProtectedStore.CheckPackageNames(package);
            Reject(()=>ProtectedStore.CheckPackageNames(package.Append("issuer.dll")),typeof(InvalidDataException));
            break;
        }
        case 20: {
            var objects=new Objects(); var r=objects.Build(); var git=new GitSnapshot(id=>objects.Data[id]); git.Verify(r);
            foreach(string invalidRegistry in new[]{
                "{\"version\":\"1.95\",\"records\":[1,2]}",
                "{\"version\":\"1.95\",\"records\":null}"}) {
                var invalidObjects=new Objects();
                var invalidRelease=invalidObjects.Build(invalidRegistry);
                var invalidGit=new GitSnapshot(id=>invalidObjects.Data[id]);
                Reject(()=>invalidGit.Verify(invalidRelease),typeof(InvalidDataException));
            }
            foreach(var changed in new[]{r with {CandidateTree=r.RegistryBlob},r with {GovernanceTree=r.RegistryBlob},
                r with {RegistryBlob=r.Candidate},r with {RegistryCount=3},r with {RegistryVersion="old"}})
                Reject(()=>git.Verify(changed),typeof(InvalidDataException));
            foreach(string f in GitSnapshot.Implementation) {
                var h=new Dictionary<string,string>(r.SourceHashes); h["Development/Review/B53_F06_R33/"+f]="wrong";
                Reject(()=>git.Verify(r with {SourceHashes=h}),typeof(InvalidDataException));
            }
            foreach(string path in GitSnapshot.GovernanceFiles) {
                var changed=new Dictionary<string,string>(r.SourceHashes){[path]="wrong"};
                Reject(()=>git.Verify(r with {SourceHashes=changed}),typeof(InvalidDataException));
            }
            var missing=new Dictionary<string,string>(r.SourceHashes);
            missing.Remove("AGENTS.md");
            Reject(()=>git.Verify(r with {SourceHashes=missing}),typeof(InvalidDataException));
            objects.Data[r.RegistryBlob]=objects.Data[r.Candidate];
            Reject(()=>git.Verify(r),typeof(InvalidDataException)); break;
        }
        case 21:
            WindowsLaunchBoundary.ValidateContainment(true,true,0x2000);
            Reject(()=>WindowsLaunchBoundary.ValidateContainment(false,true,0x2000),typeof(UnauthorizedAccessException));
            Reject(()=>WindowsLaunchBoundary.ValidateContainment(true,false,0x2000),typeof(UnauthorizedAccessException));
            Reject(()=>WindowsLaunchBoundary.ValidateContainment(true,true,0x2800),typeof(UnauthorizedAccessException));
            Reject(()=>WindowsLaunchBoundary.ValidateContainment(true,true,0),typeof(UnauthorizedAccessException));break;
        case 22: {
            // Pure descriptor bytes; no filesystem ACL read or modification.
            var allowed=new RawSecurityDescriptor("O:SYG:SYD:P(A;;FA;;;SY)(A;;FR;;;BU)");
            ProtectedStore.CheckAcl(allowed,null,false);
            foreach(var s in new[]{"O:BUG:SYD:P(A;;FA;;;SY)","O:SYG:SYD:P(A;;FW;;;BU)",
                "O:SYG:SYD:P(A;OIIO;FA;;;BU)","O:SYG:SYD:P(A;;DC;;;BU)"})
                Reject(()=>ProtectedStore.CheckAcl(new RawSecurityDescriptor(s),"S-1-5-21-1-2-3-1234",false),
                    typeof(UnauthorizedAccessException));
            break;
        }
        case 23: {
            var b=new ReportBinding(Guid.NewGuid(),"manifest",Guid.NewGuid(),new Peer("observer",1,10),new Peer("child",2,20),GrantIssuer.Scope);
            string evidence=Bootstrap.Hash("observed"u8.ToArray());
            byte[] bytes=JsonSerializer.SerializeToUtf8Bytes(new {r33_binding=b,r33_evidence_sha256=evidence}); var frame=new PublishedReport(b,bytes,Bootstrap.Hash(bytes));
            WindowsGrantSession.AuthenticateReport(b,b.Observer,frame,evidence);
            Reject(()=>WindowsGrantSession.AuthenticateReport(b,b.Observer,frame,Bootstrap.Hash("other"u8.ToArray())),typeof(InvalidDataException));
            foreach(var wrong in new[]{b with {Approval=Guid.NewGuid()},b with {Instance=Guid.NewGuid()},
                b with {Manifest="other"},b with {Scope=GrantIssuer.NativeScope},b with {Observer=b.Observer with {Created=11}},b with {Controller=b.Controller with {Pid=3}}})
                Reject(()=>WindowsGrantSession.AuthenticateReport(b,b.Observer,frame with {Binding=wrong},evidence),typeof(UnauthorizedAccessException));
            Reject(()=>WindowsGrantSession.AuthenticateReport(b,b.Controller,frame,evidence),typeof(UnauthorizedAccessException));
            byte[] stale=JsonSerializer.SerializeToUtf8Bytes(new {r33_binding=b with {Instance=Guid.NewGuid()}});
            Reject(()=>WindowsGrantSession.AuthenticateReport(b,b.Observer,new PublishedReport(b,stale,Bootstrap.Hash(stale)),evidence),typeof(UnauthorizedAccessException));
            Reject(()=>WindowsGrantSession.AuthenticateReport(b,b.Observer,frame with {Bytes="altered"u8.ToArray()},evidence),typeof(InvalidDataException));
            break;
        }
        case 24: {
            using var signer=ECDsa.Create(ECCurve.NamedCurves.nistP256);
            var data="audit"u8.ToArray();
            var seal=new WindowsGrantSession.Seal(data,signer.SignData(data,HashAlgorithmName.SHA256));
            WindowsGrantSession.VerifySeal(seal,signer);
            Reject(()=>WindowsGrantSession.VerifySeal(seal with {Content="changed"u8.ToArray()},signer),typeof(InvalidDataException));
            break;
        }
        default: throw new ArgumentOutOfRangeException();
        }
    }
}
