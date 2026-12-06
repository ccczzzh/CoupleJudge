// Candidate adapter ONLY for a newly provisioned, trusted, private synthetic workspace.
// No entry point. Not a path containment security boundary. Do not execute yet.
using System;
using System.IO;
using System.Text.RegularExpressions;

namespace CoupleJudge.A5.R12C
{
    internal sealed class SyntheticFileStore : IEvidenceStore
    {
        private readonly string root;
        internal SyntheticFileStore(string isolatedRoot)
        {
            if (String.IsNullOrEmpty(isolatedRoot) || !Path.IsPathFullyQualified(isolatedRoot)) throw new ArgumentException("ABSOLUTE_SYNTHETIC_ROOT_REQUIRED");
            root = Path.TrimEndingDirectorySeparator(Path.GetFullPath(isolatedRoot));
            if (!Regex.IsMatch(Path.GetFileName(root), @"\ACJ_R12C_SYNTHETIC_[0-9a-f]{32}\z", RegexOptions.CultureInvariant))
                throw new ArgumentException("SYNTHETIC_ROOT_NAME_REQUIRED");
            CheckRoot();
        }
        private void CheckRoot()
        {
            var a = File.GetAttributes(root);
            if ((a & FileAttributes.Directory) == 0 || (a & FileAttributes.ReparsePoint) != 0)
                throw new IOException("UNSUPPORTED_SYNTHETIC_ROOT");
        }
        private string Child(string name, bool temporary)
        {
            string pattern = temporary ? @"\Areport-[0-9a-f]{32}-[0-9a-f]{32}\.partial\z" : @"\Areport-[0-9a-f]{32}\.json\z";
            if (name == null || !Regex.IsMatch(name, pattern, RegexOptions.CultureInvariant)) throw new ArgumentException("INVALID_GENERATED_NAME");
            CheckRoot(); // advisory only: ancestors, ACLs and rename races not established here.
            return Path.Combine(root, name);
        }
        public Stream CreateNew(string name) => new FileStream(Child(name, true), FileMode.CreateNew, FileAccess.Write, FileShare.None);
        public void FlushToDisk(Stream stream) => ((FileStream)stream).Flush(flushToDisk: true);
        public void PublishNoReplace(string temporary, string final) => File.Move(Child(temporary, true), Child(final, false), overwrite: false);
        public Stream OpenRead(string name) => new FileStream(Child(name, false), FileMode.Open, FileAccess.Read, FileShare.Read);
    }
}
