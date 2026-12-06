using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using System.Text;

namespace B53.R33;

// The owner signs the resulting digest in Approval. The issuer independently
// constructs it from locked file streams and a verified governing Git tree.
public static class Manifest
{
    private static readonly string[] Paths = {
        "controller", "observer", "issuer", "AGENTS.md", "TODOLIST.md",
        "docs/BTWN_V1_0_Daily_Handover_2026-12-05_EOD.md", "docs/INDEX.md",
        "docs/BASELINE_REGISTRY.json", "docs/LESSONS_LEARNED.md",
        "docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md",
        "docs/standards/WINDOWS_DOCKER_DAILY_OPERATING_PROCEDURE.md",
        "docs/standards/MULTI_ACCOUNT_AI_COLLABORATION_POLICY.md",
        "docs/product/BTWN_PROGRAM_SCOPE_POLICY.md", "docs/product/BTWN_V1_0_RELEASE_SCOPE.md",
        "docs/security-privacy/SECURE_DEVELOPMENT_AND_PRIVACY_PRIORITY_POLICY.md",
        "docs/technical/STEP09_API_SECURITY.md"
    };
    public static string Digest(string governingCommit, string registryBlob, string registryVersion,
                                int registryCount, Func<string,Stream> lockedInput)
    {
        using var bytes = new MemoryStream();
        using var writer = new BinaryWriter(bytes, Encoding.UTF8, true);
        writer.Write("BTWN/R33/manifest/v1");
        writer.Write(Convert.FromHexString(governingCommit.Length == 40 ? governingCommit : throw new FormatException()));
        writer.Write(Convert.FromHexString(registryBlob.Length == 40 ? registryBlob : throw new FormatException()));
        writer.Write(registryVersion);
        writer.Write(registryCount);
        foreach (string path in Paths)
        {
            var stream = lockedInput(path);
            stream.Position = 0;
            writer.Write(path);
            writer.Write(SHA256.HashData(stream));
        }
        writer.Flush();
        return Convert.ToHexString(SHA256.HashData(bytes.ToArray()));
    }
}

