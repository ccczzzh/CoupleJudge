using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Threading.Tasks;

namespace B53.R33;

internal sealed class FixtureBoundary : ILaunchBoundary
{
    public Peer Observer = new("observer", 71, 100);
    public Peer Child = new("child", 72, 101);
    public Peer Peer;
    public bool Job = true, Alive = true;
    public string IssuerSid { get; set; } = "issuer";
    public string ManifestHash;
    public Launch HeldLaunch() => new(Observer, Child, Job, Alive);
    public Peer ConnectedPeer() => Peer;
    public string MeasuredManifest() => ManifestHash;
}

public sealed class SyntheticTests : IDisposable
{
    private readonly ECDsa key = ECDsa.Create(ECCurve.NamedCurves.nistP256);
    private readonly FixtureBoundary b = new();
    private readonly string dir;
    private readonly Approval a;
    private long time = 150;
    private readonly GrantIssuer issuer;
    private readonly byte[] sig;
    private static string Measure(string changed = "", string version = "1.95", int count = 713)
    {
        return Manifest.Digest("52dbf83421ed1de4021e38ce3dceb5d05bcada81",
            "acb6b2ad8f5a7e1c9d5b81c7b9559b3005219828", version, count,
            path => new MemoryStream(Encoding.UTF8.GetBytes(path == changed ? "changed" : path)));
    }
    private GrantIssuer NewIssuer() => new(key.ExportSubjectPublicKeyInfo(), "owner", "issuer",
        "observer", "child", a.Manifest, dir, b, () => time);
    private SyntheticTests(string parent)
    {
        dir = Directory.CreateDirectory(Path.Combine(parent, Guid.NewGuid().ToString("N"))).FullName;
        b.ManifestHash = Measure();
        b.Peer = b.Observer;
        a = new Approval(Guid.NewGuid(), "owner", GrantIssuer.Scope, b.ManifestHash, 100, 200);
        issuer = NewIssuer();
        sig = Sign(a);
    }
    private byte[] Sign(Approval value) => key.SignData(value.Payload(), HashAlgorithmName.SHA256);
    private byte[] Issue() => issuer.Issue(a, sig);
    private byte[] Ready()
    {
        byte[] cap = Issue();
        b.Peer = b.Child;
        return cap;
    }
    private static void Deny(Action action, string code)
    {
        try { action(); }
        catch (UnauthorizedAccessException ex) when (ex.Message == code) { return; }
        throw new Exception("expected denial " + code);
    }
    private static void IoFault(Action action)
    {
        try { action(); }
        catch (IOException) { return; }
        throw new Exception("expected exclusive-create fault");
    }
    private static void Check(bool ok) { if (!ok) throw new Exception("assertion failed"); }

    // Models the reviewed R3.2 observer's provisional output and the independent
    // outer exit observation. Runs without launching any process.
    private static ObservedRun Outcome()
    {
        byte[] bytes = Encoding.UTF8.GetBytes("""
            {"status":"SCOPED_CONTROLLER_AND_CHILD_VERIFIED_PENDING_OBSERVER_EXIT",
             "controller_actual_exit":0,"git_calls_verified":40,"python_calls_verified":4,
             "full_integration":"BLOCKED","release_gate":"V1_NO_GO"}
            """);
        return new ObservedRun(0,0,false,true,true,new MemoryStream(bytes),Convert.ToHexString(SHA256.HashData(bytes)));
    }

    private sealed class EchoPipe : MemoryStream
    {
        public override System.Threading.Tasks.ValueTask WriteAsync(ReadOnlyMemory<byte> data,
            CancellationToken token = default)
        {
            token.ThrowIfCancellationRequested();
            Write(data.Span);
            Position = 0;
            return System.Threading.Tasks.ValueTask.CompletedTask;
        }
    }

