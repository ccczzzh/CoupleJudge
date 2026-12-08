using System;
using System.IO;
using System.Security.Cryptography;
using System.Text;

namespace B53.R33;

// Values for this interface come exclusively from the protected issuer host.
// A request supplies only the signed approval or capability, never an identity.
public record Peer(string Sid, int Pid, long Created);
public record Launch(Peer Observer, Peer Child, bool InExactJob, bool ObserverAlive);
public interface ILaunchBoundary
{
    string IssuerSid { get; }
    Peer ConnectedPeer();
    Launch HeldLaunch(); // retained observer, child and job handles from the launcher
    string MeasuredManifest(); // digest of locked sources and governance snapshot
}

public sealed record Approval(Guid Id, string Owner, string Scope, string Manifest,
                              long From, long Until)
{
    internal byte[] Payload()
    {
        using var buffer = new MemoryStream();
        using var writer = new BinaryWriter(buffer, Encoding.UTF8, true);
        writer.Write("BTWN/B53/F06/R33/approval/v1");
        writer.Write(Id.ToByteArray());
        writer.Write(Owner);
        writer.Write(Scope);
        writer.Write(Manifest);
        writer.Write(From);
        writer.Write(Until);
        writer.Flush();
        return buffer.ToArray();
    }
}

// One issuer per supervised launch. Its state directory belongs to the issuer,
// is provisioned externally and survives process restarts. Never reopen grants.
internal sealed class GrantIssuer
{
    private readonly object gate = new();
    private readonly byte[] ownerKey;
    private readonly string owner, issuerSid, observerSid, childSid, manifest, ledger;
    private readonly ILaunchBoundary boundary;
    private readonly Func<long> now;
    private Approval pending;
    private Approval redeemed;
    private Launch launch;
    private byte[] digest;
    private readonly Guid instance;
    private readonly ECDsa auditKey;
    public const string Scope = "B53/F06/R33/synthetic";
    public const string NativeScope = "B53/F06/R33/native-only";
    private readonly string approvedScope;

    public GrantIssuer(byte[] publicKey, string owner, string issuerSid, string observerSid,
        string childSid, string manifest, string protectedLedger, ILaunchBoundary boundary,
        Func<long> trustedClock, Guid instance=default, ECDsa auditKey=null,string approvedScope=Scope)
    {
        if (String.IsNullOrWhiteSpace(owner) || String.IsNullOrWhiteSpace(issuerSid) ||
            String.IsNullOrWhiteSpace(observerSid) || String.IsNullOrWhiteSpace(childSid) ||
            issuerSid == childSid || issuerSid == observerSid || observerSid == childSid ||
            manifest == null || manifest.Length != 64 || Convert.FromHexString(manifest).Length != 32 ||
            !Path.IsPathFullyQualified(protectedLedger) || !Directory.Exists(protectedLedger))
            throw new ArgumentException("Invalid issuer configuration");
        ownerKey = (byte[])publicKey.Clone();
        this.owner = owner;
        this.issuerSid = issuerSid;
        this.observerSid = observerSid;
        this.childSid = childSid;
        this.manifest = manifest;
        ledger = protectedLedger;
        this.boundary = boundary;
        now = trustedClock;
        this.instance=instance;
        this.auditKey=auditKey;
        if(approvedScope is not (Scope or NativeScope)) throw new ArgumentException("issuer scope");
        this.approvedScope=approvedScope;
    }

    private static void Require(bool ok, string code)
    {
        if (!ok) throw new UnauthorizedAccessException(code);
    }

    private Launch Verify(Approval approval, bool observer)
    {
        long time = now();
        Require(approval.Id != Guid.Empty && approval.Owner == owner && approval.Scope == approvedScope, "approval");
        Require(approval.From <= time && time < approval.Until, "time");
        Require(approval.Manifest == manifest && boundary.MeasuredManifest() == manifest, "manifest");
        Require(boundary.IssuerSid == issuerSid, "issuer");
        Launch actual = boundary.HeldLaunch();
        Require(actual.ObserverAlive && actual.InExactJob &&
            actual.Observer.Sid == observerSid && actual.Child.Sid == childSid &&
            actual.Observer.Pid > 0 && actual.Child.Pid > 0 && actual.Observer.Pid != actual.Child.Pid &&
            actual.Observer.Created > 0 && actual.Child.Created > 0, "launch");
        Require(boundary.ConnectedPeer() == (observer ? actual.Observer : actual.Child), "peer");
        return actual;
    }

    // An exclusive create reserves this approval across threads, issuers and
    // restarts. An incomplete marker after a crash conservatively burns the ID.
    private void Record(Approval approval, string phase, string reportHash = "")
    {
        string file = Path.Combine(ledger, approval.Id.ToString("N") + "." + phase);
        byte[] entry = Encoding.UTF8.GetBytes(String.Join("\n", approval.Scope, manifest, phase,
            approval.Id.ToString("N"), owner, issuerSid, observerSid, launch.Observer.Pid,
            launch.Observer.Created, childSid, launch.Child.Pid, launch.Child.Created, now(), reportHash, instance.ToString("N")));
        if (auditKey!=null) {
            WindowsGrantSession.Audit(ledger,Path.GetFileName(file),entry,auditKey);
            return;
        }
        using var output = new FileStream(file, FileMode.CreateNew, FileAccess.Write, FileShare.None,
                                          4096, FileOptions.WriteThrough);
        output.Write(entry);
        output.Flush(true);
    }

    public byte[] Issue(Approval approval, byte[] signature)
    {
        lock (gate)
        {
            using var key = ECDsa.Create();
            key.ImportSubjectPublicKeyInfo(ownerKey, out int read);
            Require(read == ownerKey.Length && key.VerifyData(approval.Payload(), signature,
                HashAlgorithmName.SHA256), "signature");
            Require(pending == null && redeemed == null, "pending");
            launch = Verify(approval, true);
            byte[] capability = RandomNumberGenerator.GetBytes(32);
            Record(approval, "issued");
            digest = SHA256.HashData(capability);
            pending = approval;
            return capability;
        }
    }

    internal void CheckChild()
    {
        lock (gate)
        {
            Require(pending != null, "no grant");
            Require(Verify(pending, false) == launch, "launch changed");
        }
    }

    public void Consume(byte[] capability)
    {
        lock (gate)
        {
            Require(pending != null, "no grant");
            Require(Verify(pending, false) == launch, "launch changed");
            Require(capability != null && capability.Length == 32 &&
                CryptographicOperations.FixedTimeEquals(digest, SHA256.HashData(capability)), "capability");
            Approval consumed = pending;
            pending = null;
            CryptographicOperations.ZeroMemory(digest);
            Record(consumed, "consumed"); // fault burns the grant before returning
            redeemed = consumed;
        }
    }

    // Invoked by the issuer's trusted outer supervisor after both retained
    // processes terminate. There is no completion operation on the peer channel.
    internal void Complete(Func<ObservedRun> observe)
    {
        lock (gate)
        {
            Require(redeemed != null, "no redemption");
            Approval approval = redeemed;
            redeemed = null;
            try {
                string hash = observe().Verify(approval.Scope);
                Record(approval, "verified", hash);
            } catch {
                Record(approval,"failed");
                throw;
            }
        }
    }
}
