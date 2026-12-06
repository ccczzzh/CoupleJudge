using System;
using System.Diagnostics;
using System.IO;
using System.IO.Pipes;
using System.Security.Cryptography;
using System.Threading;
using System.Threading.Tasks;
using Microsoft.Win32.SafeHandles;

namespace B53.R33;

// Source-only host entry. Handles, trust anchors, approved manifest, fixed
// protected ledger and deadline belong to the external low-privilege issuer.
// Each instance is for a single launch; the issuer owns and serializes both
// authenticated connections. No untrusted request selects files or processes.
public static class WindowsGrantSession
{
    public static async Task AuthorizeChild(Process observer, Process child, SafeFileHandle job,
        NamedPipeServerStream observerPipe, NamedPipeServerStream childPipe,
        byte[] ownerPublicKey, string owner, string issuerSid, string observerSid, string childSid,
        string approvedManifest, string ledger, Func<string> measureLockedManifest,
        Approval approval, byte[] signature, Func<Launch, CancellationToken, Task<ObservedRun>> supervise,
        CancellationToken deadline)
    {
        using var ownedJob = job; // host transfers its sole non-inheritable job handle
        using var lifetime = CancellationTokenSource.CreateLinkedTokenSource(deadline);
        lifetime.CancelAfter(TimeSpan.FromMinutes(30)); // retained R3.2 upper bound
        var token = lifetime.Token;
        NamedPipeServerStream active = observerPipe;
        var boundary = new WindowsLaunchBoundary(observer, child, job, () => active, measureLockedManifest);
        var issuer = new GrantIssuer(ownerPublicKey, owner, issuerSid, observerSid, childSid,
            approvedManifest, ledger, boundary, () => DateTimeOffset.UtcNow.ToUnixTimeSeconds());
        var channel = new GrantChannel(issuer);
        await observerPipe.WaitForConnectionAsync(token);
        // RunAsClient impersonates the security context of the last message read.
        var hello = new byte[1];
        await observerPipe.ReadExactlyAsync(hello.AsMemory(), token);
        if (hello[0] != 1) throw new InvalidDataException("observer hello");
        channel.ObserverConnected(approval, signature);
        Launch launched = boundary.HeldLaunch();
        active = childPipe;
        await childPipe.WaitForConnectionAsync(token);
        await childPipe.ReadExactlyAsync(hello.AsMemory(), token);
        if (hello[0] != 2) throw new InvalidDataException("child hello");
        await channel.ChildConnected(childPipe, token);
        var observed = await supervise(launched, token).WaitAsync(token);
        token.ThrowIfCancellationRequested();
        issuer.Complete(() => boundary.MeasureExit(observed));
    }

    public static async Task EnterObserver(NamedPipeClientStream pipe, Process heldIssuer,
        Peer trustedIssuer, CancellationToken deadline)
    {
        WindowsLaunchBoundary.CheckServer(pipe, heldIssuer, trustedIssuer);
        await pipe.WriteAsync(new byte[] { 1 }.AsMemory(), deadline);
        await pipe.FlushAsync(deadline);
    }

    // The controller must finish this handshake before entering scoped work.
    // Its deployment bootstrap retains the independently authenticated issuer.
    public static async Task RunController(NamedPipeClientStream pipe, Process heldIssuer,
        Peer trustedIssuer, Func<CancellationToken,Task> reviewedControllerBody, CancellationToken deadline)
    {
        WindowsLaunchBoundary.CheckServer(pipe, heldIssuer, trustedIssuer);
        await pipe.WriteAsync(new byte[] { 2 }.AsMemory(), deadline);
        await pipe.FlushAsync(deadline);
        var ticket = new byte[32];
        try
        {
            await pipe.ReadExactlyAsync(ticket.AsMemory(), deadline);
            await pipe.WriteAsync(ticket.AsMemory(), deadline);
            await pipe.FlushAsync(deadline);
            var ack = new byte[1];
            await pipe.ReadExactlyAsync(ack.AsMemory(), deadline);
            WindowsLaunchBoundary.CheckServer(pipe, heldIssuer, trustedIssuer);
            if (ack[0] != 1) throw new UnauthorizedAccessException("issuer denied");
        }
        finally { CryptographicOperations.ZeroMemory(ticket); }
        deadline.ThrowIfCancellationRequested();
        await reviewedControllerBody(deadline);
    }
}
