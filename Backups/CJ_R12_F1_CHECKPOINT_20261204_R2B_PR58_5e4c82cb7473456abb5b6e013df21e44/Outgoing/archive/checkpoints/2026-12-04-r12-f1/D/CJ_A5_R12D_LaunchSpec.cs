using System;
using System.Diagnostics;
using System.IO;
using System.Text.RegularExpressions;
using System.Security.Cryptography;

namespace CoupleJudge.A5.R12D
{
    // Trusted future harness supplies the isolated root and reviewed executable digest, never a history path.
    // Lexical checks are advisory. Boundary must pin actual image and directory identities BEFORE any access.
    internal sealed class LaunchSpec
    {
        private readonly string root;
        internal string ExpectedSha256 { get; }
        internal LaunchSpec(string syntheticRoot, string expectedSha256)
        {
            if (syntheticRoot == null || !Path.IsPathFullyQualified(syntheticRoot) || expectedSha256 == null ||
                !Regex.IsMatch(expectedSha256, @"\A[0-9a-f]{64}\z")) throw new ArgumentException("INVALID_SPEC");
            root = Path.TrimEndingDirectorySeparator(Path.GetFullPath(syntheticRoot));
            if (OperatingSystem.IsWindows() && (!Regex.IsMatch(root, @"\A[A-EG-Z]:\\", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant))) throw new ArgumentException("LOCAL_NON_F_ROOT_REQUIRED");
            if (!Regex.IsMatch(Path.GetFileName(root), @"\ACJ_R12D_SYNTHETIC_[0-9a-f]{32}\z")) throw new ArgumentException("INVALID_SYNTHETIC_ROOT");
            ExpectedSha256 = expectedSha256;
        }
        // Only a trusted already-pinned image stream; byte identity alone is not loaded-image identity.
        internal bool CheckPinnedImage(Stream image)
        {
            if (image == null || !image.CanRead || !image.CanSeek || image.Position != 0) return false;
            long length = image.Length;
            if (length < 1 || length > 128L * 1024 * 1024) return false;
            using var sha = IncrementalHash.CreateHash(HashAlgorithmName.SHA256);
            var buffer = new byte[8192]; long left = length;
            while (left > 0)
            {
                int n = image.Read(buffer, 0, (int)Math.Min(buffer.Length, left));
                if (n <= 0 || n > Math.Min(buffer.Length, left)) return false;
                sha.AppendData(buffer, 0, n); left -= n;
            }
            return image.ReadByte() == -1 && Convert.ToHexString(sha.GetHashAndReset()).ToLowerInvariant() == ExpectedSha256;
        }
        internal ProcessStartInfo Build(RunIds ids)
        {
            if (ids == null || !ids.Valid) throw new ArgumentException("INVALID_IDS");
            if (!OperatingSystem.IsWindows() || System.Runtime.InteropServices.RuntimeInformation.ProcessArchitecture != System.Runtime.InteropServices.Architecture.X64) throw new PlatformNotSupportedException("WINDOWS_X64_REQUIRED");
            string exe = Path.Combine(root, "CJ_R12D_SYNTHETIC_WORKER.exe");
            // No filesystem access here. Boundary must establish approved root/image identity first.
            var p = new ProcessStartInfo { FileName = exe, WorkingDirectory = root, UseShellExecute = false,
                RedirectStandardOutput = true, RedirectStandardError = true, RedirectStandardInput = true, CreateNoWindow = true };
            p.Environment.Clear(); // boundary must supply only reviewed minimum runtime environment; no inherited secrets
            p.ArgumentList.Add("--synthetic-only"); p.ArgumentList.Add(ids.RunId.ToString("N"));
            p.ArgumentList.Add(ids.ReportId.ToString("N")); p.ArgumentList.Add(ids.AttemptId.ToString("N"));
            return p; // no Process.Start; actual OS boundary is intentionally absent
        }
    }
}
