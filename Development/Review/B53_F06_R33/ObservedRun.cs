using System;
using System.IO;
using System.Security.Cryptography;
using System.Text.Json;

namespace B53.R33;

// The outer supervisor supplies actual exit evidence and the report stream
// locked since the reviewed observer published it. No packet field can supply
// these inputs. Completion is separate from permission to run the scoped work.
public sealed record ObservedRun(int ObserverExit, int ControllerExit, bool TimedOut,
    bool TreeEmpty, bool CleanupSucceeded, Stream LockedReport, string PublishedSha256)
{
    internal string Verify(string scope)
    {
        if (ObserverExit != 0 || ControllerExit != 0 || TimedOut || !TreeEmpty || !CleanupSucceeded)
            throw new UnauthorizedAccessException("supervision");
        LockedReport.Position = 0;
        if (LockedReport.Length < 2 || LockedReport.Length > 1048576)
            throw new InvalidDataException("report size");
        using var snapshot = new MemoryStream();
        LockedReport.CopyTo(snapshot);
        byte[] bytes = snapshot.ToArray();
        string hash = Convert.ToHexString(SHA256.HashData(bytes));
        if (!String.Equals(hash, PublishedSha256, StringComparison.OrdinalIgnoreCase))
            throw new UnauthorizedAccessException("report integrity");
        using var json = JsonDocument.Parse(bytes);
        var r = json.RootElement;
        if(scope==GrantIssuer.NativeScope) {
            var binding=r.GetProperty("r33_binding").Deserialize<ReportBinding>(Bootstrap.Json);
            if(binding?.Scope!=scope || !bytes.AsSpan().SequenceEqual(
                ReviewedRoles.NativeReport(binding,ControllerExit,ReviewedRoles.NativePayload(binding))))
                throw new UnauthorizedAccessException("native observer evidence");
            return hash;
        }
        if(scope!=GrantIssuer.Scope) throw new UnauthorizedAccessException("unknown report scope");
        // These fields are emitted only after the pinned R3.2 observer's
        // Assert-RunEvidence, stream rehashes and canonical-governance checks.
        if (r.GetProperty("status").GetString() != "SCOPED_CONTROLLER_AND_CHILD_VERIFIED_PENDING_OBSERVER_EXIT" ||
            r.GetProperty("controller_actual_exit").GetInt32() != ControllerExit ||
            r.GetProperty("git_calls_verified").GetInt32() != 40 ||
            r.GetProperty("python_calls_verified").GetInt32() != 4 ||
            r.GetProperty("full_integration").GetString() != "BLOCKED" ||
            r.GetProperty("release_gate").GetString() != "V1_NO_GO")
            throw new UnauthorizedAccessException("observer evidence");
        return hash;
    }
}
