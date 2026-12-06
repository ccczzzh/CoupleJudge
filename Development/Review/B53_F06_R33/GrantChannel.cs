using System;
using System.IO;
using System.Security.Cryptography;
using System.Threading;
using System.Threading.Tasks;

namespace B53.R33;

// Serialized by the protected host. The owner approval and its signature come
// from the external approval store. Only the capability handshake crosses IPC.
// The connection used by ILaunchBoundary.ConnectedPeer must be this same pipe.
internal sealed class GrantChannel
{
    private readonly GrantIssuer issuer;
    private byte[] ticket;

    internal GrantChannel(GrantIssuer issuer) { this.issuer = issuer; }

    internal void ObserverConnected(Approval externalApproval, byte[] signature)
    {
        ticket = issuer.Issue(externalApproval, signature);
    }

    internal async Task ChildConnected(Stream pipe, CancellationToken supervisorDeadline)
    {
        byte[] grant = Interlocked.Exchange(ref ticket, null);
        if (grant == null) throw new UnauthorizedAccessException("no ticket");
        byte[] response = new byte[32];
        try
        {
            issuer.CheckChild();
            await pipe.WriteAsync(grant.AsMemory(), supervisorDeadline);
            await pipe.FlushAsync(supervisorDeadline);
            await pipe.ReadExactlyAsync(response.AsMemory(), supervisorDeadline);
            supervisorDeadline.ThrowIfCancellationRequested();
            issuer.Consume(response);
            await pipe.WriteAsync(new byte[] { 1 }.AsMemory(), supervisorDeadline);
            await pipe.FlushAsync(supervisorDeadline);
        }
        finally
        {
            CryptographicOperations.ZeroMemory(response);
            CryptographicOperations.ZeroMemory(grant);
        }
    }
}