    private void Cases(int i)
    {
        switch (i)
        {
            case 1:
            {
                var channel = new GrantChannel(issuer);
                channel.ObserverConnected(a,sig);
                b.Peer = b.Child;
                using var pipe = new EchoPipe();
                channel.ChildConnected(pipe,CancellationToken.None).GetAwaiter().GetResult();
                Check(pipe.Length==33 && pipe.ToArray()[32]==1);
                issuer.Complete(Outcome);
                string audit = File.ReadAllText(Path.Combine(dir, a.Id.ToString("N") + ".consumed"));
                Check(audit.Contains(a.Manifest) && audit.Contains("consumed") &&
                    !audit.Contains(Convert.ToHexString(pipe.ToArray()[..32])) && Directory.GetFiles(dir).Length == 3);
                Deny(() => issuer.Complete(Outcome), "no redemption");
                break;
            }
            case 2:
                using (var foreign = ECDsa.Create(ECCurve.NamedCurves.nistP256))
                    Deny(() => issuer.Issue(a, foreign.SignData(a.Payload(), HashAlgorithmName.SHA256)), "signature");
                break;
            case 3:
                Deny(() => issuer.Issue(a with { Until = 900 }, sig), "signature");
                break;
            case 4:
                foreach (var wrong in new[]{a with {Owner="other"}, a with {Scope="native"}, a with {Id=Guid.Empty}})
                    Deny(() => issuer.Issue(wrong, Sign(wrong)), "approval");
                break;
            case 5:
                time = 99;
                Deny(() => Issue(), "time");
                time = 100;
                byte[] expired = Ready();
                time = 200;
                Deny(() => issuer.Consume(expired), "time");
                break;
            case 6:
                foreach (string path in new[]{"controller","observer","issuer","docs/LESSONS_LEARNED.md"})
                {
                    b.ManifestHash = Measure(path);
                    Deny(() => Issue(), "manifest");
                }
                break;
            case 7:
                foreach (string hash in new[]{Measure(version:"1.94"), Measure(count:707),
                    Measure("docs/BASELINE_REGISTRY.json")})
                {
                    b.ManifestHash = hash;
                    Deny(() => Issue(), "manifest");
                }
                break;
            case 8:
                b.IssuerSid = "child";
                Deny(() => Issue(), "issuer");
                break;
            case 9:
                b.Peer = b.Child;
                Deny(() => Issue(), "peer");
                break;
            case 10:
                byte[] leaked = Ready();
                b.Peer = b.Child with { Pid=73 };
                Deny(() => issuer.Consume(leaked), "peer");
                b.Peer = b.Child with { Sid="foreign" };
                Deny(() => issuer.Consume(leaked), "peer");
                break;
            case 11:
                byte[] reused = Ready();
                b.Peer = b.Child = b.Child with { Created=103 };
                Deny(() => issuer.Consume(reused), "launch changed");
                break;
            case 12:
                byte[] detached = Ready();
                b.Job = false;
                Deny(() => issuer.Consume(detached), "launch");
                break;
            case 13:
                byte[] orphan = Ready();
                b.Alive = false;
                Deny(() => issuer.Consume(orphan), "launch");
                var completed = Outcome();
                foreach (var failed in new[]{completed with {TimedOut=true},completed with {TreeEmpty=false},
                    completed with {CleanupSucceeded=false},completed with {ObserverExit=1},completed with {ControllerExit=1}})
                    Deny(() => failed.Verify(),"supervision");
                break;
            case 14:
                byte[] altered = Ready();
                altered[0] ^= 1;
                Deny(() => issuer.Consume(altered), "capability");
                break;
            case 15:
                byte[] replay = Ready();
                issuer.Consume(replay);
                Deny(() => issuer.Consume(replay), "no grant");
                break;
            case 16:
                Issue();
                var restarted = NewIssuer();
                IoFault(() => restarted.Issue(a, sig));
                break;
            case 17:
                byte[] contested = Ready();
                int wins=0, rejected=0;
                Parallel.For(0, 16, _ => {
                    try { issuer.Consume(contested); Interlocked.Increment(ref wins); }
                    catch (UnauthorizedAccessException ex) when (ex.Message=="no grant")
                    { Interlocked.Increment(ref rejected); }
                });
                Check(wins==1 && rejected==15);
                break;
            case 18:
                byte[] interrupted = Ready();
                File.WriteAllText(Path.Combine(dir,a.Id.ToString("N")+".consumed"), "fault fixture");
                IoFault(() => issuer.Consume(interrupted));
                Deny(() => issuer.Consume(interrupted), "no grant");
                Deny(() => issuer.Complete(Outcome), "no redemption");
                Deny(() => (Outcome() with {PublishedSha256=new string('0',64)}).Verify(),"report integrity");
                using(var auditFailure=new SyntheticTests(dir)) {
                    auditFailure.issuer.Consume(auditFailure.Ready());
                    Deny(()=>auditFailure.issuer.Complete(()=>Outcome() with {ObserverExit=1}),"supervision");
                    Check(File.Exists(Path.Combine(auditFailure.dir,auditFailure.a.Id.ToString("N")+".failed")));
                    Deny(()=>auditFailure.issuer.Complete(Outcome),"no redemption");
                }
                break;
            default: throw new ArgumentOutOfRangeException();
        }
    }
    public void Dispose() => key.Dispose();
    // Independent worker processes receive only the public synthetic approval.
    public static void PrepareContenders(string evidence)
    {
        using var signer=ECDsa.Create(ECCurve.NamedCurves.nistP256);
        var approval=new Approval(Guid.NewGuid(),"owner",GrantIssuer.Scope,Measure(),100,200);
        var bytes=System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(new Contention(
            signer.ExportSubjectPublicKeyInfo(),approval,signer.SignData(approval.Payload(),HashAlgorithmName.SHA256)));
        using var file=new FileStream(Path.Combine(evidence,"contention.json"),FileMode.CreateNew);
        file.Write(bytes);
    }
    private sealed record Contention(byte[] PublicKey,Approval Approval,byte[] Signature);
    public static int Contend(string evidence)
    {
        var data=Bootstrap.Parse<Contention>(File.ReadAllBytes(Path.Combine(evidence,"contention.json")));
        var boundary=new FixtureBoundary { ManifestHash=Measure() };
        boundary.Peer=boundary.Observer;
        var issuer=new GrantIssuer(data.PublicKey,"owner","issuer","observer","child",boundary.ManifestHash,
            evidence,boundary,()=>150);
        try {
            byte[] ticket=issuer.Issue(data.Approval,data.Signature);
            boundary.Peer=boundary.Child;
            issuer.Consume(ticket);
            return 0;
        } catch(IOException ex) when ((ex.HResult & 65535) is 80 or 183) {return 17;}
    }
    public static void Run(int index, string output)
    {
        using var test = new SyntheticTests(output);
        test.Cases(index);
    }
}
